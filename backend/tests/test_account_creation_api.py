"""API real con SQLite temporal: no requiere PostgreSQL ni modifica datos del usuario."""

import unittest
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import models
from app.db import get_session
from app.main import app
from app.seedstore import seed_database


class AccountCreationApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite://', poolclass=StaticPool, connect_args={'check_same_thread': False})
        models.Base.metadata.create_all(self.engine)
        with Session(self.engine) as session:
            seed_database(session)
            session.commit()
            self.period_id = session.scalar(select(models.Period.id).where(models.Period.year == 2025))
        def session_override():
            with Session(self.engine, expire_on_commit=False) as session:
                try:
                    yield session
                    session.commit()
                except Exception:
                    session.rollback()
                    raise
        self.previous_override = app.dependency_overrides.get(get_session)
        app.dependency_overrides[get_session] = session_override
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        if self.previous_override is None:
            app.dependency_overrides.pop(get_session, None)
        else:
            app.dependency_overrides[get_session] = self.previous_override
        self.engine.dispose()

    def account(self, code):
        rows = self.client.get('/api/accounts', params={'query': code, 'include_inactive': True}).json()['accounts']
        return next(a for a in rows if a['code'] == code)

    def test_guiado_sugiere_crea_y_agrega_cuenta_con_cuatro_segmentos(self):
        suggestion = self.client.get('/api/accounts/suggest', params={'prefix': '1.1.02'}).json()
        self.assertEqual(suggestion['suggested_code'], '1.1.02.05')
        created = self.client.post('/api/accounts', json={
            'code': suggestion['suggested_code'], 'name': 'Banco de prueba', 'add_to_period_id': self.period_id})
        self.assertEqual(created.status_code, 201, created.text)
        account = created.json()['account']
        self.assertEqual(account['parent_code'], '1.1.02')
        self.assertEqual(account['tags'], ['caja'])
        self.assertEqual(account['cashflow_bucket'], 'conciliacion_caja')
        balances = self.client.get(f'/api/periods/{self.period_id}/balances').json()['rows']
        new = next(row for row in balances if row['code'] == account['code'])
        self.assertEqual(Decimal(new['debit']), 0)
        self.assertEqual(Decimal(new['credit']), 0)

    def test_altas_cortas_profundas_y_ceros_se_rechazan(self):
        for code in ('6.11', '6.1.14', '1.1.01.01.01', '1.1.01.00'):
            with self.subTest(code=code):
                response = self.client.post('/api/accounts', json={'code': code, 'name': 'Prueba'})
                self.assertEqual(response.status_code, 422, response.text)

    def test_cuenta_historica_corta_puede_seleccionarse(self):
        response = self.client.post(f'/api/periods/{self.period_id}/accounts', json={'codes': ['3.2']})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['agregadas'][0]['code'], '3.2')

    def test_duplicado_normalizado_no_crea_otra_identidad(self):
        response = self.client.post('/api/accounts', json={'code': '1.1.1.1', 'name': 'Duplicada'})
        self.assertEqual(response.status_code, 422)
        self.assertIn('ya existe', response.text)

    def test_padre_especifico_requiere_conversion_y_conserva_saldos(self):
        parent = self.account('1.1.03')
        with Session(self.engine) as session:
            before = [(b.period_id, b.debit, b.credit) for b in session.scalars(
                select(models.Balance).where(models.Balance.account_id == parent['id']).order_by(models.Balance.period_id))]
        payload = {'code': '1.1.03.01', 'name': 'Cliente nuevo'}
        self.assertEqual(self.client.post('/api/accounts', json=payload).status_code, 422)
        self.assertFalse(self.account('1.1.03')['allows_children'])
        response = self.client.post('/api/accounts', json={**payload, 'convert_parent_to_general': True})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(self.account('1.1.03')['balance_scope'], 'indeterminado')
        with Session(self.engine) as session:
            after = [(b.period_id, b.debit, b.credit) for b in session.scalars(
                select(models.Balance).where(models.Balance.account_id == parent['id']).order_by(models.Balance.period_id))]
        self.assertEqual(before, after)

    def test_padre_inexistente_o_inactivo_impide_alta(self):
        self.assertEqual(self.client.post('/api/accounts', json={'code': '1.1.99.01', 'name': 'Prueba'}).status_code, 422)
        group = self.account('1.1')
        self.client.patch(f"/api/accounts/{group['id']}", json={'active': False})
        preview = self.client.get('/api/accounts/classify', params={'code': '1.1.02.05'}).json()['classification']
        self.assertFalse(preview['hierarchy_active'])
        suggestion = self.client.get('/api/accounts/suggest', params={'prefix': '1.1.02'}).json()
        self.assertIsNone(suggestion['suggested_code'])
        self.assertFalse(suggestion['exhausted'])
        response = self.client.post('/api/accounts', json={'code': '1.1.02.05', 'name': 'Prueba'})
        self.assertEqual(response.status_code, 422)
        self.assertIn('inactivo', response.text)

    def test_sugerencia_agotada_y_limite_de_profundidad(self):
        with Session(self.engine) as session:
            parent = session.scalar(select(models.Account).where(models.Account.code == '1.1.02'))
            session.add(models.Account(code='1.1.02.99', name='Ultima', parent_id=parent.id, nature='deudora'))
            session.commit()
        payload = self.client.get('/api/accounts/suggest', params={'prefix': '1.1.02'}).json()
        self.assertIsNone(payload['suggested_code'])
        self.assertTrue(payload['exhausted'])
        self.assertIn('1.1.02.05', payload['codigos_libres'])
        leaf = self.client.get('/api/accounts/suggest', params={'prefix': '1.1.02.01'}).json()
        self.assertIsNone(leaf['suggested_code'])
        self.assertTrue(leaf['at_max_depth'])

    def test_edicion_rechaza_rubro_incompatible_antes_de_mutar(self):
        account = self.account('1.1.03')
        response = self.client.patch(f"/api/accounts/{account['id']}", json={'report_bucket': 'ingreso_operativo'})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.account('1.1.03')['report_bucket'], 'activo_corriente')

    def test_mapeo_invalido_no_se_confirma_al_crear(self):
        response = self.client.post('/api/accounts', json={
            'code': '1.1.02.05', 'name': 'Prueba', 'cashflow_bucket': 'inventado', 'tags': ['inventada']})
        self.assertEqual(response.status_code, 422)
        self.assertIn('invalido', response.text)
        self.assertFalse(self.client.get('/api/accounts', params={'query': '1.1.02.05'}).json()['accounts'])


if __name__ == '__main__':
    unittest.main()

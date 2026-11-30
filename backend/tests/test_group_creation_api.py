"""Agrupadores explicitos de dos/tres niveles y subcuentas imputables de cuatro."""

import unittest
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import models
from app.db import get_session
from app.main import app
from app.seedstore import seed_database


class GroupCreationApiTests(unittest.TestCase):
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
        return next(row for row in rows if row['code'] == code)

    def create_group(self, code, name='Grupo de prueba', **extra):
        response = self.client.post('/api/accounts/groups', json={'code': code, 'name': name, **extra})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()['account']

    def test_grupo_principal_y_subcuenta_exigen_rubro_confirmado_sin_tocar_saldos(self):
        with Session(self.engine) as session:
            before = [(b.id, b.account_id, b.debit, b.credit) for b in session.scalars(select(models.Balance).order_by(models.Balance.id))]
        group = self.create_group('1.4', 'Activos de nueva linea')
        principal = self.create_group('1.4.01', 'Activos de proyectos especiales')
        for row in (group, principal):
            self.assertTrue(row['is_group'])
            self.assertFalse(row['allows_balance'])
            self.assertTrue(row['allows_children'])
            self.assertIsNone(row['report_bucket'])
            self.assertIsNone(row['cashflow_bucket'])
            self.assertEqual(row['tags'], [])
        preview = self.client.get('/api/accounts/classify', params={'code': '1.4.01.01'}).json()['classification']
        self.assertTrue(preview['bucket_ambiguous'])
        self.assertEqual(preview['bucket_reason'], 'grupo_sin_clasificacion')
        rejected = self.client.post('/api/accounts', json={'code': '1.4.01.01', 'name': 'Proyecto A'})
        self.assertEqual(rejected.status_code, 422)
        self.assertIn('elija el rubro', rejected.text)
        created = self.client.post('/api/accounts', json={
            'code': '1.4.01.01', 'name': 'Proyecto A', 'report_bucket': 'otros_activos',
            'cashflow_bucket': 'inversion'})
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()['account']['cashflow_bucket'], 'inversion')
        self.assertTrue(created.json()['account']['mapping_confirmed'])
        with Session(self.engine) as session:
            after = [(b.id, b.account_id, b.debit, b.credit) for b in session.scalars(select(models.Balance).order_by(models.Balance.id))]
        self.assertEqual(before, after)

    def test_raiz_cinco_con_un_solo_rubro_no_requiere_elegirlo(self):
        self.create_group('5.5')
        self.create_group('5.5.01')
        response = self.client.post('/api/accounts', json={'code': '5.5.01.01', 'name': 'Costo adicional'})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['account']['report_bucket'], 'costo_ventas')

    def test_familia_personalizada_sin_confirmar_no_se_hereda_como_certeza(self):
        self.create_group('1.4')
        self.create_group('1.4.01')
        first = self.client.post('/api/accounts', json={
            'code': '1.4.01.01', 'name': 'Primera', 'report_bucket': 'activo_corriente',
            'cashflow_bucket': 'operacion'})
        self.assertEqual(first.status_code, 201, first.text)
        first_id = first.json()['account']['id']
        changed = self.client.patch(f'/api/accounts/{first_id}', json={'mapping_confirmed': False})
        self.assertEqual(changed.status_code, 200, changed.text)
        preview = self.client.get('/api/accounts/classify', params={'code': '1.4.01.02'}).json()['classification']
        self.assertTrue(preview['bucket_ambiguous'])
        self.assertEqual(preview['bucket_reason'], 'grupo_sin_clasificacion')
        self.assertIsNone(preview['report_bucket'])
        self.assertIsNone(preview['cashflow_bucket'])

    def test_metadatos_de_flujo_comparten_la_regla_del_backend(self):
        from app.engine.account_rules import CASHFLOWS_BY_BUCKET

        response = self.client.get('/api/meta')
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['cashflows_by_bucket'],
                         {bucket: list(flows) for bucket, flows in CASHFLOWS_BY_BUCKET.items()})
        self.assertNotIn('operacion', response.json()['cashflows_by_bucket']['gasto_operativo'])

    def test_grupo_no_se_puede_agregar_al_periodo(self):
        self.create_group('1.4')
        response = self.client.post(f'/api/periods/{self.period_id}/accounts', json={'codes': ['1.4']})
        self.assertEqual(response.status_code, 422)
        self.assertIn('no admite saldos', response.text)

    def test_grupo_rechaza_campos_financieros_y_saldo(self):
        for extra in ({'add_to_period_id': self.period_id}, {'report_bucket': 'activo_corriente'}, {'debit': 100}):
            with self.subTest(extra=extra):
                response = self.client.post('/api/accounts/groups', json={'code': '1.4', 'name': 'Grupo', **extra})
                self.assertEqual(response.status_code, 422)

    def test_altas_no_pueden_eludir_cuatro_segmentos_con_is_group(self):
        for code in ('1.4', '1.4.01', '1.1.01.99'):
            with self.subTest(code=code):
                response = self.client.post('/api/accounts', json={'code': code, 'name': 'Grupo', 'is_group': True})
                self.assertEqual(response.status_code, 422)

    def test_codigos_invalidos_raices_y_padres_inexistentes_se_rechazan(self):
        for code in ('1', '7.1', '1.0', '1.4.00', '1.4.01', '1.1.01.98'):
            with self.subTest(code=code):
                response = self.client.post('/api/accounts/groups', json={'code': code, 'name': 'Grupo'})
                self.assertEqual(response.status_code, 422, response.text)

    def test_duplicado_normalizado_conserva_identidad(self):
        original = self.account('1.1.02')
        response = self.client.post('/api/accounts/groups', json={'code': '1.01.2', 'name': 'Otro banco'})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.account('1.1.02'), original)

    def test_jerarquia_inactiva_no_admite_agrupadores(self):
        root = self.account('1')
        self.client.patch(f"/api/accounts/{root['id']}", json={'active': False})
        response = self.client.post('/api/accounts/groups', json={'code': '1.4', 'name': 'Grupo'})
        self.assertEqual(response.status_code, 422)
        self.assertIn('inactivo', response.text)

    def test_conversion_de_padre_especifico_es_explicita_y_conserva_saldo(self):
        with Session(self.engine) as session:
            root = session.scalar(select(models.Account).where(models.Account.code == '1'))
            parent = models.Account(code='1.9', name='Activo general previo', parent_id=root.id,
                                    nature='deudora', report_bucket='otros_activos', cashflow_bucket='inversion')
            session.add(parent)
            session.flush()
            session.add(models.Balance(period_id=self.period_id, account_id=parent.id, debit=Decimal('123.45')))
            session.commit()
            parent_id = parent.id
        rejected = self.client.post('/api/accounts/groups', json={'code': '1.9.01', 'name': 'Nuevo detalle'})
        self.assertEqual(rejected.status_code, 422)
        self.assertFalse(self.account('1.9')['allows_children'])
        self.create_group('1.9.01', convert_parent_to_general=True)
        self.assertTrue(self.account('1.9')['allows_children'])
        with Session(self.engine) as session:
            balance = session.scalar(select(models.Balance).where(models.Balance.account_id == parent_id))
            self.assertEqual(balance.debit, Decimal('123.45'))

    def test_conflicto_de_constraint_revierte_conversion_y_auditoria(self):
        with Session(self.engine) as session:
            root = session.scalar(select(models.Account).where(models.Account.code == '1'))
            session.add(models.Account(code='1.9', name='Padre previo', parent_id=root.id, nature='deudora'))
            session.commit()
            audits_before = session.scalar(select(func.count()).select_from(models.AuditLog))
        def collision(session, _context, _instances):
            if any(isinstance(row, models.Account) and row.code == '1.9.01' for row in session.new):
                session.add(models.Account(code='1.9.01', name='Codigo en carrera', nature='deudora'))
        event.listen(Session, 'before_flush', collision)
        try:
            response = self.client.post('/api/accounts/groups', json={
                'code': '1.9.01', 'name': 'Grupo nuevo', 'convert_parent_to_general': True})
        finally:
            event.remove(Session, 'before_flush', collision)
        self.assertEqual(response.status_code, 409, response.text)
        self.assertNotIn('INSERT', response.text)
        self.assertFalse(self.account('1.9')['allows_children'])
        with Session(self.engine) as session:
            self.assertIsNone(session.scalar(select(models.Account).where(models.Account.code == '1.9.01')))
            self.assertEqual(session.scalar(select(func.count()).select_from(models.AuditLog)), audits_before)


if __name__ == '__main__':
    unittest.main()

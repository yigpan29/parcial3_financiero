"""Contrato de asignacion: identidades, decisiones ambiguas y formulas."""

import unittest

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models
from app.engine.account_rules import TAGS, TAG_BUCKETS, tag_cashflow
from tests import test_account_creation_api as fixture


class AccountAssignmentTests(unittest.TestCase):
    setUp = fixture.AccountCreationApiTests.setUp
    tearDown = fixture.AccountCreationApiTests.tearDown
    account = fixture.AccountCreationApiTests.account

    def create(self, code, **fields):
        return self.client.post('/api/accounts', json={
            'code': code, 'name': 'Cuenta de prueba', **fields})

    def preview(self, code):
        return self.client.get('/api/accounts/classify', params={'code': code}).json()['classification']

    def test_codigo_eliminado_se_reserva_y_no_aparece_como_hueco(self):
        created = self.create('1.1.02.05')
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(self.client.delete(f"/api/accounts/{created.json()['account']['id']}").status_code, 200)
        suggestion = self.client.get('/api/accounts/suggest', params={'prefix': '1.1.02'}).json()
        self.assertEqual(suggestion['suggested_code'], '1.1.02.06')
        self.assertNotIn('1.1.02.05', suggestion['codigos_libres'])
        self.assertIn('1.1.02.05', suggestion['codigos_reservados'])
        self.assertTrue(self.preview('1.01.2.5')['code_reserved'])
        rejected = self.create('1.01.2.5')
        self.assertEqual(rejected.status_code, 422)
        self.assertIn('reservado', rejected.text)

    def test_reserva_tambien_codigos_de_migraciones_publicadas(self):
        self.assertTrue(self.preview('1.2.11.06')['code_reserved'])
        suggestion = self.client.get('/api/accounts/suggest', params={'prefix': '1.2.11'}).json()
        self.assertEqual(suggestion['suggested_code'], '1.2.11.07')
        self.assertNotIn('1.2.11.06', suggestion['codigos_libres'])

    def test_etiqueta_inventario_no_puede_contaminar_proveedores_ni_crear_saldos(self):
        with Session(self.engine) as session:
            before = [session.scalar(select(func.count()).select_from(model))
                      for model in (models.Account, models.Balance, models.AuditLog)]
        rejected = self.create('2.1.01.98', tags=['inventario'], cashflow_bucket='operacion',
                               convert_parent_to_general=True, add_to_period_id=self.period_id)
        self.assertEqual(rejected.status_code, 422)
        self.assertIn('inventario', rejected.text)
        with Session(self.engine) as session:
            after = [session.scalar(select(func.count()).select_from(model))
                     for model in (models.Account, models.Balance, models.AuditLog)]
        self.assertEqual(before, after)
        self.assertFalse(self.account('2.1.01')['allows_children'])

    def test_edicion_tambien_rechaza_etiqueta_incompatible_sin_mutar(self):
        parent = self.account('2.1.01')
        response = self.client.patch(f"/api/accounts/{parent['id']}", json={'tags': ['inventario']})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.account('2.1.01')['tags'], ['proveedores'])

    def test_etiquetas_conflictivas_no_dependen_del_orden(self):
        for tags in (['caja', 'inventario'], ['inventario', 'caja']):
            with self.subTest(tags=tags):
                self.assertIsNone(tag_cashflow(tags))
                response = self.create('1.1.02.98', tags=tags, cashflow_bucket='operacion')
                self.assertEqual(response.status_code, 422)

    def test_ninguna_etiqueta_se_omite_del_contrato_del_formulario(self):
        self.assertEqual(set(TAGS), set(TAG_BUCKETS))
        meta = self.client.get('/api/meta').json()
        self.assertEqual(set(meta['tags']), set(meta['tag_buckets']))
        self.assertEqual(meta['tag_flows']['depreciacion_amortizacion'], ['ajuste_no_monetario'])

    def test_depreciacion_combinada_deduce_ajuste_y_rechaza_utilidad_neta(self):
        response = self.create('6.1.01.98', tags=['depreciacion_amortizacion'], convert_parent_to_general=True)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['account']['cashflow_bucket'], 'ajuste_no_monetario')
        bad = self.create('6.1.01.97', tags=['depreciacion_amortizacion'], cashflow_bucket='utilidad_neta')
        self.assertEqual(bad.status_code, 422)

    def test_dividendos_decretados_no_se_convierten_en_cobros_de_capital(self):
        response = self.create('3.4.02.01', convert_parent_to_general=True, classification_reviewed=True)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['account']['cashflow_bucket'], 'sin_flujo')
        bad = self.create('3.4.02.02', cashflow_bucket='financiamiento')
        self.assertEqual(bad.status_code, 422)

    def test_padre_pendiente_no_confirma_silenciosamente_la_hija(self):
        parent = self.account('1.2.08')
        response = self.client.patch(f"/api/accounts/{parent['id']}", json={
            'mapping_confirmed': False, 'needs_review': True})
        self.assertEqual(response.status_code, 200)
        with Session(self.engine) as session:
            session.get(models.Account, parent['id']).note = 'Revisar reconocimiento del activo.'
            session.commit()
        preview = self.preview('1.2.08.98')
        self.assertTrue(preview['review_reasons'])
        rejected = self.create('1.2.08.98', convert_parent_to_general=True)
        self.assertEqual(rejected.status_code, 422)
        response = self.create('1.2.08.98', convert_parent_to_general=True, cashflow_bucket='inversion')
        self.assertEqual(response.status_code, 201, response.text)
        account = response.json()['account']
        self.assertFalse(account['mapping_confirmed'])
        self.assertTrue(account['needs_review'])
        self.assertIn('Revisar reconocimiento', account['note'])
        self.assertEqual(account['tags'], [])
        reviewed = self.create('1.2.08.97', report_bucket='activo_fijo', cashflow_bucket='inversion',
                               tags=['activo_fijo_bruto'], classification_reviewed=True)
        self.assertEqual(reviewed.status_code, 201, reviewed.text)
        self.assertTrue(reviewed.json()['account']['mapping_confirmed'])

    def test_herencia_de_contracuenta_queda_pendiente_sin_revision(self):
        response = self.create('1.1.10.01', convert_parent_to_general=True)
        self.assertEqual(response.status_code, 201, response.text)
        account = response.json()['account']
        self.assertTrue(account['is_contra'])
        self.assertFalse(account['mapping_confirmed'])
        self.assertTrue(account['needs_review'])

    def test_f19_no_puede_perderse_efectivo_por_quitar_la_etiqueta_caja(self):
        bank = self.account('1.1.02.01')
        changed = self.client.patch(f"/api/accounts/{bank['id']}", json={'tags': []})
        self.assertEqual(changed.status_code, 422)
        self.assertIn('etiqueta caja', changed.text)
        self.assertEqual(self.account('1.1.02.01')['tags'], ['caja'])
        created = self.create('1.1.02.98', tags=[], cashflow_bucket='conciliacion_caja')
        self.assertEqual(created.status_code, 422)

    def test_familia_con_flujos_distintos_exige_elegir_o_identificar_con_etiqueta(self):
        preview = self.preview('2.1.02.98')
        self.assertTrue(preview['flow_ambiguous'])
        self.assertIsNone(preview['cashflow_bucket'])
        response = self.create('2.1.02.98')
        self.assertEqual(response.status_code, 422)
        response = self.create('2.1.02.98', tags=['dividendos_por_pagar'])
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['account']['cashflow_bucket'], 'financiamiento')

    def test_grupo_nuevo_no_adivina_el_flujo_de_un_rubro_con_varias_opciones(self):
        for code in ('1.4', '1.4.01'):
            r = self.client.post('/api/accounts/groups', json={'code': code, 'name': 'Grupo nuevo'})
            self.assertEqual(r.status_code, 201, r.text)
        rejected = self.create('1.4.01.01', report_bucket='otros_activos')
        self.assertEqual(rejected.status_code, 422)
        created = self.create('1.4.01.01', report_bucket='otros_activos', cashflow_bucket='inversion')
        self.assertEqual(created.status_code, 201, created.text)

    def test_propuesta_obsoleta_se_rechaza_antes_de_escribir(self):
        preview = self.preview('1.1.02.05')
        account = self.account('1.1.02.01')
        self.client.patch(f"/api/accounts/{account['id']}", json={'mapping_confirmed': False})
        response = self.create('1.1.02.05', classification_token=preview['token'])
        self.assertEqual(response.status_code, 422)
        self.assertIn('classification_token', response.text)
        self.assertFalse(self.client.get('/api/accounts', params={'query': '1.1.02.05'}).json()['accounts'])

    def test_codigos_no_se_cambian_mediante_campos_ignorados_y_ultimo_nivel_no_admite_hijos(self):
        account = self.account('1.1.02.01')
        changed = self.client.patch(f"/api/accounts/{account['id']}", json={'code': '1.1.02.98'})
        self.assertEqual(changed.status_code, 422)
        changed = self.client.patch(f"/api/accounts/{account['id']}", json={'allows_children': True})
        self.assertEqual(changed.status_code, 422)
        created = self.create('1.1.02.98', allows_children=True)
        self.assertEqual(created.status_code, 422)
        created = self.create('1.1.02.98', balance_scope='incluye_subcuentas')
        self.assertEqual(created.status_code, 422)


if __name__ == '__main__':
    unittest.main()

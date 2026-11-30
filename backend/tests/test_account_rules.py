"""Reglas de altas y ediciones; ejecutables sin base de datos ni servicios."""

from dataclasses import asdict
import unittest

from app.engine.account_rules import prepare_account_patch, validate_account_mapping
from app.seedload import seed_accounts


class AccountMappingTests(unittest.TestCase):
    def setUp(self):
        self.current = {
            "name": "Cuenta por cobrar", "is_group": False,
            "nature": "deudora", "is_contra": False,
            "report_bucket": "activo_corriente", "cashflow_bucket": "operacion",
            "mapping_confirmed": True, "tags": ["cxc"],
            "allows_children": False, "balance_scope": None,
        }

    def test_catalogo_original_cumple_las_reglas_compartidas(self):
        for account in seed_accounts():
            with self.subTest(code=account.code):
                self.assertEqual(validate_account_mapping(account.code, asdict(account)), [])

    def test_raiz_y_rubro_incompatibles_se_rechazan_en_alta_y_edicion(self):
        invalid = {**self.current, "report_bucket": "ingreso_operativo"}
        self.assertIn("report_bucket", {e["field"] for e in validate_account_mapping("1.1.03", invalid)})
        _, errors = prepare_account_patch("1.1.03", self.current, {"report_bucket": "ingreso_operativo"})
        self.assertIn("report_bucket", {e["field"] for e in errors})
        self.assertEqual(self.current["report_bucket"], "activo_corriente")

    def test_flujos_etiquetas_naturaleza_y_alcance_invalidos_se_rechazan(self):
        cases = [
            ("cashflow_bucket", "flujo_inexistente"), ("tags", ["etiqueta_inexistente"]),
            ("nature", "invalida"), ("balance_scope", "alcance_inexistente"),
            ("name", "   "),
        ]
        for field, value in cases:
            with self.subTest(field=field):
                values = {**self.current, field: value}
                self.assertIn(field, {e["field"] for e in validate_account_mapping("1.1.03", values)})
                _, errors = prepare_account_patch("1.1.03", self.current, {field: value})
                self.assertIn(field, {e["field"] for e in errors})

    def test_todas_las_raices_admiten_su_rubro_y_naturaleza(self):
        cases = [
            ("1", "activo_corriente", "deudora", "operacion"),
            ("2", "pasivo_corriente", "acreedora", "operacion"),
            ("3", "patrimonio", "acreedora", "financiamiento"),
            ("4", "ingreso_operativo", "acreedora", "utilidad_neta"),
            ("5", "costo_ventas", "deudora", "utilidad_neta"),
            ("6", "gasto_operativo", "deudora", "utilidad_neta"),
        ]
        for root, bucket, nature, flow in cases:
            with self.subTest(root=root):
                self.assertEqual(validate_account_mapping(f"{root}.1.01.01", {
                    **self.current, "report_bucket": bucket, "nature": nature,
                    "cashflow_bucket": flow, "tags": []}), [])

    def test_contracuenta_actualiza_naturaleza_sin_perder_el_rubro(self):
        data, errors = prepare_account_patch("1.1.03", self.current, {"is_contra": True})
        self.assertEqual(errors, [])
        self.assertEqual(data["nature"], "acreedora")
        self.assertEqual(self.current["nature"], "deudora")
        restored, errors = prepare_account_patch("1.1.03", {**self.current, **data}, {"is_contra": False})
        self.assertEqual(errors, [])
        self.assertEqual(restored["nature"], "deudora")

    def test_naturaleza_explicita_actualiza_contracuenta(self):
        data, errors = prepare_account_patch("1.1.03", self.current, {"nature": "acreedora"})
        self.assertEqual(errors, [])
        self.assertTrue(data["is_contra"])

    def test_naturaleza_y_contracuenta_contradictorias_se_rechazan(self):
        _, errors = prepare_account_patch("1.1.03", self.current, {
            "nature": "acreedora", "is_contra": False})
        self.assertIn("is_contra", {e["field"] for e in errors})

    def test_mapeo_incompleto_no_puede_seguir_confirmado(self):
        for field in ("report_bucket", "cashflow_bucket"):
            with self.subTest(field=field):
                _, errors = prepare_account_patch("1.1.03", self.current, {field: None})
                self.assertIn("mapping_confirmed", {e["field"] for e in errors})
                data, errors = prepare_account_patch("1.1.03", self.current, {
                    field: None, "mapping_confirmed": False})
                self.assertEqual(errors, [])
                self.assertIsNone(data[field])

    def test_convertir_general_deja_alcance_indeterminado(self):
        data, errors = prepare_account_patch("1.1.03", self.current, {"allows_children": True})
        self.assertEqual(errors, [])
        self.assertEqual(data["balance_scope"], "indeterminado")

    def test_cuenta_especifica_limpia_alcance_de_la_general(self):
        data, errors = prepare_account_patch("1.1.03", {
            **self.current, "allows_children": True, "balance_scope": "propio",
        }, {"allows_children": False})
        self.assertEqual(errors, [])
        self.assertIsNone(data["balance_scope"])

    def test_editar_alias_preserva_la_clasificacion_y_los_nulos_obligatorios(self):
        data, errors = prepare_account_patch("1.1.03", self.current, {
            "alias": None, "name": None, "nature": None, "tags": None})
        self.assertEqual(errors, [])
        self.assertEqual(data, {"alias": None})


if __name__ == "__main__":
    unittest.main()

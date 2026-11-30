"""El mapeo de cuentas no puede cancelar gastos mediante capital de trabajo."""

from dataclasses import asdict
import unittest

from app.engine.account_rules import (
    BUCKET_ROOTS, CASHFLOWS_BY_BUCKET, normal_nature, opposite_nature,
    prepare_account_patch, validate_account_mapping,
)
from app.seedload import seed_accounts


def account_values(root, bucket, flow):
    return {"name": "Cuenta de prueba", "is_group": False,
            "nature": opposite_nature(normal_nature(root)) if bucket == "contra_ingreso" else normal_nature(root),
            "is_contra": bucket == "contra_ingreso",
            "report_bucket": bucket, "cashflow_bucket": flow,
            "mapping_confirmed": True, "tags": ["caja"] if flow == "conciliacion_caja" else []}


class AccountFlowCompatibilityTests(unittest.TestCase):
    def test_gasto_no_admite_cambio_a_capital_de_trabajo(self):
        current = account_values("6", "gasto_operativo", "utilidad_neta")
        before = current.copy()
        _, errors = prepare_account_patch("6.1.01.01", current, {"cashflow_bucket": "operacion"})
        self.assertTrue(any(error["field"] == "cashflow_bucket" for error in errors))
        self.assertEqual(current, before)

    def test_nominales_rechazan_tratamientos_de_cuentas_de_balance(self):
        for root in ("4", "5", "6"):
            for bucket in BUCKET_ROOTS[root]:
                for flow in ("operacion", "inversion", "financiamiento", "conciliacion_caja", "sin_flujo", "cierre_sin_flujo"):
                    with self.subTest(root=root, bucket=bucket, flow=flow):
                        errors = validate_account_mapping(root + ".1.01.01", account_values(root, bucket, flow))
                        self.assertTrue(any(error["field"] == "cashflow_bucket" for error in errors))

    def test_todas_las_combinaciones_publicadas_son_validas(self):
        self.assertEqual(set(CASHFLOWS_BY_BUCKET), {b for buckets in BUCKET_ROOTS.values() for b in buckets})
        for root, buckets in BUCKET_ROOTS.items():
            for bucket in buckets:
                for flow in CASHFLOWS_BY_BUCKET[bucket]:
                    with self.subTest(bucket=bucket, flow=flow):
                        self.assertEqual(validate_account_mapping(root + ".1.01.01", account_values(root, bucket, flow)), [])

    def test_catalogo_original_y_altamira_conservan_sus_192_mapeos(self):
        accounts = seed_accounts()
        self.assertEqual(len(accounts), 192)
        for account in accounts:
            with self.subTest(code=account.code):
                self.assertEqual(validate_account_mapping(account.code, asdict(account)), [])

    def test_grupo_sin_rubro_ni_flujo_sigue_valido(self):
        values = account_values("1", None, None)
        values["is_group"] = True
        self.assertEqual(validate_account_mapping("1.4", values), [])


if __name__ == "__main__":
    unittest.main()

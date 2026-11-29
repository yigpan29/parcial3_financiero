"""Saldos generales y detalle deben representar el mismo flujo economico."""

from dataclasses import replace
from decimal import Decimal
import unittest

from app.engine.cashflow import compute_cashflow
from app.engine.dataset import Account, Balance, CashflowMovement, Dataset, Period
from app.seedload import build_dataset


def data_for(flow, scope="incluye_subcuentas", aggregated=()):
    bucket = {"operacion": "activo_corriente", "inversion": "activo_fijo",
              "financiamiento": "patrimonio", "ajuste_no_monetario": "gasto_operativo"}[flow]
    root = {"activo_corriente": "1.1", "activo_fijo": "1.2",
            "patrimonio": "3.2", "gasto_operativo": "6.1"}[bucket]
    code = root + ".01"
    nature = "acreedora" if bucket == "patrimonio" else "deudora"
    tags = ("activo_fijo_bruto",) if flow == "inversion" else ()
    parent = Account(code, "Cuenta general", False, nature,
                     report_bucket=bucket, cashflow_bucket=flow, tags=tags,
                     allows_children=True, balance_scope=scope)
    child = replace(parent, code=code + ".01", name="Detalle", parent_code=code,
                    allows_children=False, balance_scope=None)
    cash = Account("1.1.02.01", "Banco", False, "deudora", tags=("caja",),
                   report_bucket="activo_corriente", cashflow_bucket="conciliacion_caja")
    periods = []
    for year, amount in ((2024, "400"), (2025, "500")):
        money = Decimal(amount)
        row = Balance(child.code, credit=money) if nature == "acreedora" else Balance(child.code, debit=money)
        balances = {child.code: row}
        if year in aggregated:
            balances[parent.code] = replace(row, code=parent.code)
        periods.append(Period(year, "balanza_precierre", shares=100,
                              balances=balances))
    return Dataset([parent, child, cash], periods)


class GeneralAccountCashflowTests(unittest.TestCase):
    def test_agregado_y_detalle_son_equivalentes_en_todas_las_secciones(self):
        for flow in ("operacion", "inversion", "financiamiento", "ajuste_no_monetario"):
            reference = compute_cashflow(data_for(flow), 2025, 2024)["totals"]
            for periods in ((2024,), (2025,), (2024, 2025)):
                with self.subTest(flow=flow, periods=periods):
                    dataset = data_for(flow, aggregated=periods)
                    before = {year: dict(p.balances) for year, p in dataset.periods.items()}
                    actual = compute_cashflow(dataset, 2025, 2024)["totals"]
                    self.assertEqual(actual, reference)
                    self.assertEqual(before, {year: dict(p.balances) for year, p in dataset.periods.items()})

    def test_saldo_propio_e_indeterminado_no_se_descartan(self):
        for scope in ("propio", "indeterminado"):
            with self.subTest(scope=scope):
                dataset = data_for("financiamiento", scope, (2024, 2025))
                totals = compute_cashflow(dataset, 2025, 2024)["totals"]
                self.assertEqual(totals["flujo_financiamiento"], Decimal("200"))

    def test_generales_anidadas_no_triplican_el_importe(self):
        dataset = data_for("financiamiento", aggregated=(2024, 2025))
        child = dataset.accounts["3.2.01.01"]
        intermediate = replace(child, allows_children=True, balance_scope="incluye_subcuentas")
        leaf = replace(child, code=child.code + ".01", parent_code=child.code)
        for period in dataset.periods.values():
            period.balances[leaf.code] = replace(period.balances[child.code], code=leaf.code)
        dataset = Dataset([dataset.accounts["3.2.01"], intermediate, leaf], dataset.periods.values())
        self.assertEqual(compute_cashflow(dataset, 2025, 2024)["totals"]["flujo_financiamiento"], Decimal("100"))

    def test_movimientos_operativos_son_eventos_y_no_saldos_duplicados(self):
        reference = data_for("operacion")
        reference.periods[2025].movements = [CashflowMovement("1.1.01.01", "operacion", "pago", Decimal("10"))] * 2
        dataset = data_for("operacion", aggregated=(2024, 2025))
        dataset.periods[2025].movements = [
            CashflowMovement(code, "operacion", "pago", Decimal("10"))
            for code in ("1.1.01", "1.1.01.01")]
        self.assertEqual(compute_cashflow(dataset, 2025, 2024)["totals"],
                         compute_cashflow(reference, 2025, 2024)["totals"])
        self.assertTrue(any(w["code"] == "movimientos_general_y_detalle"
                            for w in compute_cashflow(dataset, 2025, 2024)["warnings"]))

    def test_regresion_altamira_no_agrega_cien_mil_al_financiamiento(self):
        dataset = build_dataset()
        dataset.accounts["3.2"] = replace(dataset.accounts["3.2"], balance_scope="incluye_subcuentas")
        for year, amount in ((2024, "400000"), (2025, "500000")):
            for code in ("3.2", "3.2.01"):
                dataset.periods[year].balances[code] = Balance(code, credit=Decimal(amount))
        result = compute_cashflow(dataset, 2025, 2024)
        self.assertEqual(result["totals"]["flujo_financiamiento"], Decimal("581000"))

    def test_venta_de_otro_activo_no_reduce_las_compras_inferidas(self):
        dataset = data_for("inversion", aggregated=(2024,))
        other = replace(dataset.accounts["1.2.01.01"], code="1.2.02", parent_code=None)
        dataset.accounts[other.code] = other
        for year, amount in ((2024, "200"), (2025, "150")):
            dataset.periods[year].balances[other.code] = Balance(other.code, debit=Decimal(amount))
        result = compute_cashflow(dataset, 2025, 2024)["totals"]
        self.assertEqual(result["compras_activos_fijos"], Decimal("100"))
        self.assertEqual(result["flujo_inversion"], Decimal("-50"))

    def test_movimientos_de_inversion_y_financiamiento_se_conservan(self):
        for flow, code in (("inversion", "1.2.01"), ("financiamiento", "3.2.01")):
            with self.subTest(flow=flow):
                reference = data_for(flow)
                dataset = data_for(flow, aggregated=(2024, 2025))
                movement = "compra" if flow == "inversion" else "aporte"
                amount = Decimal("-120") if flow == "inversion" else Decimal("120")
                reference.periods[2025].movements = [CashflowMovement(code + ".01", flow, movement, amount)] * 2
                dataset.periods[2025].movements = [
                    CashflowMovement(account_code, flow, movement, amount)
                    for account_code in (code, code + ".01")]
                self.assertEqual(compute_cashflow(dataset, 2025, 2024)["totals"],
                                 compute_cashflow(reference, 2025, 2024)["totals"])

    def test_resultados_originales_altamira_siguen_conciliando(self):
        dataset = build_dataset()
        for year, base, operating, free_cash in ((2024, 2023, "734250", "227250"),
                                                  (2025, 2024, "194500", "-669500")):
            with self.subTest(year=year):
                result = compute_cashflow(dataset, year, base)
                self.assertEqual(result["totals"]["flujo_operacion"], Decimal(operating))
                self.assertEqual(result["totals"]["fcl"], Decimal(free_cash))
                self.assertTrue(result["checks"]["conciliacion"]["conciliado"])


if __name__ == "__main__":
    unittest.main()

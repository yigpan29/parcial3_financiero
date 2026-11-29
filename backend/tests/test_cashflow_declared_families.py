"""Regresiones de eventos declarados al alternar saldo general y detalle."""

from dataclasses import replace
from decimal import Decimal
import unittest

from app.engine.cashflow import compute_cashflow
from app.engine.dataset import Balance, CashflowMovement, Dataset
from tests.test_cashflow_general_accounts import data_for


class DeclaredFamilyCashflowTests(unittest.TestCase):
    def movement(self, data, flow, *, general=False, amount=None, non_cash=False):
        code = "1.2.01" if flow == "inversion" else "3.2.01"
        amount = amount if amount is not None else ("-120" if flow == "inversion" else "120")
        return CashflowMovement(code if general else code + ".01", flow,
                                "compra" if flow == "inversion" else "aporte",
                                Decimal(amount), non_cash)

    def test_declaracion_sustituye_familia_en_ambas_transiciones(self):
        for flow in ("inversion", "financiamiento"):
            for aggregated in ((2024,), (2025,), (2024, 2025)):
                for general in (False, True):
                    with self.subTest(flow=flow, aggregated=aggregated, general=general):
                        data = data_for(flow, aggregated=aggregated)
                        movement = self.movement(data, flow, general=general)
                        data.periods[2025].movements = [movement]
                        balances = {year: dict(period.balances) for year, period in data.periods.items()}
                        actual = compute_cashflow(data, 2025, 2024)["totals"]
                        self.assertEqual(actual["flujo_" + flow], movement.amount)
                        if flow == "inversion":
                            self.assertEqual(actual["compras_activos_fijos"], Decimal("120"))
                        self.assertEqual(data.periods[2025].movements, [movement])
                        self.assertEqual(balances, {year: dict(p.balances) for year, p in data.periods.items()})

    def test_movimiento_no_monetario_no_inventa_efectivo_ni_capex(self):
        for flow in ("inversion", "financiamiento"):
            for aggregated in ((2024,), (2025,)):
                for general in (False, True):
                    with self.subTest(flow=flow, aggregated=aggregated, general=general):
                        data = data_for(flow, aggregated=aggregated)
                        data.periods[2025].movements = [self.movement(data, flow, general=general, non_cash=True)]
                        actual = compute_cashflow(data, 2025, 2024)["totals"]
                        self.assertEqual(actual["flujo_" + flow], Decimal("0"))
                        self.assertEqual(actual["compras_activos_fijos"], Decimal("0"))

    def test_eventos_monetarios_y_no_monetarios_se_conservan(self):
        data = data_for("inversion", aggregated=(2025,))
        data.periods[2025].movements = [
            self.movement(data, "inversion", amount="-75"),
            self.movement(data, "inversion", amount="-300", non_cash=True),
            replace(self.movement(data, "inversion", amount="25"), movement_type="venta"),
        ]
        totals = compute_cashflow(data, 2025, 2024)["totals"]
        self.assertEqual(totals["flujo_inversion"], Decimal("-50"))
        self.assertEqual(totals["compras_activos_fijos"], Decimal("75"))

    def test_no_se_deduplican_eventos_iguales_ni_distintos(self):
        for flow in ("inversion", "financiamiento"):
            with self.subTest(flow=flow):
                data = data_for(flow, aggregated=(2025,))
                general = self.movement(data, flow, general=True)
                detail = replace(general, account_code=general.account_code + ".01")
                different = replace(detail, amount=Decimal("15"), note="Otro evento")
                movements = [general, detail, detail, different]
                data.periods[2025].movements = movements.copy()
                result = compute_cashflow(data, 2025, 2024)
                self.assertEqual(result["totals"]["flujo_" + flow], 3 * general.amount + Decimal("15"))
                self.assertEqual(data.periods[2025].movements, movements)
                overlaps = [w for w in result["warnings"] if w["code"] == "movimientos_general_y_detalle"]
                self.assertEqual(len(overlaps), 1)
                self.assertEqual(overlaps[0]["detail"]["seccion"], flow)

    def test_declaracion_sin_saldo_propio_tambien_participa(self):
        for flow in ("inversion", "financiamiento"):
            for aggregated in ((), (2024, 2025)):
                with self.subTest(flow=flow, aggregated=aggregated):
                    data = data_for(flow, aggregated=aggregated)
                    movement = self.movement(data, flow)
                    for period in data.periods.values():
                        period.balances.pop(movement.account_code)
                    data.periods[2025].movements = [movement]
                    self.assertEqual(compute_cashflow(data, 2025, 2024)["totals"]["flujo_" + flow], movement.amount)

    def test_declaracion_no_sustituye_otra_familia(self):
        data = data_for("inversion", aggregated=(2024,))
        other = replace(data.accounts["1.2.01.01"], code="1.2.02", parent_code=None)
        data = Dataset([*data.accounts.values(), other], data.periods.values())
        for year, amount in ((2024, "200"), (2025, "250")):
            data.periods[year].balances[other.code] = Balance(other.code, debit=Decimal(amount))
        data.periods[2025].movements = [self.movement(data, "inversion")]
        totals = compute_cashflow(data, 2025, 2024)["totals"]
        self.assertEqual(totals["flujo_inversion"], Decimal("-170"))
        self.assertEqual(totals["compras_activos_fijos"], Decimal("170"))

    def test_saldo_propio_no_suprime_inferencia_de_sus_hijos(self):
        for scope in ("propio", "indeterminado"):
            with self.subTest(scope=scope):
                data = data_for("inversion", scope=scope, aggregated=(2024, 2025))
                data.periods[2025].movements = [self.movement(data, "inversion", general=True)]
                totals = compute_cashflow(data, 2025, 2024)["totals"]
                self.assertEqual(totals["flujo_inversion"], Decimal("-220"))
                self.assertEqual(totals["compras_activos_fijos"], Decimal("220"))


if __name__ == "__main__":
    unittest.main()

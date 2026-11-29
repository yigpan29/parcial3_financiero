from decimal import Decimal as D

import pytest

from app.engine import compute_all, compute_balance, compute_cashflow
from app.engine.balance import retained_opening
from app.engine.dataset import Account, Balance, CashflowMovement, Dataset, Period


CASH = "1.1.01"
PPE = "1.2.01"
ACCUM = "1.2.02"
INVENTORY = "1.1.02"
ALLOWANCE = "1.1.03"
DEBT = "2.2.01"
SHORT_DEBT = "2.1.01"
CAPITAL = "3.1.01"
RETAINED = "3.4.01"
RESULT = "3.1.05"
RESERVE = "3.3.01"
DIVIDEND = "3.4.02"
PAYABLE = "2.1.02"
INCOME = "4.1.01"
GAIN = "4.3.01"
EXPENSE = "6.1.01"
LOSS = "6.7.01"


def ledger(initial, final, *, moves=(), mode="balanza_precierre", opening=2024):
    def account(code, bucket, flow, *tags):
        credit = bucket.startswith(("pasivo", "ingreso")) or bucket == "patrimonio"
        return Account(code, code, False, "acreedora" if credit else "deudora",
                       report_bucket=bucket, cashflow_bucket=flow, tags=tags)

    accounts = [
        account(CASH, "activo_corriente", "conciliacion_caja", "caja"),
        account(PPE, "activo_fijo", "inversion", "activo_fijo_bruto"),
        account(ACCUM, "activo_fijo", "sin_flujo", "depreciacion_acumulada"),
        account(INVENTORY, "activo_corriente", "operacion", "inventario"),
        account(ALLOWANCE, "activo_corriente", "operacion", "contra_cxc"),
        account(DEBT, "pasivo_largo", "financiamiento", "deuda"),
        account(SHORT_DEBT, "pasivo_corriente", "financiamiento", "deuda"),
        account(CAPITAL, "patrimonio", "financiamiento", "capital_comun"),
        account(RETAINED, "patrimonio", "cierre_sin_flujo", "retenidas"),
        account(RESULT, "patrimonio", "cierre_sin_flujo", "resultado_ejercicio"),
        account(RESERVE, "patrimonio", "sin_flujo", "reserva_legal"),
        account(DIVIDEND, "cierre_patrimonio", "sin_flujo", "dividendos_declarados"),
        account(PAYABLE, "pasivo_corriente", "financiamiento", "dividendos_por_pagar"),
        account(INCOME, "ingreso_operativo", "parte_utilidad"),
        account(GAIN, "ingreso_no_operativo", "parte_utilidad"),
        account(EXPENSE, "gasto_operativo", "parte_utilidad"),
        account(LOSS, "gasto_no_operativo", "parte_utilidad"),
    ]

    def balances(rows):
        return {code: Balance(code, D(max(amount, 0)), D(max(-amount, 0)))
                for code, amount in rows.items()}

    periods = [Period(opening, "balance_cerrado", balances=balances(initial), tax_rate=D(0)),
               Period(2025, mode, balances=balances(final), tax_rate=D(0), movements=list(moves))]
    return Dataset(accounts, periods)


def move(code, section, kind, amount, non_cash=False):
    return CashflowMovement(code, section, kind, D(amount), non_cash)


def test_resultado_en_precierre_se_presenta_una_vez_y_requiere_correccion():
    data = ledger({CASH: 100, RETAINED: -100},
                  {CASH: 180, RETAINED: -100, RESULT: -80, INCOME: -80})
    result = compute_all(data, 2025)
    balance = result["balance"]
    assert balance["totals"]["patrimonio"] == 180
    assert balance["totals"]["retenidas_cierre"] == 180
    assert result["validation"]["provisional"]
    assert any(check["key"] == "cierre_patrimonio" for check in result["validation"]["checks"])


def test_cerrado_con_resultado_separado_tiene_puente_y_arrastra_el_cierre_correcto():
    data = ledger({CASH: 100, RETAINED: -100},
                  {CASH: 180, RETAINED: -100, RESULT: -80, INCOME: -80},
                  mode="estados_cerrados")
    payload = compute_balance(data, 2025)
    assert payload["totals"]["retenidas_cierre"] == 100
    assert payload["totals"]["resultado_registrado_separado"] == 80
    assert payload["totals"]["patrimonio"] == 180
    assert payload["checks"]["retenidas"]["conciliado"]
    assert retained_opening(data, 2025) == 180


def test_balance_sin_resultados_y_apertura_no_consecutiva_son_insuficientes():
    for data in (ledger({}, {CASH: 100, RETAINED: -100}, mode="balance_cerrado"),
                 ledger({}, {CASH: 100, CAPITAL: -100}, opening=2023)):
        report = compute_all(data, 2025)
        assert report["cashflow"] is None
        assert report["balance"]["checks"]["retenidas"] is None
        assert report["validation"]["provisional"]


@pytest.mark.parametrize(("proceeds", "purchase"), [(75, 0), (50, 0), (60, 70)])
def test_venta_con_ganancia_perdida_o_capex_simultaneo(proceeds, purchase):
    opening = {CASH: 1000, PPE: 100, ACCUM: -40, CAPITAL: -1000, RETAINED: -60}
    ending = {CASH: 1000 + proceeds - purchase, PPE: purchase, CAPITAL: -1000, RETAINED: -60}
    ending[GAIN if proceeds >= 60 else LOSS] = 60 - proceeds
    movements = [move(PPE, "inversion", "venta", proceeds),
                 move(PPE, "inversion", "valor_en_libros_baja", 60, True)]
    if purchase:
        movements.append(move(PPE, "inversion", "compra", -purchase))
    result = compute_cashflow(ledger(opening, ending, moves=movements), 2025, 2024)
    assert result["totals"]["flujo_operacion"] == 0
    assert result["totals"]["flujo_inversion"] == proceeds - purchase
    assert result["totals"]["compras_activos_fijos"] == purchase
    assert result["totals"]["fcl"] == -purchase
    assert result["checks"]["conciliacion"]["conciliado"]
    assert not [w for w in result["warnings"] if w["level"] == "error"]


@pytest.mark.parametrize(("account", "mode"), [(DEBT, "prestamo"), (CAPITAL, "aporte"),
                                             (RESERVE, "reclasificacion")])
def test_altas_compensadas_necesitan_soporte_aunque_la_caja_concilie(account, mode):
    initial = {CASH: 1000, CAPITAL: -1000}
    ending = {**initial, PPE: 120, account: initial.get(account, 0) - 120}
    unresolved = compute_all(ledger(initial, ending), 2025)
    assert unresolved["validation"]["provisional"]
    assert any(w["code"] == "posible_operacion_sin_efectivo" for w in unresolved["cashflow"]["warnings"])
    declared = [move(PPE, "inversion", "compra", -120, True),
                move(account, "financiamiento", mode, 120, True)]
    flow = compute_cashflow(ledger(initial, ending, moves=declared), 2025, 2024)
    assert [flow["totals"][k] for k in ("flujo_inversion", "flujo_financiamiento", "fcl")] == [0, 0, 0]
    assert flow["checks"]["conciliacion"]["conciliado"]


def test_reclasificacion_de_activo_y_provision_no_se_cuentan_como_efectivo():
    initial = {CASH: 1000, PPE: 100, CAPITAL: -1100}
    ending = {CASH: 1000, PPE: 60, INVENTORY: 40, CAPITAL: -1100, ALLOWANCE: -12, EXPENSE: 12}
    moves = [move(PPE, "inversion", "reclasificacion", 40, True),
             move(INVENTORY, "operacion", "reclasificacion", -40, True),
             move(ALLOWANCE, "operacion", "provision", 12)]
    flow = compute_cashflow(ledger(initial, ending, moves=moves), 2025, 2024)
    assert flow["totals"]["utilidad_neta"] == -12
    assert flow["totals"]["flujo_operacion"] == flow["totals"]["flujo_inversion"] == 0
    assert flow["checks"]["conciliacion"]["conciliado"]


def test_perdida_en_efectivo_y_movimientos_brutos_de_principal():
    initial = {CASH: 1000, CAPITAL: -1000}
    ending = {CASH: 1047, CAPITAL: -1000, EXPENSE: 48, DEBT: -95}
    moves = [move(DEBT, "financiamiento", "prestamo", 120),
             move(DEBT, "financiamiento", "pago_deuda", -25)]
    flow = compute_cashflow(ledger(initial, ending, moves=moves), 2025, 2024)
    assert flow["totals"]["flujo_operacion"] == -48
    assert flow["totals"]["flujo_financiamiento"] == 95
    assert [row["amount"] for row in flow["lines"] if row["key"].startswith("fin_mov:")] == [120, -25]
    assert flow["checks"]["conciliacion"]["conciliado"]


def test_separar_pago_de_dividendos_de_declaracion_y_reclasificar_deuda():
    initial = {CASH: 1000, CAPITAL: -940, DEBT: -60}
    ending = {CASH: 970, CAPITAL: -940, DIVIDEND: 40, PAYABLE: -10, SHORT_DEBT: -60}
    moves = [move(DEBT, "financiamiento", "reclasificacion", -60, True),
             move(SHORT_DEBT, "financiamiento", "reclasificacion", 60, True),
             move(PAYABLE, "financiamiento", "dividendo", -30)]
    flow = compute_cashflow(ledger(initial, ending, moves=moves), 2025, 2024)
    assert flow["totals"]["dividendos_pagados"] == 30
    assert flow["totals"]["flujo_financiamiento"] == -30
    assert flow["checks"]["conciliacion"]["conciliado"]

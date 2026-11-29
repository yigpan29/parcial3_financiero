"""Pruebas del motor financiero contra los fixtures del Anexo E y los valores
de aceptacion del PRD (T03, T08-T14, T17, T18, T22, T27).

Las referencias 2024 del PDF se validan contra los calculos del motor, no
contra valores escritos a mano en los reportes.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.engine import (
    compute_all, compute_analysis, compute_cashflow, compute_extras, compute_income,
)
from app.engine.balance import compute_balance
from app.engine.money import D
from app.engine.ratios import compute_ratios, metrics
from app.engine.validation import compute_validation
from app.seedload import build_dataset, fixtures_2024


@pytest.fixture(scope="module")
def data():
    return build_dataset()


@pytest.fixture(scope="module")
def fixtures():
    return fixtures_2024()


def money(value) -> Decimal:
    return D(value).quantize(Decimal("0.01"))


# ---------------------------------------------------------------- T03
def test_balanza_2025_cuadra_en_20116250(data):
    period = data.periods[2025]
    debit = sum(b.debit for b in period.balances.values())
    credit = sum(b.credit for b in period.balances.values())
    assert len(period.balances) == 50
    assert debit == credit == Decimal("20116250.00")


# ---------------------------------------------------------------- T09
def test_resultados_2024_contra_fixtures(data, fixtures):
    totals = compute_income(data, 2024)["totals"]
    assert money(totals["ventas_netas"]) == money(fixtures["ventas_netas"])
    assert money(totals["costo_ventas"]) == money(fixtures["costo_ventas"])
    assert money(totals["utilidad_bruta"]) == money(fixtures["utilidad_bruta"])
    assert money(totals["gastos_operativos"]) == money(fixtures["gastos_operativos"])
    assert money(totals["uaii"]) == money(fixtures["uaii"])
    assert money(totals["uai"]) == money(fixtures["uai"])
    assert money(totals["isr"]) == money(fixtures["isr"])
    assert money(totals["utilidad_neta"]) == money(fixtures["utilidad_neta"])
    assert money(totals["upa"]) == money(fixtures["upa"])


# ---------------------------------------------------------------- T08
def test_balance_2024_contra_fixtures(data, fixtures):
    result = compute_balance(data, 2024, 2023)
    totals = result["totals"]
    assert money(totals["activos_corrientes"]) == money(fixtures["activos_corrientes"])
    assert money(totals["activos_fijos_netos"]) == money(fixtures["activos_fijos_netos"])
    assert money(totals["activos_totales"]) == money(fixtures["activos_totales"])
    assert money(totals["pasivos_corrientes"]) == money(fixtures["pasivos_corrientes"])
    assert money(totals["pasivos_totales"]) == money(fixtures["pasivos_totales"])
    assert money(totals["patrimonio"]) == money(fixtures["patrimonio"])
    assert result["checks"]["cuadre"]["conciliado"] is True
    assert result["checks"]["retenidas"]["conciliado"] is True
    assert money(totals["retenidas_cierre"]) == Decimal("1976250.00")


# ---------------------------------------------------------------- T10
def test_resultados_2025(data):
    totals = compute_income(data, 2025)["totals"]
    assert money(totals["ventas_netas"]) == Decimal("9311000.00")
    assert money(totals["costo_ventas"]) == Decimal("6271000.00")
    assert money(totals["utilidad_bruta"]) == Decimal("3040000.00")
    assert money(totals["gastos_operativos"]) == Decimal("2522000.00")
    assert money(totals["uaii"]) == Decimal("518000.00")
    assert money(totals["uai"]) == Decimal("278000.00")
    assert money(totals["isr"]) == Decimal("69500.00")
    assert money(totals["utilidad_neta"]) == Decimal("208500.00")


# ---------------------------------------------------------------- T11
def test_retenidas_2025(data):
    totals = compute_balance(data, 2025, 2024)["totals"]
    assert money(totals["retenidas_iniciales"]) == Decimal("1976250.00")
    assert money(totals["dividendos_decretados"]) == Decimal("83000.00")
    assert money(totals["retenidas_cierre"]) == Decimal("2101750.00")
    assert money(totals["activos_totales"]) == Decimal("7793750.00")
    assert money(totals["pasivos_totales"]) == Decimal("4292000.00")
    assert money(totals["patrimonio"]) == Decimal("3501750.00")
    assert money(totals["activos_totales"]) == money(totals["pasivo_patrimonio"])


# ---------------------------------------------------------------- T12
def test_flujo_2024_contra_fixtures(data, fixtures):
    totals = compute_cashflow(data, 2024, 2023)["totals"]
    assert money(totals["flujo_operacion"]) == money(fixtures["flujo_operacion"])
    assert money(totals["flujo_inversion"]) == money(fixtures["flujo_inversion"])
    assert money(totals["flujo_financiamiento"]) == money(fixtures["flujo_financiamiento"])
    assert money(totals["cambio_caja"]) == money(fixtures["cambio_caja"])
    assert money(totals["caja_final_registrada"]) == money(fixtures["caja_final"])
    assert money(totals["diferencia_conciliacion"]) == Decimal("0.00")
    assert money(totals["fcl"]) == money(fixtures["fcl"])
    assert money(totals["dividendos_pagados"]) == Decimal("177000.00")
    assert money(totals["compras_activos_fijos"]) == Decimal("330000.00")


# ---------------------------------------------------------------- T13
def test_flujo_2025(data):
    result = compute_cashflow(data, 2025, 2024)
    totals = result["totals"]
    assert money(totals["flujo_operacion"]) == Decimal("194500.00")
    assert money(totals["flujo_inversion"]) == Decimal("-775000.00")
    assert money(totals["flujo_financiamiento"]) == Decimal("481000.00")
    assert money(totals["cambio_caja"]) == Decimal("-99500.00")
    assert money(totals["caja_final_registrada"]) == Decimal("337750.00")
    assert money(totals["diferencia_conciliacion"]) == Decimal("0.00")
    assert money(totals["dividendos_pagados"]) == Decimal("89000.00")
    assert money(totals["compras_activos_fijos"]) == Decimal("775000.00")
    assert money(totals["fcl"]) == Decimal("-669500.00")
    assert result["checks"]["conciliacion"]["conciliado"] is True
    codes = [w["code"] for w in result["warnings"]]
    assert "cuentas_sin_clasificacion_flujo" not in codes
    assert "flujo_no_concilia" not in codes


# ---------------------------------------------------------------- T07
def test_contracuentas_restan_dentro_de_su_rubro(data):
    """Depreciacion, amortizacion y estimacion reducen su rubro una sola vez."""
    totals = compute_balance(data, 2025, 2024)["totals"]

    # Activos fijos brutos 6,785,000 menos depreciacion acumulada 2,662,000.
    assert data.sum_tag(2025, "activo_fijo_bruto") == Decimal("6785000.00")
    assert data.sum_tag(2025, "depreciacion_acumulada") == Decimal("-2662000.00")
    assert money(totals["activos_fijos_netos"]) == Decimal("4123000.00")

    # Intangibles 410,000 menos amortizacion 194,000 mas inversiones 250,000.
    assert money(totals["otros_activos"]) == Decimal("466000.00")

    # CxC netas de estimacion, sin restarla dos veces.
    assert data.sum_tag(2025, "cxc", "contra_cxc") == Decimal("1295000.00")
    assert money(totals["activos_corrientes"]) == Decimal("3204750.00")

    # La contracuenta de ingresos reduce las ventas, no los gastos.
    income = compute_income(data, 2025)["totals"]
    assert money(income["devoluciones"]) == Decimal("229000.00")
    assert money(income["ventas_netas"]) == (
        money(income["ventas_brutas"]) - money(income["devoluciones"]))


# ---------------------------------------------------------------- T15
def test_variacion_horizontal_con_base_cero_y_negativa():
    """Base cero: relativa N/D por division entre cero, absoluta visible.
    Base negativa: la relativa se mide sobre |base| y conserva el signo de la
    variacion absoluta."""
    from app.engine.analysis import _horizontal

    absolute, relative, reason = _horizontal(Decimal("100"), Decimal("0"))
    assert absolute == Decimal("100")
    assert relative is None
    assert "división entre cero" in reason

    absolute, relative, reason = _horizontal(Decimal("50"), Decimal("-100"))
    assert absolute == Decimal("150")
    assert relative == Decimal("1.5")
    assert reason is None

    absolute, relative, reason = _horizontal(Decimal("80"), Decimal("100"))
    assert absolute == Decimal("-20")
    assert relative == Decimal("-0.2")
    assert reason is None

    absolute, relative, reason = _horizontal(None, None)
    assert absolute is None and relative is None and "sin datos" in reason


def test_cuenta_presente_solo_en_un_periodo_aparece_en_el_analisis():
    """Una cuenta nueva aparece en ambos analisis; su base cero da N/D."""
    from app.engine.dataset import Balance

    dataset = build_dataset()
    dataset.periods[2025].balances["1.1.09"] = Balance(
        "1.1.09", debit=Decimal("25000.00"))
    result = compute_analysis(dataset, 2025, 2024)

    row = next(r for r in result["balance_rows"] if r["account_code"] == "1.1.09")
    assert row["amount_target"] == Decimal("25000.00")
    assert row["amount_base"] is None
    assert row["variacion_absoluta"] == Decimal("25000.00")
    assert row["variacion_relativa"] is None
    assert "división entre cero" in row["variacion_reason"]
    assert row["solo_en"] == "objetivo"
    assert row["vertical_target"] is not None


# ---------------------------------------------------------------- T14
def test_trece_razones_y_dupont(data):
    result = compute_ratios(data, 2025, 2024)
    assert len(result["ratios"]) == 13
    by_key = {r["key"]: r for r in result["ratios"]}

    m = metrics(data, 2025, 2024)
    assert by_key["margen"]["value"] == D("208500") / D("9311000")
    assert by_key["rotacion_inventario"]["value"] == D("9311000") / D("1440000")
    assert by_key["ppc"]["value"] == D("1295000") / (D("9311000") / D("360"))
    assert by_key["circulante"]["value"] == D("3204750") / D("1892000")
    assert by_key["rapida"]["value"] == (D("3204750") - D("1440000")) / D("1892000")
    assert by_key["deuda_activos"]["value"] == D("4292000") / D("7793750")
    assert by_key["interes_ganado"]["value"] == D("518000") / D("214000")
    assert by_key["cobertura_fijos"]["value"] == (D("518000") + D("156000")) / (
        D("214000") + D("156000"))

    # Todas las razones de ambos años son calculables con los datos del caso.
    for ratio in result["ratios"]:
        assert ratio["value"] is not None, ratio["key"]
        assert ratio["value_base"] is not None, ratio["key"]
        assert ratio["industry"] is not None, ratio["key"]
        assert ratio["status"] in {"favorable", "aceptable", "desfavorable"}
        assert ratio["trend"] in {"mejora", "deterioro", "estable"}

    # Du Pont: ROE = ROA / (1 - pasivos/activos) coincide con UN / patrimonio.
    target = [s for s in result["dupont"]["series"] if s["serie"] == "target"][0]
    direct = D(m["utilidad_neta"]) / D(m["patrimonio"])
    assert abs(D(target["roe"]) - direct) < Decimal("0.0000000001")
    assert len(result["comments"]) == 4


def test_semaforo_10_por_ciento(data):
    by_key = {r["key"]: r for r in compute_ratios(data, 2025, 2024)["ratios"]}
    # Margen 2.24% contra 4.5% de industria: desviacion mayor al 10%.
    assert by_key["margen"]["status"] == "desfavorable"
    # Rotacion de activos fijos 2.26 contra 2.4: desviacion menor al 10%.
    assert by_key["rotacion_fijos"]["status"] == "aceptable"
    # PPC menor es favorable; 50.07 dias contra 45 de industria.
    assert by_key["ppc"]["direction"] == "menor"
    assert by_key["ppc"]["status"] == "desfavorable"


def test_division_por_cero_devuelve_nd(data):
    """Una razon sin denominador devuelve N/D con motivo, nunca NaN."""

    dataset = build_dataset()
    period = dataset.periods[2025]
    for code in [c for c in period.balances if dataset.accounts[c].has_tag("inventario")]:
        period.balances.pop(code)
    by_key = {r["key"]: r for r in compute_ratios(dataset, 2025, 2024)["ratios"]}
    assert by_key["rotacion_inventario"]["value"] is None
    assert "division entre cero" in by_key["rotacion_inventario"]["reason"]
    assert by_key["rotacion_inventario"]["status"] == "no_calculable"


# ---------------------------------------------------------------- T17 y escudo fiscal
def test_indicadores_complementarios(data):
    extras = compute_extras(data, 2025, 2024)

    products = extras["ventas_por_producto"]
    assert money(products["total_productos"]) == Decimal("9540000.00")
    assert money(products["diferencia"]) == Decimal("0.00")
    assert products["conciliado"] is True

    shield = extras["escudo_fiscal"]
    assert money(shield["valor"]) == Decimal("106500.00")
    assert money(shield["escenario_sin_gastos"]["uai"]) == Decimal("704000.00")
    assert money(shield["escenario_sin_gastos"]["isr"]) == Decimal("176000.00")
    assert money(shield["escenario_sin_gastos"]["flujo_operacion"]) == Decimal("88000.00")

    cost = extras["costo_despues_impuestos"]
    assert money(cost["items"][0]["costo_neto"]) == Decimal("160500.00")   # 214000 x 0.75
    assert money(cost["items"][1]["costo_neto"]) == Decimal("117000.00")   # 156000 x 0.75

    book = extras["valor_libros_pu"]
    assert money(book["valor_libros"]) == Decimal("17.51")                 # 3501750 / 200000
    assert money(book["dpa"]) == Decimal("0.42")                           # 83000 / 200000
    assert book["pu"] is None
    assert "precio de mercado" in book["pu_reason"]

    bridge = extras["utilidad_vs_flujo"]
    assert money(bridge["series"][1]["diferencia"]) == Decimal("-14000.00")
    assert len(bridge["principales_ajustes_capital_trabajo"]) == 3

    credit = extras["costo_politica_credito"]
    assert credit["valor"] > 0
    assert "Costo adicional" in credit["interpretacion"]


# ---------------------------------------------------------------- T18
def test_dupont_descompuesto_suma_el_cambio_de_roe(data):
    dupont = compute_extras(data, 2025, 2024)["dupont_descompuesto"]
    assert dupont["conciliado"] is True
    total = D(dupont["cambio_roe"])
    effects = sum(D(e["efecto"]) for e in dupont["efectos"])
    assert abs(total - effects) < Decimal("0.0000000001")
    roe_2024 = D(dupont["pasos"][0]["valor"])
    roe_2025 = D(dupont["pasos"][3]["valor"])
    assert abs(roe_2024 - D("458250") / D("3376250")) < Decimal("0.0000000001")
    assert abs(roe_2025 - D("208500") / D("3501750")) < Decimal("0.0000000001")


# ---------------------------------------------------------------- RF-12
def test_panel_de_validacion_caso_base(data):
    validation = compute_validation(data, 2025, 2024)
    by_key = {c["key"]: c for c in validation["checks"]}
    assert by_key["balanza"]["status"] == "ok"
    assert by_key["balance"]["status"] == "ok"
    assert by_key["retenidas"]["status"] == "ok"
    assert by_key["caja"]["status"] == "ok"
    assert by_key["isr"]["status"] == "ok"
    assert by_key["ventas"]["status"] == "ok"
    assert by_key["mapeo"]["status"] == "ok"
    assert by_key["naturaleza"]["status"] == "ok"
    assert validation["provisional"] is False
    assert validation["status"] == "ok"


def test_isr_de_2024_coincide_con_la_referencia(data):
    detail = compute_income(data, 2024)["isr_detail"]
    assert money(detail["calculado"]) == Decimal("152750.00")
    assert money(detail["referencia"]) == Decimal("152750.00")
    assert money(detail["diferencia"]) == Decimal("0.00")
    assert detail["editable"] is False


# ---------------------------------------------------------------- T22
def test_cambiar_intereses_no_mueve_la_uaii(data):
    dataset = build_dataset()
    before = compute_income(dataset, 2025)["totals"]
    period = dataset.periods[2025]
    from app.engine.dataset import Balance

    period.balances["6.3.01"] = Balance("6.3.01", debit=Decimal("314000.00"))
    after = compute_income(dataset, 2025)["totals"]

    assert after["uaii"] == before["uaii"]                      # UAII no cambia
    assert after["uai"] == before["uai"] - Decimal("100000.00")
    assert after["isr"] == after["uai"] * Decimal("0.25")
    assert after["utilidad_neta"] == after["uai"] - after["isr"]

    ratios = {r["key"]: r for r in compute_ratios(dataset, 2025, 2024)["ratios"]}
    assert ratios["interes_ganado"]["value"] == D("518000") / D("314000")


def test_compute_all_entrega_los_siete_modulos(data):
    result = compute_all(data, 2025, 2024)
    for key in ("income", "balance", "cashflow", "ratios", "analysis", "extras", "validation"):
        assert result[key] is not None, key
    assert result["meta"]["year"] == 2025
    assert result["meta"]["base_year"] == 2024
    assert result["meta"]["input_type"] == "balanza_precierre"


def test_periodo_sin_comparativo_no_rompe(data):
    """2023 solo tiene balance: el flujo y las razones quedan sin calcular."""
    result = compute_all(data, 2023, None)
    assert result["cashflow"] is None
    assert result["balance"]["totals"]["activos_totales"] == Decimal("6731000.00")

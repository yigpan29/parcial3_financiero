"""Modulo 7 - indicadores complementarios: valores del caso original y casos
extremos (perdidas, balance descuadrado, patrimonio negativo, 2023 sin
resultados, ventas por producto faltantes) y exportaciones.

Los valores esperados salen de las cifras del enunciado, no de la salida del motor.
"""

from __future__ import annotations

import io
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from app.engine import compute_all
from app.engine.dataset import Balance
from app.engine.extras import compute_extras
from app.engine.ratios import INSUFFICIENT, NON_POSITIVE_EQUITY
from app.export import pdf as pdf_export
from app.export import xlsx as xlsx_export
from app.export.report import build_report
from app.seedload import build_dataset

D = Decimal
EXACT = Decimal("0.0000000001")


def _dataset(**edits):
    dataset = build_dataset()
    for code, debit in edits.items():
        code = code.replace("_", ".")
        dataset.periods[2025].balances[code] = Balance(code, debit=D(debit))
    return dataset


@pytest.fixture(scope="module")
def base():
    return compute_extras(build_dataset(), 2025, 2024)


@pytest.fixture(scope="module")
def loss():
    # Costo de materiales 3,910,000 -> 4,410,000: UAI = 278,000 - 500,000 = -222,000.
    return compute_extras(_dataset(**{"5_4_01": "4410000"}), 2025, 2024)


@pytest.fixture(scope="module")
def year_2024():
    return compute_extras(build_dataset(), 2024, 2023)


# ------------------------------------------------------------ 1. escudo fiscal
def test_escudo_fiscal_caso_original(base):
    shield = base["escudo_fiscal"]
    assert shield["teorico"] == D("106500")                     # 426,000 x 25%
    assert shield["ahorro_efectivo"] == D("106500")             # 176,000 - 69,500
    assert shield["no_aprovechado"] == 0 and shield["advertencia"] is None
    assert shield["escenario_sin_gastos"]["uai"] == D("704000")
    assert shield["escenario_sin_gastos"]["isr"] == D("176000")
    assert shield["escenario_sin_gastos"]["utilidad_neta"] == D("528000")
    assert shield["escenario_sin_gastos"]["flujo_operacion"] == D("88000")
    assert shield["substitution_display"] == "(382,000 + 44,000) × 25% = 106,500"


def test_escudo_fiscal_con_perdida(loss):
    shield = loss["escudo_fiscal"]
    assert shield["escenario_actual"]["uai"] == D("-222000")
    assert shield["escenario_actual"]["isr"] == 0
    assert shield["teorico"] == D("106500")
    assert shield["escenario_sin_gastos"]["uai"] == D("204000")
    assert shield["escenario_sin_gastos"]["isr"] == D("51000")
    assert shield["ahorro_efectivo"] == D("51000")
    assert shield["no_aprovechado"] == D("55500")
    assert shield["escenario_actual"]["flujo_operacion"] == D("-236000")
    assert shield["escenario_sin_gastos"]["flujo_operacion"] == D("-287000")
    assert shield["escenario_sin_gastos"]["utilidad_neta"] == D("153000")   # 204,000 - 51,000
    assert "no hay suficiente utilidad gravable" in shield["advertencia"]


# ------------------------------------------------------------ 2. costo despues de ISR
def test_costo_despues_de_impuestos(base, loss):
    items = {i["concepto"]: i for i in base["costo_despues_impuestos"]["items"]}
    assert items["Intereses"]["costo_neto"] == D("160500")
    assert items["Arrendamientos"]["costo_neto"] == D("117000")
    assert items["Intereses"]["ahorro_efectivo"] == D("53500")            # utilidad suficiente
    assert base["costo_despues_impuestos"]["advertencia"] is None

    cost = loss["costo_despues_impuestos"]
    items = {i["concepto"]: i for i in cost["items"]}
    assert items["Intereses"]["costo_neto"] == D("160500")                # teorico se conserva
    assert items["Intereses"]["ahorro_efectivo"] == 0                     # UAI sigue negativa
    assert items["Intereses"]["costo_neto_efectivo"] == D("214000")
    # En conjunto: UAI -222,000 + 370,000 = 148,000 -> ISR 37,000 aprovechable.
    assert cost["total"]["ahorro_efectivo"] == D("37000")
    assert cost["total"]["costo_neto_efectivo"] == D("333000")
    assert "no alcanza para deducir plenamente" in cost["advertencia"]


# ------------------------------------------------------------ 3. valor en libros
def test_valor_en_libros_comparativo(base):
    rows = {r["year"]: r for r in base["valor_libros_pu"]["comparativo"]}
    assert rows[2024]["valor_libros"] == D("3376250") / D("200000")       # 16.88
    assert rows[2025]["valor_libros"] == D("3501750") / D("200000")       # 17.51
    assert rows[2024]["upa"] == D("458250") / D("200000")
    assert rows[2025]["upa"] == D("208500") / D("200000")
    assert rows[2024]["dpa"] == D("183000") / D("200000")                 # 0.915
    assert rows[2025]["dpa"] == D("83000") / D("200000")                  # 0.415
    for year in (2024, 2025):
        assert rows[year]["pu"] is None                                   # sin precio inventado
        assert "precio de mercado" in rows[year]["pu_reason"]
    assert base["valor_libros_pu"]["valor_libros"] == rows[2025]["valor_libros"]


def test_pu_con_precio_capturado_y_sin_precio_inventado():
    dataset = build_dataset()
    dataset.periods[2025].market_price = D("20")
    rows = {r["year"]: r for r in compute_extras(dataset, 2025, 2024)["valor_libros_pu"]["comparativo"]}
    assert rows[2025]["pu"] == D("20") / (D("208500") / D("200000"))
    assert rows[2024]["pu"] is None                                       # 2024 no tiene precio


def test_valor_en_libros_con_patrimonio_negativo():
    book = compute_extras(_dataset(**{"5_4_01": "8910000"}), 2025, 2024)["valor_libros_pu"]
    row = book["comparativo"][1]
    assert row["valor_libros"] < 0
    assert "Patrimonio no positivo" in row["valor_libros_reason"]


# ------------------------------------------------------------ 4. utilidad vs. flujo
@pytest.mark.parametrize("year,expected,wc_total", [
    (2025, [("inventarios", "-285000"), ("cxc_netas", "-267000"), ("2.1.02.02", "125000")],
     "-440000"),
    (2024, [("inventarios", "-85000"), ("cxc_netas", "-77000"), ("2.1.02.02", "45000")],
     "-94000"),
])
def test_tres_grupos_de_capital_de_trabajo(base, year, expected, wc_total):
    serie = next(s for s in base["utilidad_vs_flujo"]["series"] if s["year"] == year)
    groups = [(g["grupo"], g["efecto"]) for g in serie["principales_grupos"]]
    assert groups == [(key, D(value)) for key, value in expected]
    check = serie["verificacion_agrupamiento"]
    assert check["cuadra"] is True
    assert check["suma_grupos"] == check["suma_cuentas"] == D(wc_total)
    assert serie["cambio_capital_trabajo"] == D(wc_total)       # el flujo total no cambia
    assert serie["principales_grupos"][0]["sentido"] == "consume efectivo"


def test_diferencias_utilidad_flujo_y_desglose(base):
    series = {s["year"]: s for s in base["utilidad_vs_flujo"]["series"]}
    assert series[2024]["diferencia"] == D("276000")             # 734,250 - 458,250
    assert series[2025]["diferencia"] == D("-14000")             # 194,500 - 208,500
    detail = base["utilidad_vs_flujo"]["desglose_por_cuenta"]
    assert {"2024", "2025"} <= set(detail)
    codes = {r["code"] for r in detail["2025"]}
    assert {"1.1.03", "1.1.10", "1.1.11.01", "1.1.11.02", "1.1.11.03"} <= codes


# ------------------------------------------------------------ 5. Du Pont descompuesto
def test_dupont_caso_original(base):
    dupont = base["dupont_descompuesto"]
    assert dupont["conciliado"] is True and dupont["suma_cuadra"] is True
    assert abs(dupont["pasos"][0]["valor"] - D("458250") / D("3376250")) < EXACT
    assert abs(dupont["pasos"][3]["valor"] - D("208500") / D("3501750")) < EXACT
    effects = [round(e["efecto"] * 100, 2) for e in dupont["efectos"]]
    assert effects == [D("-7.89"), D("-0.15"), D("0.42")]
    assert "orden de sustitución" in dupont["nota_orden"]


def test_dupont_con_balance_descuadrado():
    dupont = compute_extras(_dataset(**{"6_3_01": "300000"}), 2025, 2024)["dupont_descompuesto"]
    assert dupont["suma_cuadra"] is True                     # la suma matematica se cumple...
    assert dupont["conciliado"] is False                     # ...pero no la conciliacion
    assert "el balance no cuadra" in dupont["conciliacion_mensaje"]
    assert round(dupont["pasos"][3]["valor"] * 100, 2) == D("4.11")
    assert round(dupont["roe_directo_objetivo"] * 100, 2) == D("4.19")


def test_dupont_con_patrimonio_negativo_no_se_interpreta():
    dupont = compute_extras(_dataset(**{"5_4_01": "8910000"}), 2025, 2024)["dupont_descompuesto"]
    assert all(step["valor"] is None for step in dupont["pasos"])
    assert all(effect["efecto"] is None for effect in dupont["efectos"])
    assert dupont["suma_efectos"] is None and dupont["conciliado"] is False
    assert dupont["componentes"]["objetivo"]["reason"] == NON_POSITIVE_EQUITY
    assert NON_POSITIVE_EQUITY in dupont["conciliacion_mensaje"]


# ------------------------------------------------------------ 6. datos insuficientes
def test_2023_sin_resultados(year_2024):
    serie_2023 = year_2024["utilidad_vs_flujo"]["series"][0]
    assert serie_2023["year"] == 2023
    assert serie_2023["utilidad_neta"] is None                   # no 0.00
    assert serie_2023["reason"].startswith(INSUFFICIENT)
    dupont = year_2024["dupont_descompuesto"]
    assert all(step["valor"] is None for step in dupont["pasos"])   # sin pasos intermedios
    assert dupont["componentes"]["base"]["reason"] == INSUFFICIENT
    rows = {r["year"]: r for r in year_2024["valor_libros_pu"]["comparativo"]}
    assert rows[2023]["upa"] is None and rows[2023]["dpa"] is None
    assert rows[2023]["valor_libros"] == D("3101000") / D("200000")   # el balance si existe


def test_sin_datos_por_producto(year_2024):
    products = year_2024["ventas_por_producto"]
    assert products["sin_datos"] is True
    assert products["diferencia"] is None and products["conciliado"] is None
    assert products["mensaje"].startswith("Sin datos por producto")


def test_ventas_por_producto_2025(base):
    products = base["ventas_por_producto"]
    assert products["sin_datos"] is False
    assert products["total_productos"] == D("9540000") and products["conciliado"] is True


# ------------------------------------------------------------ 7. presentacion
def test_sustituciones_legibles(base):
    credit = base["costo_politica_credito"]
    assert credit["valor"] == D("131125")
    assert credit["substitution_display"].startswith("(50.07 − 45.00) días × 25,863.89")
    assert credit["ppc_substitution_display"] == "1,295,000 / (9,311,000 / 360)"
    assert base["valor_libros_pu"]["valor_libros_display"] == "3,501,750 / 200,000"
    texts = " ".join([base["escudo_fiscal"]["formula"], base["costo_despues_impuestos"]["formula"],
                      credit["interpretacion"], base["utilidad_vs_flujo"]["nota"]])
    for wrong in ("depreciacion", "participacion", "operacion", "mas dias", "accion "):
        assert wrong not in texts


def _report(dataset, target=2025, base_year=2024):
    result = compute_all(dataset, target, base_year)
    result["scenario"] = {"id": 1, "name": "Prueba"}
    return build_report(result, "indicadores")


def test_exportacion_caso_original():
    report = _report(build_dataset())
    titles = [b["title"] for b in report["blocks"]]
    assert titles[2] == "3. Valor en libros, UPA, DPA y precio/utilidad 2024 - 2025"
    book = report["blocks"][2]["rows"]
    value_row = next(r for r in book if r["concepto"] == "Valor en libros por acción")
    assert value_row["2024"] == D("16.88125") and value_row["2025"] == D("17.50875")
    flow = next(b for b in report["blocks"] if b["title"].startswith("5. "))
    assert "Inventarios" in flow["rows"][1]["grupos"] and "-285,000.00" in flow["rows"][1]["grupos"]
    workbook = load_workbook(io.BytesIO(xlsx_export.render(report)))
    assert len(workbook.sheetnames) == len(report["blocks"])
    assert pdf_export.render(report)[:5] == b"%PDF-"


def test_exportacion_casos_extremos():
    report = _report(_dataset(**{"5_4_01": "4410000"}))
    shield = report["blocks"][0]
    effective = next(r for r in shield["rows"] if r["concepto"].startswith("Ahorro fiscal efectivo"))
    assert effective["actual"] == D("51000")
    assert any("no hay suficiente utilidad gravable" in note for note in shield["notes"])
    assert pdf_export.render(report)[:5] == b"%PDF-"

    report = _report(build_dataset(), 2024, 2023)
    flow = next(b for b in report["blocks"] if b["title"].startswith("5. "))
    assert flow["rows"][0]["utilidad_neta"] == "N/D"
    products = next(b for b in report["blocks"] if b["title"].startswith("4. "))
    assert products["rows"][0]["producto"].startswith("Sin datos por producto")
    workbook = load_workbook(io.BytesIO(xlsx_export.render(report)))
    values = [c.value for sheet in workbook.worksheets for row in sheet.iter_rows() for c in row]
    assert "N/D" in values
    assert pdf_export.render(report)[:5] == b"%PDF-"

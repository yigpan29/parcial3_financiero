"""Modulo 5 - razones financieras: resultados del caso, salvaguardas de
interpretacion (balance descuadrado, patrimonio no positivo, datos
insuficientes), semaforos de ambos años, comentarios dinamicos y exportaciones.

Los valores esperados se calculan aqui a partir de las cifras del enunciado,
no se copian de la salida del motor.
"""

from __future__ import annotations

import io
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from app.engine import compute_all
from app.engine.dataset import Balance
from app.engine.ratios import (
    INSUFFICIENT, NON_POSITIVE_EQUITY, _semaforo, compute_ratios, readable_substitution,
)
from app.export import pdf as pdf_export
from app.export import xlsx as xlsx_export
from app.export.fmt import fmt_cell, fmt_points
from app.export.report import build_report
from app.seedload import build_dataset

D = Decimal
EXACT = Decimal("0.0000000001")

EXPECTED = {
    2025: {
        "margen": D("208500") / D("9311000"),
        "roa": D("208500") / D("7793750"),
        "roe": D("208500") / D("3501750"),
        "rotacion_cxc": D("9311000") / D("1295000"),
        "ppc": D("1295000") / (D("9311000") / D("360")),
        "rotacion_inventario": D("9311000") / D("1440000"),
        "rotacion_fijos": D("9311000") / D("4123000"),
        "rotacion_activos": D("9311000") / D("7793750"),
        "circulante": D("3204750") / D("1892000"),
        "rapida": (D("3204750") - D("1440000")) / D("1892000"),
        "deuda_activos": D("4292000") / D("7793750"),
        "interes_ganado": D("518000") / D("214000"),
        "cobertura_fijos": (D("518000") + D("156000")) / (D("214000") + D("156000")),
    },
    2024: {
        "margen": D("458250") / D("8575000"),
        "roa": D("458250") / D("6985250"),
        "roe": D("458250") / D("3376250"),
        "rotacion_cxc": D("8575000") / D("1028000"),
        "ppc": D("1028000") / (D("8575000") / D("360")),
        "rotacion_inventario": D("8575000") / D("1155000"),
        "rotacion_fijos": D("8575000") / D("3730000"),
        "rotacion_activos": D("8575000") / D("6985250"),
        "circulante": D("2805250") / D("1559000"),
        "rapida": (D("2805250") - D("1155000")) / D("1559000"),
        "deuda_activos": D("3609000") / D("6985250"),
        "interes_ganado": D("783000") / D("165000"),
        "cobertura_fijos": (D("783000") + D("144000")) / (D("165000") + D("144000")),
    },
}


def _by_key(result):
    return {r["key"]: r for r in result["ratios"]}


def _dataset_with(code: str, debit: str):
    dataset = build_dataset()
    dataset.periods[2025].balances[code] = Balance(code, debit=Decimal(debit))
    return dataset


@pytest.fixture(scope="module")
def base_case():
    return compute_ratios(build_dataset(), 2025, 2024)


@pytest.fixture(scope="module")
def interest_300k():
    # Gastos por intereses 214,000 -> 300,000 (solo se cambia esa cuenta).
    return compute_ratios(_dataset_with("6.3.01", "300000"), 2025, 2024)


@pytest.fixture(scope="module")
def negative_equity():
    # Costo de materiales 3,910,000 -> 8,910,000: perdida que deja el patrimonio negativo.
    return compute_ratios(_dataset_with("5.4.01", "8910000"), 2025, 2024)


@pytest.fixture(scope="module")
def year_2024_vs_2023():
    return compute_ratios(build_dataset(), 2024, 2023)


# ------------------------------------------------------------ resultados originales
@pytest.mark.parametrize("key", sorted(EXPECTED[2025]))
def test_las_13_razones_originales_2024_y_2025(base_case, key):
    ratio = _by_key(base_case)[key]
    assert abs(ratio["value"] - EXPECTED[2025][key]) < EXACT
    assert abs(ratio["value_base"] - EXPECTED[2024][key]) < EXACT
    assert ratio["reason"] is None and ratio["reason_base"] is None
    assert ratio["provisional"] is False and ratio["provisional_base"] is False


def test_caso_base_no_es_provisional(base_case):
    assert base_case["provisional"] is False
    assert base_case["alertas"] == []


# ------------------------------------------------------------ Du Pont
def test_roe_directo_y_dupont_coinciden_con_balance_cuadrado(base_case):
    dupont = base_case["dupont"]
    assert dupont["conciliacion"]["valida"] is True
    for serie in dupont["series"]:
        assert serie["balance_cuadra"] is True
        assert serie["concilia"] is True
        assert abs(serie["roe"] - serie["roe_directo"]) < EXACT
        assert abs(serie["roe"] - serie["roa"] * serie["multiplicador"]) < EXACT
    target = dupont["series"][1]
    assert abs(target["roe_directo"] - EXPECTED[2025]["roe"]) < EXACT


def test_intereses_300k_descuadran_y_dupont_no_es_valido(interest_300k):
    result = interest_300k
    assert result["provisional"] is True
    assert result["provisional_target"] is True

    ratios = _by_key(result)
    # Las razones calculables se conservan, marcadas como provisionales.
    utilidad = (D("278000") - D("86000")) * D("0.75")          # UAI 192,000; ISR 25%
    patrimonio = D("1400000") + D("1976250") + utilidad - D("83000")
    assert abs(ratios["roe"]["value"] - utilidad / patrimonio) < EXACT     # 4.19%
    assert round(ratios["roe"]["value"] * 100, 2) == D("4.19")
    assert ratios["interes_ganado"]["value"] == D("518000") / D("300000")
    assert all(r["provisional"] for r in result["ratios"] if r["value"] is not None)

    # La formula Du Pont no se altera: su ROE se aparta del directo y se informa.
    dupont = result["dupont"]
    target = dupont["series"][1]
    assert target["balance_cuadra"] is False
    assert target["concilia"] is False
    assert round(target["roe"] * 100, 2) == D("4.11")
    assert round(target["roe_directo"] * 100, 2) == D("4.19")
    assert dupont["conciliacion"]["valida"] is False
    assert "no es válida" in dupont["conciliacion"]["mensaje"]
    assert "4.19%" in dupont["conciliacion"]["mensaje"]

    codes = {a["code"] for a in result["alertas"]}
    assert "balance_descuadrado_2025" in codes and "dupont_no_valido" in codes
    assert target["roe_coincide"] is False
    assert target["motivo_conciliacion"].startswith("Balance descuadrado (64,500.00)")


def test_intereses_492k_roe_cero_no_concilia_con_balance_descuadrado():
    """Con intereses de 492,000 la UAI es 0: utilidad neta 0 y ambos ROE valen 0%.
    Que coincidan numericamente no valida Du Pont si el balance no cuadra."""
    result = compute_ratios(_dataset_with("6.3.01", "492000"), 2025, 2024)
    metrics = result["metrics"]["target"]
    # UAI = 518,000 + 12,000 - 492,000 - 38,000 = 0
    assert metrics["uai"] == 0 and metrics["utilidad_neta"] == 0
    assert metrics["balance_cuadra"] is False
    assert metrics["diferencia_balance"] == D("208500")

    target = result["dupont"]["series"][1]
    assert target["roe"] == 0 and target["roe_directo"] == 0
    assert target["roe_coincide"] is True                   # coinciden numericamente...
    assert target["concilia"] is False                      # ...pero no concilia
    assert target["motivo_conciliacion"] == (
        "Balance descuadrado (208,500.00); los dos ROE coinciden, pero eso no valida la "
        "conciliación")
    conciliation = result["dupont"]["conciliacion"]
    assert conciliation["valida"] is False
    assert "no es válida" in conciliation["mensaje"]
    assert "coinciden en 0.00%" in conciliation["mensaje"]
    assert "208,500.00" in conciliation["mensaje"]
    assert "dupont_no_valido" in {a["code"] for a in result["alertas"]}

    # 2024 no se toca: sigue conciliando.
    assert result["dupont"]["series"][0]["concilia"] is True


@pytest.mark.parametrize("balanced,roe,direct,expected", [
    (True, "0.10", "0.10", True),          # balance cuadrado y ROE iguales
    (True, "0.10", "0.11", False),         # ROE distintos
    (False, "0.10", "0.10", False),        # ROE iguales pero balance descuadrado
    (False, "0", "0", False),              # caso de intereses = 492,000
])
def test_concilia_exige_balance_cuadrado_y_roe_coincidentes(balanced, roe, direct, expected):
    from app.engine.ratios import compute_dupont

    def metrics(roe_value):
        # Activos 1,000; pasivos 500 -> multiplicador 2; ventas 1,000; rotacion 1.
        net = D(roe_value) * 500
        return {"utilidad_neta": net, "ventas_netas": D(1000), "activos_totales": D(1000),
                "pasivos_totales": D(500),
                "patrimonio": net / D(direct) if D(direct) != 0 else D(500),
                "balance_cuadra": balanced, "diferencia_balance": D(0) if balanced else D(10),
                "datos_resultados": True, "datos_balance": True}

    target = metrics(roe)
    serie = compute_dupont(target, target, 2025, 2024)["series"][1]
    assert serie["concilia"] is expected


# ------------------------------------------------------------ patrimonio no positivo
def test_patrimonio_negativo_deja_roe_en_nd(negative_equity):
    result = negative_equity
    metrics = result["metrics"]["target"]
    assert metrics["patrimonio"] < 0
    assert metrics["utilidad_neta"] < 0

    roe = _by_key(result)["roe"]
    assert roe["value"] is None
    assert roe["reason"] == NON_POSITIVE_EQUITY
    assert roe["status"] == "no_calculable"            # nunca "favorable"
    assert roe["trend"] == "no_calculable"             # nunca "mejora"
    assert roe["difference"] is None

    target = result["dupont"]["series"][1]
    assert target["roe"] is None and target["multiplicador"] is None
    assert target["reason"] == NON_POSITIVE_EQUITY
    assert "patrimonio_no_positivo_2025" in {a["code"] for a in result["alertas"]}

    # La utilidad negativa con activos positivos sigue dando margen y ROA negativos.
    ratios = _by_key(result)
    assert ratios["margen"]["value"] < 0 and ratios["margen"]["status"] == "desfavorable"
    assert ratios["roa"]["value"] < 0


def test_utilidad_negativa_con_patrimonio_positivo_conserva_roe_negativo():
    # Costo de materiales 3,910,000 -> 4,410,000: perdida pequeña, patrimonio positivo.
    result = compute_ratios(_dataset_with("5.4.01", "4410000"), 2025, 2024)
    metrics = result["metrics"]["target"]
    assert metrics["utilidad_neta"] < 0 < metrics["patrimonio"]
    roe = _by_key(result)["roe"]
    assert roe["value"] == metrics["utilidad_neta"] / metrics["patrimonio"]
    assert roe["value"] < 0
    assert roe["status"] == "desfavorable" and roe["trend"] == "deterioro"


# ------------------------------------------------------------ datos insuficientes
def test_2023_sin_resultados_queda_nd_y_no_cero(year_2024_vs_2023):
    ratios = _by_key(year_2024_vs_2023)
    for key in ("margen", "roa", "roe", "rotacion_cxc", "ppc", "rotacion_inventario",
                "rotacion_fijos", "rotacion_activos", "interes_ganado", "cobertura_fijos"):
        assert ratios[key]["value_base"] is None, key
        assert ratios[key]["reason_base"] == INSUFFICIENT, key
        assert ratios[key]["status_base"] == "no_calculable", key
        assert ratios[key]["trend"] == "no_calculable", key
        assert ratios[key]["value"] is not None, key            # 2024 si se calcula

    # Las razones de balance de 2023 son datos reales y se conservan.
    assert ratios["circulante"]["value_base"] == D("2541000") / D("1430000")
    assert ratios["deuda_activos"]["value_base"] == D("3630000") / D("6731000")
    assert ratios["circulante"]["trend"] == "mejora"

    dupont = year_2024_vs_2023["dupont"]
    assert dupont["series"][0]["roe"] is None
    assert dupont["series"][0]["reason"] == INSUFFICIENT
    assert dupont["conciliacion"]["valida"] is True              # 2024 si concilia
    assert "sin_resultados_2023" in {a["code"] for a in year_2024_vs_2023["alertas"]}


# ------------------------------------------------------------ semaforos
def test_semaforos_de_2024_y_2025(base_case):
    ratios = _by_key(base_case)
    # 2024: margen 5.34% >= 4.5% favorable; rotacion de activos fijos 2.30 vs 2.40
    # (4.2% abajo) amarillo; deudas 51.67% vs 50% (3.3% arriba, menor es favorable)
    # amarillo; PPC 43.16 <= 45 favorable.
    assert ratios["margen"]["status_base"] == "favorable"
    assert ratios["rotacion_fijos"]["status_base"] == "aceptable"
    assert ratios["deuda_activos"]["status_base"] == "aceptable"
    assert ratios["ppc"]["status_base"] == "favorable"
    assert ratios["cobertura_fijos"]["status_base"] == "favorable"     # 3.00 = 3.00
    # 2025
    assert ratios["ppc"]["status"] == "desfavorable"                    # 50.07 > 45 (+11.3%)
    assert ratios["deuda_activos"]["status"] == "desfavorable"          # 55.07% (+10.1%)
    assert ratios["rotacion_inventario"]["status"] == "aceptable"       # 6.47 vs 7 (-7.6%)
    assert ratios["deuda_activos"]["difference_base"] == EXPECTED[2024]["deuda_activos"] - D("0.5")
    assert "criterio de evaluación definido por esta aplicación" in base_case["criterio_semaforo"]


@pytest.mark.parametrize("value,industry,direction,expected", [
    ("4.5", "4.5", "mayor", "favorable"),
    ("4.05", "4.5", "mayor", "aceptable"),        # exactamente 10% abajo
    ("4.04", "4.5", "mayor", "desfavorable"),
    ("45", "45", "menor", "favorable"),
    ("40", "45", "menor", "favorable"),           # menor es mejor
    ("49.5", "45", "menor", "aceptable"),         # exactamente 10% arriba
    ("49.6", "45", "menor", "desfavorable"),
    ("0.5", "0.5", "menor", "favorable"),
    ("0.56", "0.5", "menor", "desfavorable"),
])
def test_regla_del_semaforo_respeta_la_direccion(value, industry, direction, expected):
    status, _deviation = _semaforo(D(value), D(industry), direction)
    assert status == expected


# ------------------------------------------------------------ comentarios dinamicos
def _comment(result, category):
    return next(c for c in result["comments"] if c["category"] == category)


def test_comentarios_explican_que_paso_y_por_que(base_case):
    assert [c["category"] for c in base_case["comments"]] == [
        "Rentabilidad", "Utilización de activos", "Liquidez", "Utilización de deudas"]
    rent = _comment(base_case, "Rentabilidad")["text"]
    assert "pasó de 5.34% en 2024 a 2.24% en 2025" in rent
    assert "el costo de ventas (de 64.99% a 67.35% de las ventas" in rent
    assert "+8.58%" in rent and "+12.52%" in rent
    activos = _comment(base_case, "Utilización de activos")["text"]
    assert "5.07 días más que la industria" in activos and "131,125" in activos
    liquidez = _comment(base_case, "Liquidez")["text"]
    assert "menor que 1" in liquidez and "+170,000" in liquidez
    deudas = _comment(base_case, "Utilización de deudas")["text"]
    assert "Préstamos bancarios a largo plazo con +350,000" in deudas
    assert "58.69%" in deudas
    for comment in base_case["comments"]:
        assert comment["puntos"] and comment["text"] == " ".join(comment["puntos"])
        # Ortografia: sin las palabras sin tilde que tenia la version anterior.
        for wrong in ("Desviacion", "diagnostico", "Comparacion", "periodo anterior"):
            assert wrong not in comment["text"]


def test_comentarios_cambian_con_los_datos():
    # Bajar el costo de materiales a 3,000,000 mejora el margen: el texto debe decirlo.
    improved = compute_ratios(_dataset_with("5.4.01", "3000000"), 2025, 2024)
    rent = _comment(improved, "Rentabilidad")["text"]
    assert "El margen neto subió" in rent
    assert "El margen neto bajó" not in rent
    assert "Resultados provisionales" in rent        # el cambio descuadra el balance

    base = compute_ratios(build_dataset(), 2025, 2024)
    assert _comment(base, "Rentabilidad")["text"] != rent
    assert "El margen neto bajó" in _comment(base, "Rentabilidad")["text"]


def test_comentarios_con_patrimonio_negativo_y_sin_intereses(negative_equity):
    rent = _comment(negative_equity, "Rentabilidad")["text"]
    assert "no es interpretable" in rent
    assert "el margen y el ROA son negativos" in rent

    no_interest = compute_ratios(_dataset_with("6.3.01", "0"), 2025, 2024)
    deudas = _comment(no_interest, "Utilización de deudas")["text"]
    assert "no hay gastos por intereses" in deudas


def test_comentarios_con_datos_insuficientes(year_2024_vs_2023):
    rent = _comment(year_2024_vs_2023, "Rentabilidad")["text"]
    assert "no hay datos comparables de 2023 (datos insuficientes)" in rent
    assert rent.count("datos insuficientes") == 1


# ------------------------------------------------------------ presentacion
def test_sustitucion_legible_con_separador_de_miles(base_case):
    ratios = _by_key(base_case)
    assert ratios["margen"]["substitution_display"] == "208,500 / 9,311,000"
    assert ratios["ppc"]["substitution_display"] == "1,295,000 / (9,311,000 / 360)"
    assert ratios["interes_ganado"]["substitution_base_display"] == "783,000 / 165,000"
    # La sustitucion exacta original se conserva para la trazabilidad.
    assert ratios["margen"]["substitution"].startswith("208500")
    assert readable_substitution("12345.678 / 0.250000") == "12,345.68 / 0.25"


def test_diferencias_en_puntos_porcentuales():
    assert fmt_points(D("-0.02260713")) == "-2.26 pp"
    assert fmt_cell(D("-0.02260713"), "unit_points", "porcentaje") == "-2.26 pp"
    assert fmt_cell(D("5.0698"), "unit_points", "dias") == "5.07"


# ------------------------------------------------------------ exportaciones
def _report(dataset):
    result = compute_all(dataset, 2025, 2024)
    result["scenario"] = {"id": 1, "name": "Prueba"}
    return build_report(result, "razones")


def test_exportacion_incluye_semaforos_de_ambos_años_con_color():
    report = _report(build_dataset())
    table = report["blocks"][0]
    labels = [c["label"] for c in table["columns"]]
    assert "Semáforo 2024" in labels and "Semáforo 2025" in labels
    assert "Diferencia 2024" in labels and "Diferencia 2025" in labels
    margin = table["rows"][0]
    assert margin["_fills"] == {"status_base": "D1FAE5", "status": "FEE2E2"}
    assert margin["substitution"] == "208,500 / 9,311,000"
    assert any("criterio de evaluación" in note for note in table["notes"])

    workbook = load_workbook(io.BytesIO(xlsx_export.render(report)))
    sheet = workbook.worksheets[0]
    header = next(row for row in sheet.iter_rows() if row[0].value == "Categoría")
    columns = {cell.value: cell.column for cell in header}
    first = header[0].row + 1
    status_cell = sheet.cell(row=first, column=columns["Semáforo 2025"])
    assert status_cell.value.startswith("Desfavorable")
    assert status_cell.fill.fgColor.rgb.endswith("FEE2E2")
    difference = sheet.cell(row=first, column=columns["Diferencia 2025"])
    assert difference.number_format.startswith('#,##0.00" pp"')
    assert difference.value == -2.26

    comments = report["blocks"][2]
    assert comments["rows"][0]["text"].startswith("- ")
    assert pdf_export.render(report)[:5] == b"%PDF-"


def test_exportacion_de_escenario_descuadrado_y_patrimonio_negativo():
    report = _report(_dataset_with("6.3.01", "300000"))
    table, dupont = report["blocks"][0], report["blocks"][1]
    assert all(r["status"].endswith("(provisional)") for r in table["rows"])
    assert any("no cuadra" in note for note in table["notes"])
    assert dupont["rows"][1]["concilia"].startswith("No válida: Balance descuadrado")
    assert any(note.startswith("CONCILIACIÓN NO VÁLIDA") for note in dupont["notes"])

    # Intereses = 492,000: ambos ROE son 0% y aun asi la exportacion dice "No valida".
    report = _report(_dataset_with("6.3.01", "492000"))
    row = report["blocks"][1]["rows"][1]
    assert row["concilia"].startswith("No válida: Balance descuadrado (208,500.00)")
    assert row["_fills"]["concilia"] == "FEE2E2"

    report = _report(_dataset_with("5.4.01", "8910000"))
    roe_row = next(r for r in report["blocks"][0]["rows"] if r["label"].startswith("Rendimiento sobre patrimonio"))
    assert roe_row["target"] == NON_POSITIVE_EQUITY
    workbook = load_workbook(io.BytesIO(xlsx_export.render(report)))
    values = [cell.value for row in workbook.worksheets[0].iter_rows() for cell in row]
    assert NON_POSITIVE_EQUITY in values
    assert pdf_export.render(report)[:5] == b"%PDF-"

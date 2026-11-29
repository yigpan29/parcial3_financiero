"""Modulo 6 - analisis horizontal y vertical: emparejamiento de utilidades
retenidas, contracuentas, datos faltantes, filas duplicadas, UPA, colores,
orden del balance, grafico de variaciones y exportaciones.

Los valores esperados salen de las cifras del enunciado (PDF del profesor),
no de la salida del motor.
"""

from __future__ import annotations

import io
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from app.engine import compute_all
from app.engine.analysis import INSUFFICIENT, compute_analysis
from app.engine.dataset import Balance
from app.export import pdf as pdf_export
from app.export import xlsx as xlsx_export
from app.export.report import build_report
from app.seedload import build_dataset

D = Decimal
EXACT = Decimal("0.0000000001")


@pytest.fixture(scope="module")
def base():
    return compute_analysis(build_dataset(), 2025, 2024)


@pytest.fixture(scope="module")
def year_2024():
    return compute_analysis(build_dataset(), 2024, 2023)


def _row(rows, key):
    return next(r for r in rows if r["key"] == key)


def _rows(rows, label):
    return [r for r in rows if r["label"] == label or r.get("secondary_label") == label]


# ------------------------------------------------------------ cifras del PDF
@pytest.mark.parametrize("key,b,t", [
    ("ventas_netas", "8575000", "9311000"),
    ("costo_ventas", "5573000", "6271000"),
    ("utilidad_bruta", "3002000", "3040000"),
    ("gastos_operativos", "2219000", "2522000"),
    ("uaii", "783000", "518000"),
    ("uai", "611000", "278000"),
    ("utilidad_neta", "458250", "208500"),
])
def test_resultados_coinciden_con_el_pdf(base, key, b, t):
    row = _row(base["income_rows"], key)
    assert D(row["amount_base"]) == D(b) and D(row["amount_target"]) == D(t)
    assert row["variacion_absoluta"] == D(t) - D(b)
    assert abs(row["variacion_relativa"] - (D(t) - D(b)) / D(b)) < EXACT
    assert abs(row["vertical_base"] - D(b) / D("8575000")) < EXACT
    assert abs(row["vertical_target"] - D(t) / D("9311000")) < EXACT


@pytest.mark.parametrize("key,b,t", [
    ("activo_corriente", "2805250", "3204750"),
    ("activo_fijo", "3730000", "4123000"),
    ("otros_activos", "450000", "466000"),
    ("activos_totales", "6985250", "7793750"),
    ("pasivo_corriente", "1559000", "1892000"),
    ("pasivos_totales", "3609000", "4292000"),
    ("patrimonio", "3376250", "3501750"),
    ("pasivo_patrimonio", "6985250", "7793750"),
])
def test_balance_coincide_con_el_pdf(base, key, b, t):
    row = _row(base["balance_rows"], key)
    assert D(row["amount_base"]) == D(b) and D(row["amount_target"]) == D(t)
    assert abs(row["vertical_base"] - D(b) / D("6985250")) < EXACT
    assert abs(row["vertical_target"] - D(t) / D("7793750")) < EXACT


# ------------------------------------------------------------ 1. utilidades retenidas
def test_utilidades_retenidas_finales_se_emparejan(base):
    rows = base["balance_rows"]
    closing = [r for r in rows if r["key"] == "retenidas_cierre"]
    assert len(closing) == 1
    row = closing[0]
    assert D(row["amount_base"]) == D("1976250")
    assert D(row["amount_target"]) == D("2101750")
    assert row["variacion_absoluta"] == D("125500")
    assert round(row["variacion_relativa"] * 100, 2) == D("6.35")
    assert row["solo_en"] is None
    # Ninguna fila de utilidades retenidas queda "solo en" un año.
    assert not [r for r in rows if r.get("solo_en") and "etenidas" in r["label"]]
    assert not [r for r in rows if r["key"].startswith(("retenidas:", "retenidas_ini:"))]

    # Componentes informativos, comparables entre años.
    assert D(_row(rows, "ret_inicial")["amount_base"]) == D("1701000")
    assert D(_row(rows, "ret_inicial")["amount_target"]) == D("1976250")
    assert D(_row(rows, "ret_utilidad")["amount_base"]) == D("458250")
    assert D(_row(rows, "ret_utilidad")["amount_target"]) == D("208500")
    assert D(_row(rows, "ret_dividendos")["amount_base"]) == D("183000")
    assert D(_row(rows, "ret_dividendos")["amount_target"]) == D("83000")
    # El saldo inicial + utilidad - dividendos reproduce el saldo final.
    for side in ("amount_base", "amount_target"):
        rebuilt = (D(_row(rows, "ret_inicial")[side]) + D(_row(rows, "ret_utilidad")[side])
                   - D(_row(rows, "ret_dividendos")[side]))
        assert rebuilt == D(row[side])
    # El total del capital contable no cambia.
    assert D(_row(rows, "patrimonio")["amount_target"]) == D("3501750")


def test_retenidas_se_recalculan_al_cambiar_datos_en_vivo():
    dataset = build_dataset()
    dataset.periods[2025].balances["6.3.01"] = Balance("6.3.01", debit=D("300000"))
    rows = compute_analysis(dataset, 2025, 2024)["balance_rows"]
    # UAI 192,000 -> utilidad neta 144,000 -> retenidas 1,976,250 + 144,000 - 83,000.
    row = _row(rows, "retenidas_cierre")
    assert D(row["amount_target"]) == D("2037250")
    assert row["variacion_absoluta"] == D("61000")


# ------------------------------------------------------------ 2. grafico de variaciones
def test_grafico_de_variaciones_solo_con_cambios_reales(base):
    chart = base["charts"]["variaciones_relevantes"]
    labels = [c["label"] for c in chart]
    assert len(labels) == len(set(labels))                     # sin barras repetidas
    assert "Utilidades acumuladas" not in labels
    values = [abs(D(c["value"])) for c in chart]
    assert max(values) == D("790000")                          # ventas brutas
    assert values == sorted(values, reverse=True)
    assert chart[0]["label"] == "Ventas brutas" and chart[0]["tono"] == "favorable"
    costo = next(c for c in chart if c["label"] == "Costo de materiales")
    assert costo["tono"] == "desfavorable"
    maquinaria = next(c for c in chart if c["label"] == "Maquinaria y equipo")
    assert maquinaria["tono"] == "neutral"
    # Nombre del PDF en la barra y nombre del catalogo como dato adicional.
    cxc = next(c for c in chart if c["label"] == "Cuentas por cobrar comerciales")
    assert cxc["catalog_label"] == "Cuentas por cobrar a clientes"


# ------------------------------------------------------------ 3. datos faltantes 2023
def test_2023_sin_resultados_muestra_nd_y_no_cero(year_2024):
    for row in year_2024["income_rows"]:
        if row["kind"] == "grupo":
            continue
        assert row["amount_base"] is None, row["label"]
        assert row["variacion_absoluta"] is None, row["label"]
        assert row["variacion_relativa"] is None, row["label"]
        assert row["vertical_base"] is None, row["label"]
        assert row["variacion_reason"].startswith(INSUFFICIENT), row["label"]
        assert row["solo_en"] is None
    ventas = _row(year_2024["income_rows"], "ventas_netas")
    assert D(ventas["amount_target"]) == D("8575000")

    chart = year_2024["charts"]["ventas_utilidad"][0]
    assert chart["year"] == 2023 and chart["disponible"] is False
    assert chart["ventas_netas"] is None and chart["utilidad_neta"] is None
    # El grafico de variaciones no se llena de partidas de resultados de 2024.
    assert not [c for c in year_2024["charts"]["variaciones_relevantes"]
                if c["estado"] == "Resultados"]
    assert year_2024["datos_disponibles"]["resultados_base"] is False

    # El balance de 2023 si existe y se compara.
    retained = _row(year_2024["balance_rows"], "retenidas_cierre")
    assert D(retained["amount_base"]) == D("1701000")
    assert D(retained["amount_target"]) == D("1976250")
    assert _row(year_2024["balance_rows"], "ret_utilidad")["amount_base"] is None


# ------------------------------------------------------------ 4. contracuentas
@pytest.mark.parametrize("secondary,b,t,pct", [
    ("Estimación para cuentas incobrables", "-32000", "-40000", "25.00"),
    ("Depreciación acumulada", "-2280000", "-2662000", "16.75"),
    ("Amortización acumulada de intangibles", "-150000", "-194000", "29.33"),
])
def test_contracuentas_tienen_variacion_porcentual(base, secondary, b, t, pct):
    row = _rows(base["balance_rows"], secondary)[0]
    assert D(row["amount_base"]) == D(b) and D(row["amount_target"]) == D(t)
    absolute = D(t) - D(b)
    assert row["variacion_absoluta"] == absolute
    # Politica: variacion absoluta / |base|; el signo coincide con la absoluta.
    assert row["variacion_relativa"] == absolute / abs(D(b))
    assert row["variacion_relativa"] < 0
    assert row["variacion_reason"] is None
    assert f"aumentó" in row["variacion_nota"] and f"+{pct}%" in row["variacion_nota"]
    assert row["tono"] == "neutral"                      # no se asume que negativo es malo


# ------------------------------------------------------------ 5. duplicados
def test_sin_filas_duplicadas_en_resultados(base):
    rows = [r for r in base["income_rows"] if r["kind"] != "grupo"]
    labels = [r["label"] for r in rows]
    assert labels.count("Ventas brutas") == 1
    assert labels.count("Devoluciones y descuentos sobre ventas") == 1
    assert len([r for r in rows if "intereses" in (r.get("secondary_label") or r["label"]).lower()
                and r["kind"] != "total"]) == 1
    # Las cuentas se conservan.
    for code in ("4.4.01", "4.4.02", "6.3.01", "4.3.04", "6.7.01"):
        assert [r for r in rows if r["account_code"] == code], code
    # Los subtotales con varias cuentas se conservan.
    assert _row(base["income_rows"], "costo_ventas")["kind"] == "subtotal"
    assert _row(base["income_rows"], "gastos_operativos")["kind"] == "subtotal"


def test_subtotal_reaparece_si_el_grupo_tiene_dos_cuentas():
    from app.engine.dataset import Account

    dataset = build_dataset()
    # Segunda cuenta de gastos por intereses, como la crearia el profesor en vivo.
    dataset.accounts["6.3.99"] = Account(
        code="6.3.99", name="Intereses de prueba", is_group=False, nature="deudora",
        report_bucket="gasto_no_operativo", tags=("intereses",))
    for year in (2024, 2025):
        dataset.periods[year].balances["6.3.99"] = Balance("6.3.99", debit=D("10000"))
    rows = compute_analysis(dataset, 2025, 2024)["income_rows"]
    subtotal = _row(rows, "intereses")                 # el subtotal vuelve a mostrarse
    assert subtotal["kind"] == "subtotal"
    assert D(subtotal["amount_base"]) == D("175000")
    assert D(subtotal["amount_target"]) == D("224000")


# ------------------------------------------------------------ 6. UPA
def test_upa_no_aplica_en_vertical(base):
    upa = _row(base["income_rows"], "upa")
    assert upa["vertical_aplica"] is False
    assert upa["vertical_base"] is None and upa["vertical_target"] is None
    assert upa["vertical_reason"].startswith("N/A")
    assert round(upa["variacion_relativa"] * 100, 2) == D("-54.50")


# ------------------------------------------------------------ 7. colores y tildes
def test_colores_segun_la_naturaleza_de_la_partida(base):
    income = {r["key"]: r for r in base["income_rows"]}
    assert income["ventas_netas"]["tono"] == "favorable"           # sube un ingreso
    assert income["utilidad_neta"]["tono"] == "desfavorable"       # baja la utilidad
    assert income["isr"]["tono"] == "favorable"                    # baja un gasto
    assert income["costo_ventas"]["tono"] == "desfavorable"        # sube un costo
    devoluciones = _rows(base["income_rows"], "Devoluciones y descuentos sobre ventas")[0]
    assert devoluciones["tono"] == "desfavorable"
    ingresos = _rows(base["income_rows"], "Ingresos financieros")[0]
    assert ingresos["tono"] == "desfavorable"                      # baja un ingreso
    assert all(r.get("tono") in (None, "neutral") for r in base["balance_rows"])


def test_etiquetas_con_tildes(base):
    labels = [r["label"] for r in base["income_rows"]]
    assert "Total gastos de operación" in labels
    assert "Utilidad por acción (UPA)" in labels
    text = " ".join(base["legend"].values())
    for wrong in ("Variacion", "division", "confirmacion", "politica", "pendiente"):
        assert wrong not in text


# ------------------------------------------------------------ 8. nombres
def test_nombres_del_catalogo_y_del_pdf(base):
    cxc = _rows(base["balance_rows"], "Cuentas por cobrar comerciales")[0]
    assert cxc["label"] == "Cuentas por cobrar a clientes"          # catalogo Yipan29
    assert cxc["secondary_label"] == "Cuentas por cobrar comerciales"  # PDF Altamira
    retained = _row(base["balance_rows"], "retenidas_cierre")
    assert "Utilidades acumuladas" in retained["catalog_label"]


# ------------------------------------------------------------ 9. orden del balance
def test_orden_contable_del_balance(base):
    rows = base["balance_rows"]

    def position(name):
        return next(i for i, r in enumerate(rows)
                    if name in (r["label"], r.get("secondary_label")))

    current = ["Caja y bancos", "Valores negociables", "Cuentas por cobrar comerciales",
               "Estimación para cuentas incobrables", "Inventario de materia prima",
               "Inventario de productos terminados", "Gastos pagados por anticipado"]
    assert [position(n) for n in current] == sorted(position(n) for n in current)
    # La contracuenta va despues de los activos que corrige.
    assert position("Depreciación acumulada") > position("Maquinaria y equipo")
    assert position("Amortización acumulada de intangibles") > position(
        "Activos intangibles (software y licencias)")
    assert position("Cuentas por pagar a proveedores") < position("Dividendos por pagar")
    assert position("Capital común") < position("Utilidades retenidas al cierre")


# ------------------------------------------------------------ 10. exportaciones
def _report(target=2025, base_year=2024):
    result = compute_all(build_dataset(), target, base_year)
    result["scenario"] = {"id": 1, "name": "Prueba"}
    return build_report(result, "analisis")


def test_exportacion_del_analisis():
    report = _report()
    assert [b["title"].split(" - ")[0] for b in report["blocks"]] == [
        "Análisis horizontal y vertical", "Análisis horizontal y vertical",
        "Variaciones absolutas más relevantes 2024"]
    balance = report["blocks"][1]["rows"]
    retained = next(r for r in balance if "Utilidades retenidas al cierre" in r["label"])
    assert retained["variacion_absoluta"] == D("125500")
    income = report["blocks"][0]["rows"]
    upa = next(r for r in income if "UPA" in r["label"])
    assert upa["vertical_base"] == "N/A" and upa["vertical_target"] == "N/A"
    costo = next(r for r in income if r["label"].strip() == "Costo de materiales")
    assert costo["_fills"]["variacion_absoluta"] == "FEE2E2"

    workbook = load_workbook(io.BytesIO(xlsx_export.render(report)))
    assert len(workbook.sheetnames) == 3
    values = [c.value for row in workbook.worksheets[1].iter_rows() for c in row]
    assert 125500 in values
    assert pdf_export.render(report)[:5] == b"%PDF-"


def test_exportacion_2024_vs_2023_muestra_nd():
    report = _report(2024, 2023)
    ventas = next(r for r in report["blocks"][0]["rows"] if r["label"] == "Ventas netas")
    assert ventas["base"] == "N/D" and ventas["variacion_absoluta"] == "N/D"
    assert any("no tiene estado de resultados" in note for note in report["blocks"][0]["notes"])
    workbook = load_workbook(io.BytesIO(xlsx_export.render(report)))
    values = [c.value for row in workbook.worksheets[0].iter_rows() for c in row]
    assert "N/D" in values
    assert pdf_export.render(report)[:5] == b"%PDF-"

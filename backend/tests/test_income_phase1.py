"""Referencia independiente del parcial v3.1 y del capítulo 2 de Block et al."""
from decimal import Decimal
from dataclasses import replace
from io import BytesIO

import pytest
from openpyxl import load_workbook

from app.engine import Balance, Dataset, Period, compute_all
from app.engine.income import compute_income
from app.engine.validation import trial_balance_check
from app.export import xlsx
from app.export.report import build_report
from app.seedload import build_dataset, seed_accounts


D = Decimal
# Fuente: 2024, pp. 2–3 del parcial v3.1. 2025, balanza de pp. 5–7.
# Se transcriben las partidas del documento, sin usar totales ni el catálogo del motor.
INPUTS = {
    2024: (8750000, 175000, (3430000, 1286000, 857000),
           (520000, 430000, 86000, 64000, 118000, 52000,
            144000, 215000, 172000, 48000, 330000, 40000), 18000, 165000, 25000),
    2025: (9540000, 229000, (3910000, 1415000, 946000),
           (566000, 488000, 104000, 70000, 131000, 61000,
            156000, 248000, 215000, 57000, 382000, 44000), 12000, 214000, 38000),
}


@pytest.mark.parametrize("year", (2024, 2025))
def test_parcial_v31_desde_partidas_del_documento(year):
    gross, returns, costs, expenses, other_income, interest, other_expense = INPUTS[year]
    net_sales = gross - returns
    gross_profit = net_sales - sum(costs)
    operating = gross_profit - sum(expenses)
    taxable = operating + other_income - interest - other_expense
    tax = D(taxable) / 4  # El enunciado establece el 25%.
    profit = taxable - tax
    expected = dict(ventas_netas=net_sales, costo_ventas=sum(costs), utilidad_bruta=gross_profit,
                    gastos_operativos=sum(expenses), uaii=operating, uai=taxable,
                    isr=tax, utilidad_neta=profit, upa=profit / 200000)
    actual = compute_income(build_dataset(), year)["totals"]
    assert {key: actual[key] for key in expected} == expected


def statement(rows, *, rate="0.25", shares=100, input_type="balanza_precierre"):
    balances = {code: Balance(code, D(debit), D(credit)) for code, debit, credit in rows}
    return Dataset(seed_accounts(), [Period(2032, input_type, tax_rate=D(rate),
                                            shares=shares, balances=balances)])


BASE = [
    ("4.4.01", "0", "200"), ("4.4.02", "20", "0"), ("5.4.01", "70", "0"),
    ("6.1.01", "25", "0"), ("6.3.01", "5", "0"), ("4.3.04", "0", "3"),
]


@pytest.mark.parametrize(("rows", "rate", "shares", "ebit", "ebt", "tax", "net", "eps"), [
    (BASE, ".25", 100, "85", "83", "20.75", "62.25", ".6225"),
    ([], ".25", 100, "0", "0", "0", "0", "0"),
    ([("6.1.01", "12.34", "0")], ".25", 100, "-12.34", "-12.34", "0", "-12.34", "-.1234"),
    ([("4.4.01", "0", "3"), ("5.4.01", "9", "0")], ".25", 100,
     "-6", "-6", "0", "-6", "-.06"),
    (BASE + [("4.1.01", "0", "10.20"), ("6.1.02", "1.10", "0")],
     ".25", 100, "94.10", "92.10", "23.025", "69.075", ".69075"),
    (BASE, "0", 0, "85", "83", "0", "83", None),
])
def test_casos_independientes(rows, rate, shares, ebit, ebt, tax, net, eps):
    result = compute_income(statement(rows, rate=rate, shares=shares), 2032)
    expected = [D(v) if v is not None else None for v in (ebit, ebt, tax, net, eps)]
    assert [result["totals"][key] for key in ("uaii", "uai", "isr", "utilidad_neta", "upa")] == expected


@pytest.mark.parametrize(("replacement", "rate", "expected"), [
    (("4.4.01", "0", "210"), ".25", ("95", "93", "23.25", "69.75")),
    (("4.4.02", "24", "0"), ".25", ("81", "79", "19.75", "59.25")),
    (("4.4.02", "0", "1.00"), ".25", ("106", "104", "26", "78")),
    (("5.4.01", "76", "0"), ".25", ("79", "77", "19.25", "57.75")),
    (("6.1.01", "28", "0"), ".25", ("82", "80", "20", "60")),
    (("6.3.01", "9", "0"), ".25", ("85", "79", "19.75", "59.25")),
    (None, ".30", ("85", "83", "24.9", "58.1")),
])
def test_variaciones_independientes(replacement, rate, expected):
    rows = BASE if replacement is None else [row for row in BASE if row[0] != replacement[0]] + [replacement]
    result = compute_income(statement(rows, rate=rate), 2032)["totals"]
    assert [result[key] for key in ("uaii", "uai", "isr", "utilidad_neta")] == list(map(D, expected))


def test_kramer_tabla_2_1_con_cuentas_y_parametros_compatibles():
    rows = [
        ("4.4.01", "0", "2000000"), ("5.4.01", "1500000", "0"),
        ("6.1.01", "270000", "0"), ("6.1.10", "50000", "0"),
        ("6.3.01", "20000", "0"),
    ]
    # El cuadro informa un impuesto de 49,500 y una UAI de 160,000.
    rate = str(D(49500) / D(160000))
    result = compute_income(statement(rows, rate=rate, shares=100000), 2032)["totals"]
    assert [result[key] for key in ("utilidad_bruta", "uaii", "uai", "isr", "utilidad_neta")] == [
        500000, 180000, 160000, 49500, 110500,
    ]
    # El modelo académico usa neto / acciones. El libro deduce dividendos
    # preferentes del numerador, concepto que el contrato actual no distingue.
    assert result["upa"] == D("1.105")
    assert (D(110500) - D(10500)) / 100000 == D("1.00")


@pytest.mark.parametrize(("scope", "expected"), [("propio", 140), ("incluye_subcuentas", 100)])
def test_el_ingreso_general_computa_el_alcance_configurado(scope, expected):
    year = 2032
    source = statement([("4.4.01", "0", "100")], rate="0")
    sales = source.accounts["4.4.01"]
    general = replace(sales, allows_children=True, balance_scope=scope)
    auxiliary = replace(sales, code="4.4.01.01", parent_code=general.code)
    period = source.periods[year]
    period.balances[auxiliary.code] = Balance(auxiliary.code, credit=D(40))
    result = compute_income(Dataset([general, auxiliary], [period]), year)
    assert result["totals"]["ventas_netas"] == expected
    assert result["totals"]["utilidad_neta"] == expected


def test_isr_de_trabajo_reemplaza_la_referencia_y_detecta_contrapartida_faltante():
    rows = [("1.1.01.03", "100", "0"), ("4.4.01", "0", "100")]
    missing = statement(rows)
    assert trial_balance_check(missing, 2032)["detail"]["diferencia"] == 25
    captured = statement(rows + [("2.1.03.01", "0", "25"), ("6.4.04", "10", "0")])
    check = trial_balance_check(captured, 2032)
    assert check["status"] == "ok"
    assert check["detail"]["debe"] == check["detail"]["haber"] == 125
    assert check["detail"]["debe_capturado"] == 110
    assert compute_income(captured, 2032)["isr_detail"]["referencia"] == 10
    assert captured.periods[2032].balances["6.4.04"].debit == 10


def test_balance_cerrado_publica_resultados_no_disponibles():
    data = statement([("1.1.01.03", "100", "0")], input_type="balance_cerrado")
    result = compute_all(data, 2032)
    assert result["income"]["available"] is False
    assert set(result["income"]["totals"].values()) == {None}
    report = build_report(result, "resultados")
    assert not report["blocks"][0]["rows"]
    assert "No hay datos de resultados" in report["blocks"][0]["notes"][0]


def test_xlsx_resultados_preserva_upa_y_montos_que_superan_precision_excel():
    report = build_report(compute_all(build_dataset(), 2025, 2024), "resultados")
    wb = load_workbook(BytesIO(xlsx.render(report)), data_only=True)
    upa = next(row for row in wb.worksheets[-1].values if row[0] and "(UPA)" in row[0])
    assert D(str(upa[1])) == D("1.0425")
    data = statement([("4.4.01", "0", "9007199254740992.01")], rate="0", shares=1)
    report = build_report(compute_all(data, 2032), "resultados")
    wb = load_workbook(BytesIO(xlsx.render(report)), data_only=True)
    net = next(row for row in wb.worksheets[0].values if row[0] == "Utilidad neta")
    assert net[1] == "9,007,199,254,740,992.01"


def test_resultados_sin_comparativo_exporta_solo_el_ejercicio():
    report = build_report(compute_all(build_dataset(), 2025, 2024), "resultados", income_comparative=False)
    assert len(report["blocks"]) == 1
    assert "comparado con" not in report["subtitle"]

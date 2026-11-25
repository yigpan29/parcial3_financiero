"""T31 - cada modulo exporta a XLSX y PDF con alertas y dos decimales."""

from __future__ import annotations

import io
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from app.engine import compute_all
from app.export import pdf as pdf_export
from app.export import xlsx as xlsx_export
from app.export.fmt import fmt_money, fmt_percent, fmt_ratio
from app.export.report import MODULES, build_report
from app.seedload import build_dataset


@pytest.fixture(scope="module")
def result():
    dataset = build_dataset()
    payload = compute_all(dataset, 2025, 2024)
    payload["scenario"] = {"id": 1, "name": "Caso base Altamira"}
    return payload


def _balances_stub(dataset_result):
    return {
        "period": {"year": 2025, "input_type": "balanza_precierre",
                   "input_type_label": "Balanza antes del cierre"},
        "rows": [{
            "code": "1.1.01.03", "display_name": "Caja y bancos",
            "secondary_name": None,
            "report_bucket": "activo_corriente", "report_bucket_label": "Activos circulantes",
            "debit": Decimal("337750.00"), "credit": Decimal("0.00"), "readonly": False,
        }],
        "totals": {"debe": Decimal("20116250.00"), "haber": Decimal("20116250.00"),
                   "diferencia": Decimal("0.00"), "cuentas": 50},
    }


@pytest.mark.parametrize("module", sorted(MODULES))
def test_cada_modulo_exporta_en_ambos_formatos(result, module):
    balances = _balances_stub(result) if module in ("captura", "completo") else None
    report = build_report(result, module, balances)
    assert report["blocks"], module

    workbook_bytes = xlsx_export.render(report)
    assert workbook_bytes[:2] == b"PK"
    workbook = load_workbook(io.BytesIO(workbook_bytes))
    assert len(workbook.sheetnames) == len(report["blocks"])

    pdf_bytes = pdf_export.render(report)
    assert pdf_bytes[:5] == b"%PDF-"
    assert len(pdf_bytes) > 1500


def test_formato_de_dos_decimales_y_negativos():
    assert fmt_money(Decimal("20116250")) == "20,116,250.00"
    assert fmt_money(Decimal("-99500")) == "(99,500.00)"
    assert fmt_money(None) == "N/D"
    assert fmt_percent(Decimal("0.0223929")) == "2.24%"
    assert fmt_ratio(Decimal("6.46597")) == "6.47"
    assert fmt_ratio(None) == "N/D"


def test_reporte_marca_provisionalidad(result):
    report = build_report(result, "validacion")
    assert report["provisional"] is False
    assert "correctas" in report["provisional_message"]

    dataset = build_dataset()
    # 1.1.01.03 es la cuenta de caja y bancos tras la recodificacion v3.
    dataset.periods[2025].balances.pop("1.1.01.03")  # descuadra la balanza y la caja
    broken = compute_all(dataset, 2025, 2024)
    broken_report = build_report(broken, "validacion")
    assert broken_report["provisional"] is True
    assert broken_report["warnings"]
    pdf_bytes = pdf_export.render(broken_report)
    assert pdf_bytes[:5] == b"%PDF-"

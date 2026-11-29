"""Presentacion del estado de resultados exportado: sin subtotales que repiten una
sola cuenta, sustituciones con separador de miles y totales intactos."""

from __future__ import annotations

from decimal import Decimal

from app.engine import compute_all
from app.export.report import _without_redundant_subtotals, build_report
from app.seedload import build_dataset


def _income_block():
    result = compute_all(build_dataset(), 2025, 2024)
    result["scenario"] = {"id": 1, "name": "Prueba"}
    report = build_report(result, "resultados")
    return result, next(b for b in report["blocks"] if "con fórmulas" in b["title"])


def test_exportacion_sin_subtotales_redundantes():
    result, block = _income_block()
    shown = _without_redundant_subtotals(result["income"]["lines"],
                                         result["income_base"]["lines"])
    keys = {line["key"] for line in shown}
    # Subtotales que solo repetían una cuenta.
    assert not keys & {"ventas_brutas", "devoluciones", "ingresos_no_operativos", "intereses",
                       "otros_no_operativos"}
    # Ninguna cuenta real desaparece y los subtotales de varias cuentas se conservan.
    detail = {l["key"] for l in result["income"]["lines"] if l["kind"] == "detalle"}
    assert detail <= keys
    assert {"costo_ventas", "gastos_operativos", "isr"} <= keys
    assert {"ventas_netas", "utilidad_bruta", "uaii", "uai", "utilidad_neta", "upa"} <= keys
    assert len(block["rows"]) == len(shown)


def test_totales_y_sustituciones_del_estado_exportado():
    result, block = _income_block()
    totals = result["income"]["totals"]
    rows = {row["label"].strip(): row for row in block["rows"]}
    assert rows["Ventas netas"]["amount"] == totals["ventas_netas"] == Decimal("9311000")
    assert rows["Utilidad neta"]["amount"] == totals["utilidad_neta"]
    assert rows["Utilidad bruta"]["substitution"] == "9,311,000 - 6,271,000"
    assert rows["UAI (utilidad antes de impuestos)"]["substitution"] == (
        "518,000 + 12,000 - 214,000 - 38,000")


def test_el_motor_conserva_todas_las_lineas():
    """El ocultamiento es solo de presentacion: el motor sigue entregando los subtotales."""
    lines = compute_all(build_dataset(), 2025, 2024)["income"]["lines"]
    keys = {line["key"] for line in lines}
    assert {"ventas_brutas", "devoluciones", "intereses"} <= keys
    intereses = next(l for l in lines if l["key"] == "intereses")
    assert intereses["amount"] == Decimal("214000")

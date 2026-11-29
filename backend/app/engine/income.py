"""RF-04 - Modulo 2: estado de resultados.

ventas netas = ventas brutas - devoluciones
costo de ventas = suma de costos
utilidad bruta = ventas netas - costo de ventas
gastos de operacion = suma de gastos operativos
UAII = utilidad bruta - gastos de operacion
UAI = UAII + ingresos no operativos - intereses - otras perdidas no operativas
ISR = UAI x tasa (cero si la utilidad es negativa, sin credito fiscal)
utilidad neta = UAI - ISR
UPA = utilidad neta / acciones comunes
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from .common import detail_lines, line
from .dataset import BUCKET_LABELS, Dataset
from .money import D, ZERO, safe_div

NO_INCOME_DATA = "El período solo contiene un balance cerrado. No hay datos de resultados."


def compute_income(data: Dataset, year: int) -> dict:
    period = data.periods[year]
    warnings: list[dict] = []
    lines: list[dict] = []

    gross_rows = data.by_bucket(year, "ingreso_operativo")
    returns_rows = data.by_bucket(year, "contra_ingreso")
    cost_rows = data.by_bucket(year, "costo_ventas")
    opex_rows = data.by_bucket(year, "gasto_operativo")
    other_income_rows = data.by_bucket(year, "ingreso_no_operativo")
    non_op_rows = data.by_bucket(year, "gasto_no_operativo")
    isr_rows = data.by_bucket(year, "isr")

    gross_sales = sum((a for _c, a in gross_rows), ZERO)
    returns = sum((a for _c, a in returns_rows), ZERO)
    net_sales = gross_sales - returns
    cost_of_sales = sum((a for _c, a in cost_rows), ZERO)
    gross_profit = net_sales - cost_of_sales
    opex = sum((a for _c, a in opex_rows), ZERO)
    ebit = gross_profit - opex

    interest_rows = [(c, a) for c, a in non_op_rows if c.has_tag("intereses")]
    other_non_op_rows = [(c, a) for c, a in non_op_rows if not c.has_tag("intereses")]
    interest = sum((a for _c, a in interest_rows), ZERO)
    other_non_op = sum((a for _c, a in other_non_op_rows), ZERO)
    other_income = sum((a for _c, a in other_income_rows), ZERO)

    ebt = ebit + other_income - interest - other_non_op

    tax_rate = D(period.tax_rate)
    # Pendiente 17 del PRD (propuesta aplicada): ISR cero si hay perdida, sin
    # credito fiscal. La politica queda registrada y es visible en la UI.
    taxable = ebt if ebt > 0 else ZERO
    isr = taxable * tax_rate
    net_income = ebt - isr

    isr_reference = sum((a for _c, a in isr_rows), ZERO) if isr_rows else None
    if isr_reference is not None and abs(isr_reference - isr) > Decimal("0.01"):
        warnings.append({
            "code": "isr_difiere_referencia",
            "level": "aviso",
            "message": (
                "El ISR calculado difiere del ISR de referencia de los datos "
                "originales. Se usa el calculado en todos los modulos."
            ),
            "detail": {
                "isr_referencia": isr_reference,
                "isr_calculado": isr,
                "diferencia": isr - isr_reference,
            },
        })
    if ebt <= 0:
        warnings.append({
            "code": "isr_sin_base",
            "level": "aviso",
            "message": "UAI no positiva: ISR calculado en cero, sin credito fiscal (politica provisional).",
            "detail": {},
        })

    eps, eps_reason = safe_div(net_income, D(period.shares), denominator_name="número de acciones")

    # ---------------- armado del reporte ----------------
    lines.append(line("h_ingresos", BUCKET_LABELS["ingreso_operativo"], None, kind="grupo"))
    lines += detail_lines(gross_rows, prefix="ing")
    lines.append(line(
        "ventas_brutas", "Ventas brutas", gross_sales, kind="subtotal",
        formula="suma de cuentas de ingreso operativo",
        sources=[c.code for c, _a in gross_rows],
    ))
    lines += detail_lines(returns_rows, prefix="dev")
    lines.append(line(
        "devoluciones", "Devoluciones y descuentos sobre ventas", returns, kind="subtotal",
        formula="suma de contracuentas de ingreso",
        sources=[c.code for c, _a in returns_rows],
    ))
    lines.append(line(
        "ventas_netas", "Ventas netas", net_sales, kind="total",
        formula="ventas brutas - devoluciones",
        substitution=f"{gross_sales} - {returns}",
        sources=[c.code for c, _a in gross_rows + returns_rows],
    ))

    lines.append(line("h_costos", BUCKET_LABELS["costo_ventas"], None, kind="grupo"))
    lines += detail_lines(cost_rows, prefix="cos")
    lines.append(line(
        "costo_ventas", "Costo de ventas", cost_of_sales, kind="subtotal",
        formula="suma de cuentas de costo",
        sources=[c.code for c, _a in cost_rows],
    ))
    lines.append(line(
        "utilidad_bruta", "Utilidad bruta", gross_profit, kind="total",
        formula="ventas netas - costo de ventas",
        substitution=f"{net_sales} - {cost_of_sales}",
    ))

    lines.append(line("h_opex", BUCKET_LABELS["gasto_operativo"], None, kind="grupo"))
    lines += detail_lines(opex_rows, prefix="gop")
    lines.append(line(
        "gastos_operativos", "Total gastos de operación", opex, kind="subtotal",
        formula="suma de gastos operativos",
        sources=[c.code for c, _a in opex_rows],
    ))
    lines.append(line(
        "uaii", "UAII (utilidad antes de intereses e impuestos)", ebit, kind="total",
        formula="utilidad bruta - gastos de operación",
        substitution=f"{gross_profit} - {opex}",
        note="Los intereses no afectan la UAII.",
    ))

    lines.append(line("h_nooper", "Partidas no operativas", None, kind="grupo"))
    lines += detail_lines(other_income_rows, prefix="ino")
    lines += detail_lines(interest_rows, prefix="int")
    lines += detail_lines(other_non_op_rows, prefix="ono")
    lines.append(line(
        "ingresos_no_operativos", "Ingresos no operativos", other_income, kind="subtotal",
        sources=[c.code for c, _a in other_income_rows],
    ))
    lines.append(line(
        "intereses", "Gastos por intereses", interest, kind="subtotal",
        formula="suma de gastos no operativos etiquetados como intereses",
        sources=[c.code for c, _a in interest_rows],
    ))
    lines.append(line(
        "otros_no_operativos", "Otras pérdidas y gastos no operativos", other_non_op,
        kind="subtotal", sources=[c.code for c, _a in other_non_op_rows],
    ))
    lines.append(line(
        "uai", "UAI (utilidad antes de impuestos)", ebt, kind="total",
        formula="UAII + ingresos no operativos - intereses - otras pérdidas no operativas",
        substitution=f"{ebit} + {other_income} - {interest} - {other_non_op}",
    ))
    lines.append(line(
        "isr", f"Impuesto sobre la renta ({(tax_rate * 100).normalize()}%)", isr, kind="subtotal",
        formula="UAI x tasa (cero si la UAI no es positiva)",
        substitution=f"{taxable} x {tax_rate}",
        note=("Calculado automáticamente; no editable. Si se devengó o pagó el ISR, registre "
              "la contrapartida que corresponda en Captura."),
    ))
    lines.append(line(
        "utilidad_neta", "Utilidad neta", net_income, kind="total",
        formula="UAI - ISR", substitution=f"{ebt} - {isr}",
    ))
    lines.append(line(
        "upa", "Utilidad por acción (UPA)", eps, kind="total",
        formula="utilidad neta / acciones comunes",
        substitution=f"{net_income} / {period.shares}",
        note=eps_reason,
    ))

    leases = data.sum_tag(year, "arrendamientos")
    depreciation = data.sum_tag(year, "depreciacion")
    amortization = data.sum_tag(year, "amortizacion")

    return {
        "year": year,
        "input_type": period.input_type,
        "available": period.input_type != "balance_cerrado",
        "lines": lines,
        "totals": {
            "ventas_brutas": gross_sales,
            "devoluciones": returns,
            "ventas_netas": net_sales,
            "costo_ventas": cost_of_sales,
            "utilidad_bruta": gross_profit,
            "gastos_operativos": opex,
            "uaii": ebit,
            "ingresos_no_operativos": other_income,
            "intereses": interest,
            "otros_no_operativos": other_non_op,
            "uai": ebt,
            "isr": isr,
            "utilidad_neta": net_income,
            "upa": eps,
            "arrendamientos": leases,
            "depreciacion": depreciation,
            "amortizacion": amortization,
        },
        "isr_detail": {
            "tasa": tax_rate,
            "base": taxable,
            "calculado": isr,
            "referencia": isr_reference,
            "diferencia": None if isr_reference is None else isr - isr_reference,
            "editable": False,
        },
        "warnings": warnings,
    }


def income_statement(data: Dataset, year: int) -> dict:
    """Contrato del estado publicado; el cálculo interno mantiene sus entradas."""
    report = compute_income(data, year)
    if report["available"]:
        return report
    return {
        **report,
        "lines": [],
        "totals": dict.fromkeys(report["totals"]),
        "isr_detail": {**dict.fromkeys(report["isr_detail"]), "editable": False},
        "warnings": [{
            "code": "resultados_no_disponibles", "level": "aviso",
            "message": NO_INCOME_DATA, "detail": {"year": year},
        }],
    }


def net_income_of(data: Dataset, year: int) -> Optional[Decimal]:
    if year not in data.periods:
        return None
    period = data.periods[year]
    if period.input_type == "balance_cerrado":
        return None
    return compute_income(data, year)["totals"]["utilidad_neta"]

"""RF-09 - Modulo 7: siete indicadores complementarios."""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from .cashflow import compute_cashflow
from .dataset import Dataset
from .money import D, ZERO, safe_div
from .ratios import _value, metrics


def compute_extras(data: Dataset, year: int, base_year: int) -> dict:
    period = data.periods[year]
    m = metrics(data, year, base_year)
    m_base = metrics(data, base_year)
    flow = compute_cashflow(data, year, base_year)
    flow_base = None
    previous = _previous_year(data, base_year)
    if previous is not None:
        flow_base = compute_cashflow(data, base_year, previous)

    tax_rate = D(m["tasa_isr"])
    shares = D(m["acciones"])

    return {
        "year": year,
        "base_year": base_year,
        "escudo_fiscal": _tax_shield(m, tax_rate, flow),
        "costo_despues_impuestos": _after_tax_cost(m, tax_rate),
        "valor_libros_pu": _book_value(m, shares, period),
        "ventas_por_producto": _product_sales(data, year, m),
        "utilidad_vs_flujo": _income_vs_flow(m, m_base, flow, flow_base, year, base_year),
        "dupont_descompuesto": _dupont_sequence(m_base, m, base_year, year),
        "costo_politica_credito": _credit_policy_cost(data, year, m),
        "warnings": [],
    }


def _previous_year(data: Dataset, year: int) -> Optional[int]:
    years = sorted(y for y in data.periods if y < year)
    return years[-1] if years else None


def _tax_shield(m, tax_rate: Decimal, flow) -> dict:
    depreciation = D(m["depreciacion"])
    amortization = D(m["amortizacion"])
    non_cash = depreciation + amortization
    shield = non_cash * tax_rate

    ebt_without = D(m["uai"]) + non_cash
    taxable_without = ebt_without if ebt_without > 0 else ZERO
    isr_without = taxable_without * tax_rate
    net_without = ebt_without - isr_without
    flow_with = D(flow["totals"]["flujo_operacion"])
    # Sin depreciacion ni amortizacion: sube la utilidad gravable, sube el ISR y
    # se retiran los ajustes no monetarios del flujo. El resto se mantiene igual.
    flow_without = flow_with - shield

    return {
        "formula": "(depreciacion + amortizacion) x tasa de ISR",
        "substitution": f"({depreciation} + {amortization}) x {tax_rate}",
        "depreciacion": depreciation,
        "amortizacion": amortization,
        "base": non_cash,
        "tasa": tax_rate,
        "valor": shield,
        "escenario_sin_gastos": {
            "uai": ebt_without,
            "isr": isr_without,
            "utilidad_neta": net_without,
            "flujo_operacion": flow_without,
            "nota": (
                "Escenario comparativo: se retiran depreciacion y amortizacion del "
                "estado de resultados y sus ajustes no monetarios del flujo; las demas "
                "variables se mantienen constantes."
            ),
        },
        "escenario_actual": {
            "uai": D(m["uai"]),
            "isr": D(m["isr"]),
            "utilidad_neta": D(m["utilidad_neta"]),
            "flujo_operacion": flow_with,
        },
        "ahorro_efectivo": shield,
    }


def _after_tax_cost(m, tax_rate: Decimal) -> dict:
    interest = D(m["intereses"])
    leases = D(m["arrendamientos"])
    factor = Decimal(1) - tax_rate
    return {
        "formula": "gasto x (1 - tasa de ISR), bajo deducibilidad y aprovechamiento fiscal plenos",
        "factor": factor,
        "items": [
            {
                "concepto": "Intereses",
                "gasto": interest,
                "costo_neto": interest * factor,
                "ahorro_fiscal": interest * tax_rate,
                "substitution": f"{interest} x (1 - {tax_rate})",
            },
            {
                "concepto": "Arrendamientos",
                "gasto": leases,
                "costo_neto": leases * factor,
                "ahorro_fiscal": leases * tax_rate,
                "substitution": f"{leases} x (1 - {tax_rate})",
            },
        ],
        "total": {
            "gasto": interest + leases,
            "costo_neto": (interest + leases) * factor,
            "ahorro_fiscal": (interest + leases) * tax_rate,
        },
    }


def _book_value(m, shares: Decimal, period) -> dict:
    equity = D(m["patrimonio"])
    book_value, book_reason = safe_div(equity, shares, denominator_name="numero de acciones")
    eps = m["upa"]
    dividends = D(m["dividendos_decretados"])
    dps, dps_reason = safe_div(dividends, shares, denominator_name="numero de acciones")
    price = m["precio_mercado"]
    pe, pe_reason = (None, "N/D: precio de mercado por accion no suministrado")
    if price is not None:
        pe, pe_reason = safe_div(D(price), eps, denominator_name="UPA")
    return {
        "acciones": shares,
        "patrimonio_comun": equity,
        "valor_libros": book_value,
        "valor_libros_formula": "patrimonio comun / acciones en circulacion",
        "valor_libros_substitution": f"{equity} / {shares}",
        "valor_libros_reason": book_reason,
        "upa": eps,
        "upa_formula": "utilidad neta / acciones comunes",
        "dpa": dps,
        "dpa_formula": "dividendos decretados / acciones comunes",
        "dpa_substitution": f"{dividends} / {shares}",
        "dpa_reason": dps_reason,
        "precio_mercado": price,
        "precio_mercado_nota": (
            "El valor nominal no se usa como precio de mercado. Capture el precio "
            "en los parametros del periodo para obtener la razon precio/utilidad."
        ),
        "pu": pe,
        "pu_formula": "precio de mercado por accion / UPA",
        "pu_reason": pe_reason,
        "valor_nominal": None if period.par_value is None else D(period.par_value),
    }


def _product_sales(data: Dataset, year: int, m) -> dict:
    period = data.periods[year]
    gross_sales = data.sum_bucket(year, "ingreso_operativo")
    items = []
    total = ZERO
    for product in period.products:
        amount = product.amount
        total += amount
        items.append({
            "producto": product.product,
            "unidades": D(product.quantity),
            "precio_unitario": D(product.unit_price),
            "importe": amount,
            "substitution": f"{product.quantity} x {product.unit_price}",
        })
    for item in items:
        share, reason = safe_div(item["importe"], total, denominator_name="total de productos")
        item["participacion"] = share
        item["participacion_reason"] = reason
    difference = total - gross_sales
    return {
        "formula": "unidades x precio unitario; participacion sobre el total de productos",
        "items": items,
        "total_productos": total,
        "ventas_brutas_contables": gross_sales,
        "diferencia": difference,
        "conciliado": abs(difference) <= Decimal("0.01"),
        "nota": (
            "La diferencia contra las ventas brutas contables se muestra siempre; "
            "no se ajusta ningun dato para cuadrarla."
        ),
    }


def _income_vs_flow(m, m_base, flow, flow_base, year: int, base_year: int) -> dict:
    series = []
    for label, metrics_set, flow_set in (
        (base_year, m_base, flow_base),
        (year, m, flow),
    ):
        net = D(metrics_set["utilidad_neta"]) if metrics_set["utilidad_neta"] is not None else None
        operating = None if flow_set is None else D(flow_set["totals"]["flujo_operacion"])
        series.append({
            "year": label,
            "utilidad_neta": net,
            "flujo_operacion": operating,
            "diferencia": None if (net is None or operating is None) else operating - net,
            "reason": None if flow_set is not None else (
                "N/D: no hay periodo anterior para construir el flujo de este año"
            ),
        })

    bridge = []
    if flow is not None:
        totals = flow["totals"]
        bridge = [
            {"concepto": "Utilidad neta", "valor": totals["utilidad_neta"]},
            {"concepto": "(+) Ajustes no monetarios", "valor": totals["ajustes_no_monetarios"]},
            {"concepto": "(+/-) Cambios en capital de trabajo", "valor": totals["cambio_capital_trabajo"]},
            {"concepto": "Flujo de operacion", "valor": totals["flujo_operacion"]},
        ]
    top_wc = sorted(
        flow["working_capital"], key=lambda r: abs(D(r["efecto"])), reverse=True
    )[:3] if flow else []

    return {
        "formula": "flujo de operacion - utilidad neta",
        "series": series,
        "puente": bridge,
        "principales_ajustes_capital_trabajo": top_wc,
        "nota": "Los tres ajustes de capital de trabajo de mayor magnitud absoluta, con su signo.",
    }


def _dupont_sequence(m0, m1, base_year: int, year: int) -> dict:
    """Sustitucion secuencial: margen, rotacion y multiplicador patrimonial."""

    def components(m):
        margin, _s, margin_reason = _value("margen", m)
        turnover, _s2, turnover_reason = _value("rotacion_activos", m)
        debt, _s3, debt_reason = _value("deuda_activos", m)
        multiplier = None
        if debt is not None and D(debt) != 1:
            multiplier = Decimal(1) / (Decimal(1) - D(debt))
        return margin, turnover, multiplier, (margin_reason or turnover_reason or debt_reason)

    m0_margin, m0_turnover, m0_multiplier, reason0 = components(m0)
    m1_margin, m1_turnover, m1_multiplier, reason1 = components(m1)

    def product(margin, turnover, multiplier):
        if margin is None or turnover is None or multiplier is None:
            return None
        return D(margin) * D(turnover) * D(multiplier)

    r0 = product(m0_margin, m0_turnover, m0_multiplier)
    r1 = product(m1_margin, m0_turnover, m0_multiplier)
    r2 = product(m1_margin, m1_turnover, m0_multiplier)
    r3 = product(m1_margin, m1_turnover, m1_multiplier)

    def difference(a, b):
        return None if (a is None or b is None) else D(a) - D(b)

    effect_margin = difference(r1, r0)
    effect_turnover = difference(r2, r1)
    effect_multiplier = difference(r3, r2)
    total_change = difference(r3, r0)
    sum_effects = None
    if None not in (effect_margin, effect_turnover, effect_multiplier):
        sum_effects = effect_margin + effect_turnover + effect_multiplier

    return {
        "orden": "1) margen, 2) rotacion de activos, 3) multiplicador patrimonial",
        "formula": "R0 = m0 x r0 x e0; R1 = m1 x r0 x e0; R2 = m1 x r1 x e0; R3 = m1 x r1 x e1",
        "componentes": {
            "base": {"year": base_year, "margen": m0_margin, "rotacion": m0_turnover,
                     "multiplicador": m0_multiplier, "reason": reason0},
            "objetivo": {"year": year, "margen": m1_margin, "rotacion": m1_turnover,
                         "multiplicador": m1_multiplier, "reason": reason1},
        },
        "pasos": [
            {"paso": "R0", "descripcion": f"ROE {base_year}", "valor": r0},
            {"paso": "R1", "descripcion": "cambia el margen", "valor": r1},
            {"paso": "R2", "descripcion": "cambia la rotacion", "valor": r2},
            {"paso": "R3", "descripcion": f"cambia el multiplicador = ROE {year}", "valor": r3},
        ],
        "efectos": [
            {"factor": "Margen", "efecto": effect_margin, "detalle": "R1 - R0"},
            {"factor": "Rotacion de activos", "efecto": effect_turnover, "detalle": "R2 - R1"},
            {"factor": "Multiplicador patrimonial", "efecto": effect_multiplier, "detalle": "R3 - R2"},
        ],
        "cambio_roe": total_change,
        "suma_efectos": sum_effects,
        "conciliado": (
            total_change is not None and sum_effects is not None
            and abs(total_change - sum_effects) <= Decimal("0.0000000001")
        ),
        "nota": "Los efectos se presentan en puntos porcentuales al multiplicar por 100.",
    }


def _credit_policy_cost(data: Dataset, year: int, m) -> dict:
    ppc, substitution, reason = _value("ppc", m)
    industry = data.periods[year].industry.get("ppc")
    industry = None if industry is None else D(industry)
    daily_credit_sales, daily_reason = safe_div(
        m["ventas_netas_credito"], m["dias"], denominator_name="dias comerciales")

    value = None
    interpretation = None
    if ppc is not None and industry is not None and daily_credit_sales is not None:
        value = (D(ppc) - industry) * D(daily_credit_sales)
        if value > 0:
            interpretation = (
                "Costo adicional por financiar a los clientes mas dias que la industria."
            )
        elif value < 0:
            interpretation = (
                "No hay costo adicional: cobrar antes que la industria libera efectivo "
                "por este monto."
            )
        else:
            interpretation = "El periodo de cobro iguala a la industria."

    return {
        "formula": "(PPC real - PPC industria) x ventas diarias a credito",
        "ppc_real": ppc,
        "ppc_industria": industry,
        "ventas_diarias_credito": daily_credit_sales,
        "substitution": (
            None if value is None
            else f"({ppc} - {industry}) x {daily_credit_sales}"
        ),
        "valor": value,
        "interpretacion": interpretation,
        "reason": reason or daily_reason or (
            None if industry is not None else "N/D: falta la referencia de industria del PPC"
        ),
        "ppc_substitution": substitution,
    }

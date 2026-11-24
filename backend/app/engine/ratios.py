"""RF-07 - Modulo 5: las 13 razones financieras y el analisis Du Pont.

Las 13 formulas son las confirmadas en el PRD; no se usan alternativas. Los
porcentajes se guardan como fracciones internas y se multiplican por 100 al
presentar. La rotacion de inventarios usa ventas netas por instruccion expresa
del enunciado.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, Optional

from .balance import compute_balance
from .dataset import Dataset
from .income import compute_income
from .money import D, ZERO, safe_div

# key, categoria, etiqueta, unidad, direccion favorable
RATIO_DEFS = [
    ("margen", "Rentabilidad", "Margen de utilidad neta", "porcentaje", "mayor",
     "(utilidad neta / ventas netas) x 100"),
    ("roa", "Rentabilidad", "Rendimiento sobre activos (ROA)", "porcentaje", "mayor",
     "(utilidad neta / activos totales) x 100"),
    ("roe", "Rentabilidad", "Rendimiento sobre patrimonio (ROE)", "porcentaje", "mayor",
     "(utilidad neta / patrimonio) x 100"),
    ("rotacion_cxc", "Utilización de activos", "Rotación de cuentas por cobrar", "veces",
     "mayor", "ventas netas a crédito / cuentas por cobrar netas"),
    ("ppc", "Utilización de activos", "Período promedio de cobro (PPC)", "dias", "menor",
     "cuentas por cobrar netas / (ventas netas a crédito / días)"),
    ("rotacion_inventario", "Utilización de activos", "Rotación de inventarios", "veces",
     "mayor", "ventas netas / inventarios"),
    ("rotacion_fijos", "Utilización de activos", "Rotación de activos fijos", "veces",
     "mayor", "ventas netas / activos fijos netos"),
    ("rotacion_activos", "Utilización de activos", "Rotación de activos totales", "veces",
     "mayor", "ventas netas / activos totales"),
    ("circulante", "Liquidez", "Razón circulante", "veces", "mayor",
     "activos corrientes / pasivos corrientes"),
    ("rapida", "Liquidez", "Razón rápida (prueba ácida)", "veces", "mayor",
     "(activos corrientes - inventarios) / pasivos corrientes"),
    ("deuda_activos", "Utilización de deudas", "Deudas a activos totales", "porcentaje",
     "menor", "(pasivos totales / activos totales) x 100"),
    ("interes_ganado", "Utilización de deudas", "Veces que se gana el interés", "veces",
     "mayor", "UAII / gastos por intereses"),
    ("cobertura_fijos", "Utilización de deudas", "Cobertura de cargos fijos", "veces",
     "mayor", "(UAII + arrendamientos) / (intereses + arrendamientos)"),
]

YELLOW_LIMIT = Decimal("0.10")


def metrics(data: Dataset, year: int, base_year: Optional[int] = None) -> Dict[str, Optional[Decimal]]:
    """Magnitudes base para razones e indicadores complementarios."""
    period = data.periods[year]
    income = compute_income(data, year)["totals"]
    balance = compute_balance(data, year, base_year)["totals"]

    net_receivables = data.sum_tag(year, "cxc", "contra_cxc")
    inventory = data.sum_tag(year, "inventario")
    net_sales = income["ventas_netas"]
    credit_fraction = D(period.credit_sales_fraction)

    return {
        "utilidad_neta": income["utilidad_neta"],
        "ventas_netas": net_sales,
        "ventas_netas_credito": net_sales * credit_fraction,
        "uaii": income["uaii"],
        "uai": income["uai"],
        "isr": income["isr"],
        "intereses": income["intereses"],
        "arrendamientos": income["arrendamientos"],
        "depreciacion": income["depreciacion"],
        "amortizacion": income["amortizacion"],
        "upa": income["upa"],
        "activos_corrientes": balance["activos_corrientes"],
        "activos_fijos_netos": balance["activos_fijos_netos"],
        "activos_totales": balance["activos_totales"],
        "pasivos_corrientes": balance["pasivos_corrientes"],
        "pasivos_totales": balance["pasivos_totales"],
        "patrimonio": balance["patrimonio"],
        "retenidas_cierre": balance["retenidas_cierre"],
        "dividendos_decretados": balance["dividendos_decretados"],
        "cxc_netas": net_receivables,
        "inventarios": inventory,
        "dias": D(period.commercial_days),
        "acciones": D(period.shares),
        "precio_mercado": None if period.market_price is None else D(period.market_price),
        "tasa_isr": D(period.tax_rate),
        "fraccion_credito": credit_fraction,
    }


def _value(key: str, m: Dict[str, Optional[Decimal]]):
    """Devuelve (valor_fraccion_o_veces, sustitucion, motivo_nd)."""
    if key == "margen":
        v, r = safe_div(m["utilidad_neta"], m["ventas_netas"], denominator_name="ventas netas")
        return v, f"{m['utilidad_neta']} / {m['ventas_netas']}", r
    if key == "roa":
        v, r = safe_div(m["utilidad_neta"], m["activos_totales"], denominator_name="activos totales")
        return v, f"{m['utilidad_neta']} / {m['activos_totales']}", r
    if key == "roe":
        v, r = safe_div(m["utilidad_neta"], m["patrimonio"], denominator_name="patrimonio")
        return v, f"{m['utilidad_neta']} / {m['patrimonio']}", r
    if key == "rotacion_cxc":
        v, r = safe_div(m["ventas_netas_credito"], m["cxc_netas"], denominator_name="CxC netas")
        return v, f"{m['ventas_netas_credito']} / {m['cxc_netas']}", r
    if key == "ppc":
        daily, r = safe_div(m["ventas_netas_credito"], m["dias"], denominator_name="dias")
        if r:
            return None, "", r
        v, r2 = safe_div(m["cxc_netas"], daily, denominator_name="ventas diarias a credito")
        return v, f"{m['cxc_netas']} / ({m['ventas_netas_credito']} / {m['dias']})", r2
    if key == "rotacion_inventario":
        v, r = safe_div(m["ventas_netas"], m["inventarios"], denominator_name="inventarios")
        return v, f"{m['ventas_netas']} / {m['inventarios']}", r
    if key == "rotacion_fijos":
        v, r = safe_div(m["ventas_netas"], m["activos_fijos_netos"],
                        denominator_name="activos fijos netos")
        return v, f"{m['ventas_netas']} / {m['activos_fijos_netos']}", r
    if key == "rotacion_activos":
        v, r = safe_div(m["ventas_netas"], m["activos_totales"], denominator_name="activos totales")
        return v, f"{m['ventas_netas']} / {m['activos_totales']}", r
    if key == "circulante":
        v, r = safe_div(m["activos_corrientes"], m["pasivos_corrientes"],
                        denominator_name="pasivos corrientes")
        return v, f"{m['activos_corrientes']} / {m['pasivos_corrientes']}", r
    if key == "rapida":
        numerator = D(m["activos_corrientes"]) - D(m["inventarios"])
        v, r = safe_div(numerator, m["pasivos_corrientes"], denominator_name="pasivos corrientes")
        return v, f"({m['activos_corrientes']} - {m['inventarios']}) / {m['pasivos_corrientes']}", r
    if key == "deuda_activos":
        v, r = safe_div(m["pasivos_totales"], m["activos_totales"], denominator_name="activos totales")
        return v, f"{m['pasivos_totales']} / {m['activos_totales']}", r
    if key == "interes_ganado":
        v, r = safe_div(m["uaii"], m["intereses"], denominator_name="gastos por intereses")
        return v, f"{m['uaii']} / {m['intereses']}", r
    if key == "cobertura_fijos":
        numerator = D(m["uaii"]) + D(m["arrendamientos"])
        denominator = D(m["intereses"]) + D(m["arrendamientos"])
        v, r = safe_div(numerator, denominator, denominator_name="intereses mas arrendamientos")
        return v, (f"({m['uaii']} + {m['arrendamientos']}) / "
                   f"({m['intereses']} + {m['arrendamientos']})"), r
    raise KeyError(key)


def _semaforo(value, industry, direction: str):
    """favorable | aceptable | desfavorable | no_calculable + desviacion."""
    if value is None or industry is None:
        return "no_calculable", None
    value = D(value)
    industry = D(industry)
    if industry == 0:
        return "no_calculable", None
    if direction == "mayor":
        if value >= industry:
            return "favorable", ZERO
        deviation = (industry - value) / abs(industry)
    else:
        if value <= industry:
            return "favorable", ZERO
        deviation = (value - industry) / abs(industry)
    return ("aceptable" if deviation <= YELLOW_LIMIT else "desfavorable"), deviation


def _trend(target, base, direction: str) -> str:
    if target is None or base is None:
        return "no_calculable"
    diff = D(target) - D(base)
    if diff == 0:
        return "estable"
    improved = diff > 0 if direction == "mayor" else diff < 0
    return "mejora" if improved else "deterioro"


def compute_ratios(data: Dataset, year: int, base_year: int) -> dict:
    target_metrics = metrics(data, year, base_year)
    base_metrics = metrics(data, base_year)
    industry = data.periods[year].industry

    ratios = []
    for key, category, label, unit, direction, formula in RATIO_DEFS:
        value, substitution, reason = _value(key, target_metrics)
        base_value, base_substitution, base_reason = _value(key, base_metrics)
        reference = industry.get(key)
        reference = None if reference is None else D(reference)
        status, deviation = _semaforo(value, reference, direction)
        ratios.append({
            "key": key,
            "category": category,
            "label": label,
            "unit": unit,
            "direction": direction,
            "formula": formula,
            "value": value,
            "value_base": base_value,
            "industry": reference,
            "difference": None if (value is None or reference is None) else D(value) - reference,
            "deviation": deviation,
            "status": status,
            "trend": _trend(value, base_value, direction),
            "substitution": substitution,
            "substitution_base": base_substitution,
            "reason": reason,
            "reason_base": base_reason,
        })

    return {
        "year": year,
        "base_year": base_year,
        "ratios": ratios,
        "dupont": compute_dupont(target_metrics, base_metrics, year, base_year),
        "comments": _comments(ratios),
        "metrics": {"target": target_metrics, "base": base_metrics},
        "warnings": [],
    }


def compute_dupont(target, base, year: int, base_year: int) -> dict:
    """ROA = margen x rotacion de activos; ROE = ROA / (1 - pasivos/activos)."""
    rows = []
    for label, m, period_year in (("base", base, base_year), ("target", target, year)):
        margin, _s, margin_reason = _value("margen", m)
        turnover, _s2, turnover_reason = _value("rotacion_activos", m)
        debt_ratio, _s3, debt_reason = _value("deuda_activos", m)
        roa = None if (margin is None or turnover is None) else D(margin) * D(turnover)
        multiplier = None
        roe = None
        if debt_ratio is not None and D(debt_ratio) != 1:
            multiplier = Decimal(1) / (Decimal(1) - D(debt_ratio))
            roe = None if roa is None else D(roa) * multiplier
        rows.append({
            "serie": label,
            "year": period_year,
            "margen": margin,
            "rotacion_activos": turnover,
            "deuda_activos": debt_ratio,
            "multiplicador": multiplier,
            "roa": roa,
            "roe": roe,
            "reason": margin_reason or turnover_reason or debt_reason,
        })
    return {
        "formula_roa": "ROA = margen x rotacion de activos totales",
        "formula_roe": "ROE = ROA / (1 - pasivos totales / activos totales)",
        "series": rows,
    }


def _comments(ratios) -> list:
    """Comentario automatico por categoria, basado en reglas (sin IA)."""
    by_category: Dict[str, list] = {}
    for ratio in ratios:
        by_category.setdefault(ratio["category"], []).append(ratio)

    comments = []
    for category, items in by_category.items():
        favorable = [r for r in items if r["status"] == "favorable"]
        unfavorable = [r for r in items if r["status"] == "desfavorable"]
        acceptable = [r for r in items if r["status"] == "aceptable"]
        not_computable = [r for r in items if r["status"] == "no_calculable"]
        improving = [r for r in items if r["trend"] == "mejora"]
        worsening = [r for r in items if r["trend"] == "deterioro"]

        parts = [
            f"{len(favorable)} de {len(items)} indicadores igualan o superan la referencia de industria."
        ]
        if unfavorable:
            parts.append(
                "Desviacion mayor al 10% en: "
                + ", ".join(r["label"] for r in unfavorable) + "."
            )
        if acceptable:
            parts.append(
                "Desviacion desfavorable hasta 10% en: "
                + ", ".join(r["label"] for r in acceptable) + "."
            )
        if worsening:
            parts.append("Tendencia desfavorable contra el periodo anterior en: "
                         + ", ".join(r["label"] for r in worsening) + ".")
        if improving:
            parts.append("Mejoran: " + ", ".join(r["label"] for r in improving) + ".")
        if not_computable:
            parts.append("Sin calcular: " + ", ".join(r["label"] for r in not_computable) + ".")
        parts.append("Comparacion orientativa, no diagnostico absoluto.")
        comments.append({"category": category, "text": " ".join(parts)})
    return comments

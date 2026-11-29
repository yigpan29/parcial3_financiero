"""RF-07 - Modulo 5: las 13 razones financieras y el analisis Du Pont.

Las 13 formulas son las confirmadas en el PRD; no se usan alternativas. Los
porcentajes se guardan como fracciones internas y se multiplican por 100 al
presentar. La rotacion de inventarios usa ventas netas por instruccion expresa
del enunciado.

Salvaguardas de interpretacion (no cambian las formulas):
- Un periodo sin cuentas de resultados (por ejemplo 2023, solo balance) no
  produce razones que dependan de ventas o utilidades: quedan "N/D — datos
  insuficientes" en lugar de un cero que parezca real.
- El ROE con patrimonio menor o igual a cero no es interpretable: queda
  "N/D — patrimonio no positivo" y no recibe semaforo ni tendencia.
- Si el balance no cuadra, las razones se siguen calculando con los saldos
  capturados pero se marcan como provisionales, y la conciliacion Du Pont
  (que asume Activos = Pasivos + Capital) se declara no valida.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Dict, Optional

from .balance import compute_balance
from .dataset import BALANCE_BUCKETS, INCOME_BUCKETS, Dataset
from .income import compute_income
from .money import D, ZERO, safe_div

# key, categoria, etiqueta, unidad, direccion favorable, formula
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
     "activos circulantes / pasivos circulantes"),
    ("rapida", "Liquidez", "Razón rápida (prueba ácida)", "veces", "mayor",
     "(activos circulantes - inventarios) / pasivos circulantes"),
    ("deuda_activos", "Utilización de deudas", "Deudas a activos totales", "porcentaje",
     "menor", "(pasivos totales / activos totales) x 100"),
    ("interes_ganado", "Utilización de deudas", "Veces que se gana el interés", "veces",
     "mayor", "UAII / gastos por intereses"),
    ("cobertura_fijos", "Utilización de deudas", "Cobertura de cargos fijos", "veces",
     "mayor", "(UAII + arrendamientos) / (intereses + arrendamientos)"),
]

YELLOW_LIMIT = Decimal("0.10")

SEMAFORO_CRITERIO = (
    "Semáforo: verde si iguala o mejora el promedio de la industria; amarillo si la "
    "desviación desfavorable es de hasta 10%; rojo si supera el 10%. La desviación se mide "
    "como |razón − industria| / industria en la dirección desfavorable de cada razón. "
    "El umbral del 10% es un criterio de evaluación definido por esta aplicación; no "
    "proviene del libro ni del enunciado."
)

INSUFFICIENT = "N/D — datos insuficientes"
NON_POSITIVE_EQUITY = "N/D — patrimonio no positivo"

# Datos que necesita cada razon: "resultados" (ventas, utilidades, intereses)
# y/o "balance" (saldos de fin de año).
_NEEDS = {
    "margen": ("resultados",),
    "roa": ("resultados", "balance"),
    "roe": ("resultados", "balance"),
    "rotacion_cxc": ("resultados", "balance"),
    "ppc": ("resultados", "balance"),
    "rotacion_inventario": ("resultados", "balance"),
    "rotacion_fijos": ("resultados", "balance"),
    "rotacion_activos": ("resultados", "balance"),
    "circulante": ("balance",),
    "rapida": ("balance",),
    "deuda_activos": ("balance",),
    "interes_ganado": ("resultados",),
    "cobertura_fijos": ("resultados",),
}

# Tolerancia para declarar que el ROE de Du Pont reproduce el ROE directo.
DUPONT_TOLERANCE = Decimal("0.0000000001")


def _has_bucket_rows(data: Dataset, year: int, buckets) -> bool:
    wanted = set(buckets)
    return any((account.report_bucket or "") in wanted for account, _b in data.rows(year))


def metrics(data: Dataset, year: int, base_year: Optional[int] = None) -> Dict[str, Optional[Decimal]]:
    """Magnitudes base para razones e indicadores complementarios."""
    period = data.periods[year]
    income = compute_income(data, year)["totals"]
    balance_result = compute_balance(data, year, base_year)
    balance = balance_result["totals"]
    cuadre = balance_result["checks"]["cuadre"]

    net_receivables = data.sum_tag(year, "cxc", "contra_cxc")
    inventory = data.sum_tag(year, "inventario")
    net_sales = income["ventas_netas"]
    credit_fraction = D(period.credit_sales_fraction)

    return {
        "utilidad_neta": income["utilidad_neta"],
        "ventas_netas": net_sales,
        "ventas_netas_credito": net_sales * credit_fraction,
        "costo_ventas": income["costo_ventas"],
        "utilidad_bruta": income["utilidad_bruta"],
        "gastos_operativos": income["gastos_operativos"],
        "ingresos_no_operativos": income["ingresos_no_operativos"],
        "otros_no_operativos": income["otros_no_operativos"],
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
        "caja": data.sum_tag(year, "caja"),
        "dias": D(period.commercial_days),
        "acciones": D(period.shares),
        "precio_mercado": None if period.market_price is None else D(period.market_price),
        "tasa_isr": D(period.tax_rate),
        "fraccion_credito": credit_fraction,
        "balance_cuadra": bool(cuadre["conciliado"]),
        "diferencia_balance": cuadre["diferencia"],
        "datos_resultados": _has_bucket_rows(data, year, INCOME_BUCKETS),
        "datos_balance": _has_bucket_rows(data, year, BALANCE_BUCKETS),
    }


def _insufficient(key: str, m) -> bool:
    for need in _NEEDS[key]:
        if need == "resultados" and not m.get("datos_resultados", True):
            return True
        if need == "balance" and not m.get("datos_balance", True):
            return True
    return False


def _value(key: str, m: Dict[str, Optional[Decimal]]):
    """Devuelve (valor_fraccion_o_veces, sustitucion, motivo_nd)."""
    if key not in _NEEDS:
        raise KeyError(key)
    if _insufficient(key, m):
        return None, "", INSUFFICIENT
    if key == "margen":
        v, r = safe_div(m["utilidad_neta"], m["ventas_netas"], denominator_name="ventas netas")
        return v, f"{m['utilidad_neta']} / {m['ventas_netas']}", r
    if key == "roa":
        v, r = safe_div(m["utilidad_neta"], m["activos_totales"], denominator_name="activos totales")
        return v, f"{m['utilidad_neta']} / {m['activos_totales']}", r
    if key == "roe":
        substitution = f"{m['utilidad_neta']} / {m['patrimonio']}"
        if m["patrimonio"] is not None and D(m["patrimonio"]) <= 0:
            return None, substitution, NON_POSITIVE_EQUITY
        v, r = safe_div(m["utilidad_neta"], m["patrimonio"], denominator_name="patrimonio")
        return v, substitution, r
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
    # cobertura_fijos
    numerator = D(m["uaii"]) + D(m["arrendamientos"])
    denominator = D(m["intereses"]) + D(m["arrendamientos"])
    v, r = safe_div(numerator, denominator, denominator_name="intereses mas arrendamientos")
    return v, (f"({m['uaii']} + {m['arrendamientos']}) / "
               f"({m['intereses']} + {m['arrendamientos']})"), r


_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_EXACT_NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def readable_substitution(text: str, *, exact: bool = False) -> str:
    """Sustitucion legible: separador de miles y sin ceros decimales sobrantes.

    "208500.00000000 / 9311000.00" -> "208,500 / 9,311,000". Solo cambia la
    presentacion; el calculo usa la sustitucion exacta.
    """
    if not text:
        return text

    def pretty(match):
        try:
            number = Decimal(match.group(0))
        except InvalidOperation:
            return match.group(0)
        if number == number.to_integral_value():
            return f"{number:,.0f}"
        if exact:
            return f"{number:,f}".rstrip("0")
        return f"{number.quantize(Decimal('0.01')):,.2f}"

    return (_EXACT_NUMBER if exact else _NUMBER).sub(pretty, text)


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


def _difference(value, reference):
    return None if (value is None or reference is None) else D(value) - reference


def compute_ratios(data: Dataset, year: int, base_year: int) -> dict:
    # Importacion local: validation -> extras -> ratios formaria un ciclo.
    from .validation import compute_validation
    from .ratio_comments import build_comments

    target_metrics = metrics(data, year, base_year)
    base_metrics = metrics(data, base_year)
    industry = data.periods[year].industry
    validation = compute_validation(data, year, base_year)

    provisional_target = bool(validation["provisional"]) or not target_metrics["balance_cuadra"]
    provisional_base = not base_metrics["balance_cuadra"]

    ratios = []
    for key, category, label, unit, direction, formula in RATIO_DEFS:
        value, substitution, reason = _value(key, target_metrics)
        base_value, base_substitution, base_reason = _value(key, base_metrics)
        reference = industry.get(key)
        reference = None if reference is None else D(reference)
        status, deviation = _semaforo(value, reference, direction)
        status_base, deviation_base = _semaforo(base_value, reference, direction)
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
            "difference": _difference(value, reference),
            "difference_base": _difference(base_value, reference),
            "deviation": deviation,
            "deviation_base": deviation_base,
            "status": status,
            "status_base": status_base,
            "trend": _trend(value, base_value, direction),
            "substitution": substitution,
            "substitution_base": base_substitution,
            "substitution_display": readable_substitution(substitution),
            "substitution_base_display": readable_substitution(base_substitution),
            "reason": reason,
            "reason_base": base_reason,
            "provisional": provisional_target and value is not None,
            "provisional_base": provisional_base and base_value is not None,
        })

    dupont = compute_dupont(target_metrics, base_metrics, year, base_year)
    alerts = _alerts(year, base_year, target_metrics, base_metrics, validation,
                     provisional_target, provisional_base, dupont)

    return {
        "year": year,
        "base_year": base_year,
        "ratios": ratios,
        "dupont": dupont,
        "comments": build_comments(ratios, target_metrics, base_metrics, data, year, base_year,
                                   provisional_target or provisional_base),
        "metrics": {"target": target_metrics, "base": base_metrics},
        "provisional": provisional_target or provisional_base,
        "provisional_target": provisional_target,
        "provisional_base": provisional_base,
        "criterio_semaforo": SEMAFORO_CRITERIO,
        "alertas": alerts,
        "warnings": [],
    }


def _alerts(year, base_year, target, base, validation, provisional_target, provisional_base,
            dupont) -> list:
    alerts = []
    for period_year, m, provisional in ((year, target, provisional_target),
                                        (base_year, base, provisional_base)):
        if not m["balance_cuadra"]:
            alerts.append({
                "code": f"balance_descuadrado_{period_year}",
                "level": "error",
                "message": (
                    f"El balance de {period_year} no cuadra (Activos − (Pasivos + Capital) = "
                    f"{D(m['diferencia_balance']):,.2f}). Las razones de {period_year} se "
                    "calculan con los saldos capturados y son provisionales."
                ),
            })
        elif provisional and period_year == year:
            alerts.append({
                "code": f"validacion_{period_year}",
                "level": "aviso",
                "message": (
                    f"Hay conciliaciones fallidas en {period_year}: "
                    f"{validation['message']} Las razones de {period_year} son provisionales."
                ),
            })
        if m["datos_balance"] and m["patrimonio"] is not None and D(m["patrimonio"]) <= 0:
            alerts.append({
                "code": f"patrimonio_no_positivo_{period_year}",
                "level": "aviso",
                "message": (
                    f"El patrimonio de {period_year} es {D(m['patrimonio']):,.2f}: el ROE y el "
                    "ROE de Du Pont no son interpretables y se muestran como N/D."
                ),
            })
        if not m["datos_resultados"]:
            alerts.append({
                "code": f"sin_resultados_{period_year}",
                "level": "aviso",
                "message": (
                    f"{period_year} no tiene estado de resultados capturado: las razones que "
                    "usan ventas, utilidades o intereses quedan N/D — datos insuficientes."
                ),
            })
    if not dupont["conciliacion"]["valida"] and dupont["conciliacion"]["mensaje"]:
        alerts.append({"code": "dupont_no_valido", "level": "error",
                       "message": dupont["conciliacion"]["mensaje"]})
    return alerts


def compute_dupont(target, base, year: int, base_year: int) -> dict:
    """ROA = margen x rotacion de activos; ROE = ROA / (1 - pasivos/activos).

    La formula no se altera para forzar coincidencias: si el balance no cuadra,
    Activos x (1 - Pasivos/Activos) ya no es igual al patrimonio y el ROE de
    Du Pont se aparta del ROE directo. Esa diferencia se informa.
    """
    rows = []
    problems = []
    for label, m, period_year in (("base", base, base_year), ("target", target, year)):
        margin, _s, margin_reason = _value("margen", m)
        turnover, _s2, turnover_reason = _value("rotacion_activos", m)
        debt_ratio, _s3, debt_reason = _value("deuda_activos", m)
        direct_roe, _s4, direct_reason = _value("roe", m)
        roa = None if (margin is None or turnover is None) else D(margin) * D(turnover)

        multiplier = None
        roe = None
        reason = margin_reason or turnover_reason or debt_reason
        equity_ok = not (m["patrimonio"] is not None and D(m["patrimonio"]) <= 0)
        if not equity_ok:
            reason = NON_POSITIVE_EQUITY
        elif debt_ratio is not None and D(debt_ratio) < 1:
            # 1 - deuda/activos <= 0 equivale a un capital implicito no positivo.
            multiplier = Decimal(1) / (Decimal(1) - D(debt_ratio))
            roe = None if roa is None else D(roa) * multiplier
        elif debt_ratio is not None:
            reason = NON_POSITIVE_EQUITY

        difference = None if (roe is None or direct_roe is None) else D(roe) - D(direct_roe)
        # Que ambos ROE coincidan numericamente no basta: Du Pont asume
        # Activos = Pasivos + Capital, asi que la conciliacion solo es valida si
        # ademas el balance cuadra dentro de la tolerancia contable (un centavo).
        roe_match = None if difference is None else abs(difference) <= DUPONT_TOLERANCE
        balanced = bool(m["balance_cuadra"])
        has_data = bool(m["datos_resultados"]) and bool(m["datos_balance"])
        if roe_match is None:
            reconciles = False if (has_data and not balanced) else None
        else:
            reconciles = roe_match and balanced
        reconciliation_reason = None
        if reconciles is False:
            problems.append((period_year, roe, direct_roe, m, roe_match))
            if not balanced:
                reconciliation_reason = (
                    f"Balance descuadrado ({D(m['diferencia_balance']):,.2f})"
                    + ("; los dos ROE coinciden, pero eso no valida la conciliación"
                       if roe_match else "")
                )
            else:
                reconciliation_reason = "El ROE de Du Pont no reproduce el ROE directo"

        rows.append({
            "serie": label,
            "year": period_year,
            "margen": margin,
            "rotacion_activos": turnover,
            "deuda_activos": debt_ratio,
            "multiplicador": multiplier,
            "roa": roa,
            "roe": roe,
            "roe_directo": direct_roe,
            "diferencia_roe": difference,
            "roe_coincide": roe_match,
            "concilia": reconciles,
            "motivo_conciliacion": reconciliation_reason,
            "balance_cuadra": balanced,
            "diferencia_balance": m["diferencia_balance"],
            "reason": reason or (direct_reason if roe is None else None),
        })

    if problems:
        parts = []
        for period_year, roe, direct, m, roe_match in problems:
            if roe is None or direct is None:
                comparison = "sin ROE comparable"
            elif roe_match:
                comparison = f"ROE directo y ROE Du Pont coinciden en {D(direct) * 100:,.2f}%"
            else:
                comparison = (f"ROE directo {D(direct) * 100:,.2f}% frente a ROE Du Pont "
                              f"{D(roe) * 100:,.2f}%")
            if not m["balance_cuadra"]:
                comparison += (f", con el balance descuadrado en "
                               f"{D(m['diferencia_balance']):,.2f}")
            parts.append(f"{period_year}: {comparison}")
        unbalanced = [str(p[0]) for p in problems if not p[3]["balance_cuadra"]]
        if unbalanced:
            message = (
                f"La conciliación Du Pont no es válida: el balance de {', '.join(unbalanced)} "
                "no cuadra y Du Pont asume Activos = Pasivos + Capital. "
                + "; ".join(parts) + ". Aunque ambos ROE coincidan, el resultado no se "
                "considera conciliado mientras exista el descuadre; los resultados son "
                "provisionales."
            )
        else:
            message = ("La conciliación Du Pont no es válida: el ROE de Du Pont no reproduce el "
                       "ROE directo. " + "; ".join(parts) + ".")
        conciliation = {"valida": False, "mensaje": message}
    else:
        computable = [r for r in rows if r["concilia"] is not None]
        conciliation = {
            "valida": bool(computable),
            "mensaje": (
                "El ROE de Du Pont coincide con el ROE directo (utilidad neta / patrimonio) "
                "en los períodos calculables."
                if computable else
                "No hay períodos con datos suficientes para conciliar Du Pont."
            ),
        }

    return {
        "formula_roa": "ROA = margen × rotación de activos totales",
        "formula_roe": "ROE = ROA ÷ (1 − pasivos totales / activos totales)",
        "series": rows,
        "conciliacion": conciliation,
    }

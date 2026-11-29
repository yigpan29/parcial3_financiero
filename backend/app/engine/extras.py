"""RF-09 - Modulo 7: siete indicadores complementarios.

Salvaguardas de interpretacion (no cambian las formulas del enunciado):
- Escudo fiscal: el teorico es (depreciacion + amortizacion) x tasa; el ahorro
  efectivo del periodo es el ISR que se pagaria sin esos gastos menos el ISR
  actual. Con perdidas fiscales ambos difieren.
- Costo despues de impuestos: el teorico supone deducibilidad plena; el
  efectivo solo cuenta el ISR realmente ahorrado con la utilidad gravable.
- Du Pont descompuesto: usa las mismas validaciones que el modulo de razones
  (patrimonio positivo, datos suficientes, balance cuadrado). La suma de
  efectos siempre iguala R3 - R0 por construccion; la conciliacion financiera
  exige ademas que R0 y R3 reproduzcan el ROE directo con el balance cuadrado.
- Datos faltantes (un año sin estado de resultados o sin ventas por producto)
  se informan como N/D, nunca como cero.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional

from .cashflow import compute_cashflow
from .dataset import Dataset
from .money import D, ZERO, safe_div
from .ratios import DUPONT_TOLERANCE, INSUFFICIENT, NON_POSITIVE_EQUITY, _value, metrics
from .ratios import readable_substitution

# Grupos de capital de trabajo: los tres inventarios juntos y las cuentas por
# cobrar netas de su estimacion, como los presenta el enunciado.
WC_GROUPS = {
    "cxc": ("cxc_netas", "Cuentas por cobrar netas de estimación"),
    "contra_cxc": ("cxc_netas", "Cuentas por cobrar netas de estimación"),
    "inventario": ("inventarios", "Inventarios (materia prima, en proceso y terminados)"),
}

DUPONT_ORDER_NOTE = (
    "Las contribuciones dependen del orden de sustitución elegido (1° margen, 2° rotación, "
    "3° multiplicador). Con otro orden cada factor recibiría una parte algo distinta del "
    "cambio, aunque la suma total sería la misma."
)


def compute_extras(data: Dataset, year: int, base_year: int) -> dict:
    period = data.periods[year]
    m = metrics(data, year, base_year)
    m_base = metrics(data, base_year)
    flow = compute_cashflow(data, year, base_year)
    flow_base = None
    previous = _previous_year(data, base_year)
    if previous is not None and m_base["datos_resultados"]:
        flow_base = compute_cashflow(data, base_year, previous)

    tax_rate = D(m["tasa_isr"])

    return {
        "year": year,
        "base_year": base_year,
        "escudo_fiscal": _tax_shield(m, tax_rate, flow, year),
        "costo_despues_impuestos": _after_tax_cost(m, tax_rate, year),
        "valor_libros_pu": _book_value(data, m, m_base, year, base_year),
        "ventas_por_producto": _product_sales(data, year),
        "utilidad_vs_flujo": _income_vs_flow(data, m, m_base, flow, flow_base, year, base_year),
        "dupont_descompuesto": _dupont_sequence(m_base, m, base_year, year),
        "costo_politica_credito": _credit_policy_cost(data, year, m),
        "warnings": [],
    }


def _previous_year(data: Dataset, year: int) -> Optional[int]:
    years = sorted(y for y in data.periods if y < year)
    return years[-1] if years else None


def _money(value) -> str:
    number = D(value)
    if number == number.to_integral_value():
        return f"{number:,.0f}"
    return f"{number:,.2f}"


def _isr(ebt: Decimal, tax_rate: Decimal) -> Decimal:
    """ISR del enunciado: tasa sobre la UAI positiva; sin credito por perdidas."""
    return (ebt if ebt > 0 else ZERO) * tax_rate


# ------------------------------------------------------------------ 1. escudo fiscal
def _tax_shield(m, tax_rate: Decimal, flow, year: int) -> dict:
    depreciation = D(m["depreciacion"])
    amortization = D(m["amortizacion"])
    non_cash = depreciation + amortization
    theoretical = non_cash * tax_rate

    ebt = D(m["uai"])
    isr_actual = D(m["isr"])
    ebt_without = ebt + non_cash
    isr_without = _isr(ebt_without, tax_rate)
    net_without = ebt_without - isr_without
    # Ahorro efectivo: el ISR adicional que se pagaria sin esos gastos.
    effective = isr_without - isr_actual
    unused = theoretical - effective

    flow_with = None if flow is None else D(flow["totals"]["flujo_operacion"])
    # Sin depreciacion ni amortizacion la utilidad sube en (gasto - ISR adicional)
    # y desaparece el ajuste no monetario: el flujo baja exactamente en el ISR
    # adicional que se pagaria.
    flow_without = None if flow_with is None else flow_with - effective

    warning = None
    if unused > 0:
        warning = (
            f"En {year} la UAI es {_money(ebt)}: no hay suficiente utilidad gravable para "
            f"aprovechar todo el escudo. El ahorro efectivo es {_money(effective)}, no "
            f"{_money(theoretical)}; quedan {_money(unused)} sin aprovechar en el período "
            "(el ISR del caso no reconoce créditos por pérdidas)."
        )

    return {
        "formula": "(depreciación + amortización) × tasa de ISR",
        "substitution": f"({depreciation} + {amortization}) x {tax_rate}",
        "substitution_display": (f"({_money(depreciation)} + {_money(amortization)}) × "
                                 f"{tax_rate * 100:.0f}% = {_money(theoretical)}"),
        "depreciacion": depreciation,
        "amortizacion": amortization,
        "base": non_cash,
        "tasa": tax_rate,
        "valor": theoretical,
        "teorico": theoretical,
        "ahorro_efectivo": effective,
        "ahorro_efectivo_formula": "ISR sin depreciación ni amortización − ISR actual",
        "ahorro_efectivo_display": (f"{_money(isr_without)} − {_money(isr_actual)} = "
                                    f"{_money(effective)}"),
        "no_aprovechado": unused,
        "advertencia": warning,
        "escenario_sin_gastos": {
            "uai": ebt_without,
            "isr": isr_without,
            "utilidad_neta": net_without,
            "flujo_operacion": flow_without,
            "nota": (
                "Escenario comparativo: se retiran la depreciación y la amortización del estado "
                "de resultados y sus ajustes no monetarios del flujo; el ISR se recalcula al "
                f"{tax_rate * 100:.0f}% sobre la UAI positiva y lo demás se mantiene constante. "
                "El flujo baja exactamente en el ahorro fiscal efectivo."
            ),
        },
        "escenario_actual": {
            "uai": ebt,
            "isr": isr_actual,
            "utilidad_neta": D(m["utilidad_neta"]),
            "flujo_operacion": flow_with,
        },
    }


# ------------------------------------------------------------------ 2. costo despues de ISR
def _after_tax_cost(m, tax_rate: Decimal, year: int) -> dict:
    ebt = D(m["uai"])
    isr_actual = _isr(ebt, tax_rate)
    factor = Decimal(1) - tax_rate

    def item(concept: str, expense: Decimal) -> dict:
        theoretical_saving = expense * tax_rate
        # ISR que se pagaria sin este gasto menos el ISR actual.
        effective_saving = _isr(ebt + expense, tax_rate) - isr_actual
        return {
            "concepto": concept,
            "gasto": expense,
            "costo_neto": expense * factor,
            "ahorro_fiscal": theoretical_saving,
            "ahorro_efectivo": effective_saving,
            "costo_neto_efectivo": expense - effective_saving,
            "substitution": f"{expense} x (1 - {tax_rate})",
            "substitution_display": f"{_money(expense)} × (1 − {tax_rate * 100:.0f}%) = "
                                    f"{_money(expense * factor)}",
        }

    interest = D(m["intereses"])
    leases = D(m["arrendamientos"])
    items = [item("Intereses", interest), item("Arrendamientos", leases)]
    total_expense = interest + leases
    total_effective = _isr(ebt + total_expense, tax_rate) - isr_actual
    total_theoretical = total_expense * tax_rate

    warning = None
    if total_effective < total_theoretical:
        warning = (
            f"En {year} la UAI es {_money(ebt)}: la utilidad gravable no alcanza para deducir "
            f"plenamente estos gastos. El ahorro fiscal aprovechable es "
            f"{_money(total_effective)} (no {_money(total_theoretical)}) y el costo efectivo "
            f"después de impuestos es {_money(total_expense - total_effective)}, mayor que el "
            "teórico. Los ahorros por gasto no se suman entre sí: cada uno depende de cuánta "
            "utilidad gravable queda, por eso el total se calcula en conjunto."
        )

    return {
        "formula": "gasto × (1 − tasa de ISR), bajo deducibilidad y aprovechamiento fiscal plenos",
        "formula_efectiva": "gasto − (ISR sin el gasto − ISR actual)",
        "factor": factor,
        "items": items,
        "total": {
            "gasto": total_expense,
            "costo_neto": total_expense * factor,
            "ahorro_fiscal": total_theoretical,
            "ahorro_efectivo": total_effective,
            "costo_neto_efectivo": total_expense - total_effective,
        },
        "advertencia": warning,
    }


# ------------------------------------------------------------------ 3. valor en libros
def _book_row(data: Dataset, m, period_year: int) -> dict:
    period = data.periods[period_year]
    shares = D(m["acciones"])
    equity = D(m["patrimonio"])
    book_value, book_reason = safe_div(equity, shares, denominator_name="número de acciones")
    if book_value is not None and equity <= 0:
        book_reason = (f"Patrimonio no positivo ({_money(equity)}): el valor en libros no "
                       "representa un valor para el accionista")
    has_income = bool(m["datos_resultados"])
    eps = m["upa"] if has_income else None
    eps_reason = None if has_income else INSUFFICIENT
    dividends = D(m["dividendos_decretados"])
    dps, dps_reason = (safe_div(dividends, shares, denominator_name="número de acciones")
                       if has_income else (None, INSUFFICIENT))
    price = m["precio_mercado"]
    if price is None:
        pe, pe_reason = None, "N/D: precio de mercado por acción no suministrado"
    elif eps is None:
        pe, pe_reason = None, INSUFFICIENT
    elif D(eps) <= 0:
        pe, pe_reason = None, "N/D: UPA no positiva; la razón P/U no es interpretable"
    else:
        pe, pe_reason = safe_div(D(price), eps, denominator_name="UPA")
    payout, payout_reason = (None, INSUFFICIENT)
    if eps is not None and dps is not None:
        payout, payout_reason = ((None, "N/D: UPA no positiva") if D(eps) <= 0
                                 else safe_div(dps, eps, denominator_name="UPA"))
    return {
        "year": period_year,
        "acciones": shares,
        "patrimonio_comun": equity,
        "valor_libros": book_value,
        "valor_libros_reason": book_reason,
        "valor_libros_substitution": f"{equity} / {shares}",
        "valor_libros_display": f"{_money(equity)} / {_money(shares)}",
        "upa": eps,
        "upa_reason": eps_reason,
        "dpa": dps,
        "dpa_reason": dps_reason,
        "dpa_substitution": f"{dividends} / {shares}",
        "dpa_display": (f"{_money(dividends)} / {_money(shares)}" if dps is not None else ""),
        "pago_dividendos": payout,
        "pago_dividendos_reason": payout_reason,
        "precio_mercado": price,
        "pu": pe,
        "pu_reason": pe_reason,
        "valor_nominal": None if period.par_value is None else D(period.par_value),
    }


def _book_value(data: Dataset, m, m_base, year: int, base_year: int) -> dict:
    target = _book_row(data, m, year)
    base = _book_row(data, m_base, base_year)
    return {
        # Campos del año objetivo (compatibles con la version anterior).
        **{key: target[key] for key in (
            "acciones", "patrimonio_comun", "valor_libros", "valor_libros_reason",
            "valor_libros_substitution", "valor_libros_display", "upa", "dpa", "dpa_reason",
            "dpa_substitution", "dpa_display", "precio_mercado", "pu", "pu_reason",
            "valor_nominal")},
        "valor_libros_formula": "patrimonio común / acciones en circulación",
        "upa_formula": "utilidad neta / acciones comunes",
        "dpa_formula": "dividendos decretados / acciones comunes",
        "pu_formula": "precio de mercado por acción / UPA",
        "pago_formula": "DPA / UPA (proporción de la utilidad que se reparte)",
        "precio_mercado_nota": (
            "El valor nominal no se usa como precio de mercado. Capture el precio en los "
            "parámetros del período para obtener la razón precio/utilidad."
        ),
        "comparativo": [base, target],
    }


# ------------------------------------------------------------------ 4. ventas por producto
def _product_sales(data: Dataset, year: int) -> dict:
    period = data.periods[year]
    gross_sales = data.sum_bucket(year, "ingreso_operativo")
    base = {
        "formula": "unidades × precio unitario; participación sobre el total de productos",
        "nota": (
            "La diferencia contra las ventas brutas contables se muestra siempre; no se ajusta "
            "ningún dato para cuadrarla."
        ),
        "ventas_brutas_contables": gross_sales,
    }
    if not period.products:
        return {
            **base,
            "items": [],
            "sin_datos": True,
            "total_productos": None,
            "diferencia": None,
            "conciliado": None,
            "mensaje": f"Sin datos por producto para {year}: no se calcula la conciliación.",
        }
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
            "substitution_display": f"{_money(product.quantity)} × {_money(product.unit_price)}",
        })
    for item in items:
        share, reason = safe_div(item["importe"], total, denominator_name="total de productos")
        item["participacion"] = share
        item["participacion_reason"] = reason
    difference = total - gross_sales
    return {
        **base,
        "items": items,
        "sin_datos": False,
        "total_productos": total,
        "diferencia": difference,
        "conciliado": abs(difference) <= Decimal("0.01"),
        "mensaje": None,
    }


# ------------------------------------------------------------------ 5. utilidad vs. flujo
def _wc_groups(data: Dataset, flow) -> Dict[str, object]:
    """Agrupa los ajustes de capital de trabajo y verifica que el total no cambie."""
    if flow is None:
        return {"grupos": [], "cuentas": [], "suma_cuentas": None, "suma_grupos": None,
                "cuadra": None}
    accounts = flow["working_capital"]
    groups: Dict[str, dict] = {}
    for row in accounts:
        account = data.accounts.get(row["code"])
        tags = set(account.tags) if account else set()
        key, label = next((WC_GROUPS[t] for t in ("cxc", "contra_cxc", "inventario") if t in tags),
                          (row["code"], row["name"]))
        group = groups.setdefault(key, {"grupo": key, "nombre": label, "efecto": ZERO,
                                        "cuentas": []})
        group["efecto"] += D(row["efecto"])
        group["cuentas"].append(row["secondary_name"] or row["name"])
    out = []
    for group in groups.values():
        effect = group["efecto"]
        group["sentido"] = ("libera efectivo" if effect > 0 else
                            "consume efectivo" if effect < 0 else "sin efecto")
        out.append(group)
    out.sort(key=lambda g: abs(g["efecto"]), reverse=True)
    sum_accounts = sum((D(r["efecto"]) for r in accounts), ZERO)
    sum_groups = sum((g["efecto"] for g in out), ZERO)
    return {"grupos": out, "cuentas": accounts, "suma_cuentas": sum_accounts,
            "suma_grupos": sum_groups, "cuadra": sum_accounts == sum_groups}


def _income_vs_flow(data: Dataset, m, m_base, flow, flow_base, year: int, base_year: int) -> dict:
    series = []
    groups_by_year = {}
    for label, metrics_set, flow_set in ((base_year, m_base, flow_base), (year, m, flow)):
        has_income = bool(metrics_set["datos_resultados"])
        net = D(metrics_set["utilidad_neta"]) if has_income else None
        operating = None if flow_set is None else D(flow_set["totals"]["flujo_operacion"])
        if not has_income:
            reason = f"{INSUFFICIENT}: {label} no tiene estado de resultados capturado"
        elif flow_set is None:
            reason = "N/D: no hay período anterior para construir el flujo de este año"
        else:
            reason = None
        grouping = _wc_groups(data, flow_set)
        groups_by_year[label] = grouping
        series.append({
            "year": label,
            "utilidad_neta": net,
            "flujo_operacion": operating,
            "diferencia": None if (net is None or operating is None) else operating - net,
            "reason": reason,
            "cambio_capital_trabajo": None if flow_set is None
            else flow_set["totals"]["cambio_capital_trabajo"],
            "principales_grupos": grouping["grupos"][:3],
            "verificacion_agrupamiento": {
                "suma_cuentas": grouping["suma_cuentas"],
                "suma_grupos": grouping["suma_grupos"],
                "cuadra": grouping["cuadra"],
            },
        })

    bridge = []
    if flow is not None:
        totals = flow["totals"]
        bridge = [
            {"concepto": "Utilidad neta", "valor": totals["utilidad_neta"]},
            {"concepto": "(+) Ajustes no monetarios", "valor": totals["ajustes_no_monetarios"]},
            {"concepto": "(+/−) Cambios en capital de trabajo",
             "valor": totals["cambio_capital_trabajo"]},
            {"concepto": "Flujo de operación", "valor": totals["flujo_operacion"]},
        ]
    target_accounts = groups_by_year[year]["cuentas"]
    top_accounts = sorted(target_accounts, key=lambda r: abs(D(r["efecto"])), reverse=True)[:3]

    return {
        "formula": "flujo de operación − utilidad neta",
        "series": series,
        "puente": bridge,
        "principales_grupos": {str(y): groups_by_year[y]["grupos"][:3] for y in groups_by_year},
        "desglose_por_cuenta": {str(y): groups_by_year[y]["cuentas"] for y in groups_by_year},
        "principales_ajustes_capital_trabajo": top_accounts,
        "nota": (
            "Los tres grupos de capital de trabajo de mayor magnitud, con su efecto en el flujo: "
            "los tres inventarios se agrupan y las cuentas por cobrar se presentan netas de "
            "estimación, como en el enunciado. El agrupamiento no altera el total."
        ),
    }


# ------------------------------------------------------------------ 6. Du Pont descompuesto
def _components(m, period_year: int) -> dict:
    margin, _s, margin_reason = _value("margen", m)
    turnover, _s2, turnover_reason = _value("rotacion_activos", m)
    debt, _s3, debt_reason = _value("deuda_activos", m)
    direct_roe, _s4, direct_reason = _value("roe", m)
    multiplier = None
    reason = margin_reason or turnover_reason or debt_reason
    equity_ok = not (m["patrimonio"] is not None and D(m["patrimonio"]) <= 0)
    if not equity_ok:
        reason = NON_POSITIVE_EQUITY
    elif debt is not None and D(debt) < 1:
        multiplier = Decimal(1) / (Decimal(1) - D(debt))
    elif debt is not None:
        reason = NON_POSITIVE_EQUITY
    complete = None not in (margin, turnover, multiplier)
    return {
        "year": period_year,
        "margen": margin,
        "rotacion": turnover,
        "multiplicador": multiplier,
        "roe_directo": direct_roe,
        "balance_cuadra": bool(m["balance_cuadra"]),
        "diferencia_balance": m["diferencia_balance"],
        "completo": complete,
        "reason": None if complete else (reason or direct_reason or INSUFFICIENT),
    }


def _dupont_sequence(m0, m1, base_year: int, year: int) -> dict:
    """Sustitucion secuencial: margen, rotacion y multiplicador patrimonial."""
    c0, c1 = _components(m0, base_year), _components(m1, year)
    computable = c0["completo"] and c1["completo"]

    def product(margin, turnover, multiplier):
        return D(margin) * D(turnover) * D(multiplier)

    if computable:
        r0 = product(c0["margen"], c0["rotacion"], c0["multiplicador"])
        r1 = product(c1["margen"], c0["rotacion"], c0["multiplicador"])
        r2 = product(c1["margen"], c1["rotacion"], c0["multiplicador"])
        r3 = product(c1["margen"], c1["rotacion"], c1["multiplicador"])
        effects = (r1 - r0, r2 - r1, r3 - r2)
        total_change = r3 - r0
        sum_effects = sum(effects, ZERO)
        sum_ok = abs(total_change - sum_effects) <= DUPONT_TOLERANCE
    else:
        # Sin datos completos de ambos años no se calculan pasos intermedios.
        r0 = r1 = r2 = r3 = None
        effects = (None, None, None)
        total_change = sum_effects = None
        sum_ok = None

    problems = []
    for component, roe_value in ((c0, r0), (c1, r3)):
        if not component["completo"]:
            problems.append(f"{component['year']}: {component['reason']}")
            continue
        if not component["balance_cuadra"]:
            problems.append(f"{component['year']}: el balance no cuadra (diferencia "
                            f"{D(component['diferencia_balance']):,.2f})")
        elif roe_value is not None and component["roe_directo"] is not None and \
                abs(roe_value - D(component["roe_directo"])) > DUPONT_TOLERANCE:
            problems.append(f"{component['year']}: el ROE de Du Pont no reproduce el ROE directo")
    reconciled = computable and not problems
    if reconciled:
        message = ("Conciliación válida: R0 y R3 reproducen el ROE directo (utilidad neta / "
                   "patrimonio) de cada año, con el balance cuadrado.")
    elif not computable:
        message = ("No se calcula la descomposición: " + "; ".join(problems) + ".")
    else:
        message = ("Conciliación financiera no válida: " + "; ".join(problems) + ". La suma de "
                   "los efectos sigue igualando R3 − R0 por construcción, pero R3 no debe "
                   "leerse como el ROE real del año.")

    return {
        "orden": "1) margen, 2) rotación de activos, 3) multiplicador de capital",
        "formula": "R0 = m0 × r0 × e0; R1 = m1 × r0 × e0; R2 = m1 × r1 × e0; R3 = m1 × r1 × e1",
        "componentes": {"base": c0, "objetivo": c1},
        "pasos": [
            {"paso": "R0", "descripcion": f"ROE Du Pont {base_year}", "valor": r0},
            {"paso": "R1", "descripcion": "cambia el margen", "valor": r1},
            {"paso": "R2", "descripcion": "cambia la rotación de activos", "valor": r2},
            {"paso": "R3", "descripcion": f"cambia el multiplicador = ROE Du Pont {year}",
             "valor": r3},
        ],
        "efectos": [
            {"factor": "Margen", "efecto": effects[0], "detalle": "R1 − R0"},
            {"factor": "Rotación de activos", "efecto": effects[1], "detalle": "R2 − R1"},
            {"factor": "Multiplicador de capital", "efecto": effects[2], "detalle": "R3 − R2"},
        ],
        "cambio_roe": total_change,
        "suma_efectos": sum_effects,
        "suma_cuadra": sum_ok,
        "roe_directo_base": c0["roe_directo"],
        "roe_directo_objetivo": c1["roe_directo"],
        "conciliado": bool(reconciled),
        "conciliacion_mensaje": message,
        "nota_orden": DUPONT_ORDER_NOTE,
        "nota": "Los efectos se presentan en puntos porcentuales (pp).",
    }


# ------------------------------------------------------------------ 7. politica de credito
def _credit_policy_cost(data: Dataset, year: int, m) -> dict:
    ppc, substitution, reason = _value("ppc", m)
    industry = data.periods[year].industry.get("ppc")
    industry = None if industry is None else D(industry)
    daily_credit_sales, daily_reason = safe_div(
        m["ventas_netas_credito"], m["dias"], denominator_name="días comerciales")

    value = None
    interpretation = None
    if ppc is not None and industry is not None and daily_credit_sales is not None:
        value = (D(ppc) - industry) * D(daily_credit_sales)
        if value > 0:
            interpretation = "Costo adicional por financiar a los clientes más días que la industria."
        elif value < 0:
            interpretation = ("No hay costo adicional: cobrar antes que la industria libera "
                              "efectivo por este monto.")
        else:
            interpretation = "El período de cobro iguala al de la industria."

    display = None
    if value is not None:
        display = (f"({D(ppc):,.2f} − {industry:,.2f}) días × {D(daily_credit_sales):,.2f} por "
                   f"día = {value:,.2f} (calculado con todos los decimales)")

    return {
        "formula": "(PPC real − PPC industria) × ventas diarias a crédito",
        "ppc_real": ppc,
        "ppc_industria": industry,
        "ventas_diarias_credito": daily_credit_sales,
        "substitution": None if value is None else f"({ppc} - {industry}) x {daily_credit_sales}",
        "substitution_display": display,
        "valor": value,
        "interpretacion": interpretation,
        "reason": reason or daily_reason or (
            None if industry is not None else "N/D: falta la referencia de industria del PPC"
        ),
        "ppc_substitution": substitution,
        "ppc_substitution_display": readable_substitution(substitution),
    }

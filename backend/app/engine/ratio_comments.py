"""Comentarios de interpretacion por categoria de razones (sin IA).

Cada frase se arma con los valores calculados del periodo objetivo, del periodo
base y de la industria: que ocurrio, que significa financieramente y que
partidas de los estados lo explican. Si el profesor cambia un saldo, el texto
cambia con los datos; no hay conclusiones escritas de antemano.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional

from .dataset import Dataset
from .money import D

CATEGORIES = ["Rentabilidad", "Utilización de activos", "Liquidez", "Utilización de deudas"]

# Nombre de cada razon dentro de una frase.
PROSE = {
    "margen": "el margen de utilidad neta",
    "roa": "el ROA",
    "roe": "el ROE",
    "rotacion_cxc": "la rotación de cuentas por cobrar",
    "ppc": "el período promedio de cobro",
    "rotacion_inventario": "la rotación de inventarios",
    "rotacion_fijos": "la rotación de activos fijos",
    "rotacion_activos": "la rotación de activos totales",
    "circulante": "la razón circulante",
    "rapida": "la razón rápida",
    "deuda_activos": "la razón de deudas a activos",
    "interes_ganado": "la rotación del interés ganado",
    "cobertura_fijos": "la cobertura de cargos fijos",
}

# Variaciones menores a este umbral (en fraccion) se consideran estables.
STABLE = Decimal("0.0005")


# ----------------------------------------------------------------- formato
def _num(value: Decimal, decimals: int = 2) -> str:
    return f"{D(value):,.{decimals}f}"


def _money(value) -> str:
    number = D(value)
    if number == number.to_integral_value():
        return f"{number:,.0f}"
    return f"{number:,.2f}"


def _pct(fraction) -> str:
    return f"{D(fraction) * 100:,.2f}%"


def _pp(fraction) -> str:
    number = D(fraction) * 100
    sign = "+" if number > 0 else ("−" if number < 0 else "")
    return f"{sign}{abs(number):,.2f} pp"


def _signed_pct(fraction) -> str:
    number = D(fraction) * 100
    sign = "+" if number > 0 else ("−" if number < 0 else "")
    return f"{sign}{abs(number):,.2f}%"


def _by_unit(value, unit: str) -> str:
    if unit == "porcentaje":
        return _pct(value)
    if unit == "dias":
        return f"{_num(value)} días"
    return f"{_num(value)} veces"


def _growth(new, old) -> Optional[Decimal]:
    if new is None or old is None:
        return None
    old = D(old)
    if old <= 0:
        return None
    return (D(new) - old) / old


def _verb(change: Optional[Decimal], up: str = "aumentó", down: str = "disminuyó",
          same: str = "se mantuvo") -> str:
    if change is None or abs(D(change)) < STABLE:
        return same
    return up if D(change) > 0 else down


def _strip_nd(reason: Optional[str]) -> str:
    if not reason:
        return "no calculable"
    return reason.replace("N/D — ", "").replace("N/D: ", "")


# ----------------------------------------------------------------- frases base
def _evolution(r: dict, year: int, base_year: int, base_note: bool = True) -> str:
    """'el margen ... pasó de 5.34% en 2024 a 2.24% en 2025 (industria 4.50%)'."""
    name = PROSE[r["key"]]
    unit = r["unit"]
    industry = "" if r["industry"] is None else f" (industria {_by_unit(r['industry'], unit)})"
    if r["value"] is None:
        return f"{name} de {year} no es calculable ({_strip_nd(r['reason'])})"
    if r["value_base"] is None:
        text = f"{name} fue de {_by_unit(r['value'], unit)} en {year}{industry}"
        if base_note:
            text += f" (sin dato comparable de {base_year}: {_strip_nd(r['reason_base'])})"
        return text
    if D(r["value"]) == D(r["value_base"]):
        return f"{name} se mantuvo en {_by_unit(r['value'], unit)} en {base_year} y {year}{industry}"
    return (f"{name} pasó de {_by_unit(r['value_base'], unit)} en {base_year} a "
            f"{_by_unit(r['value'], unit)} en {year}{industry}")


def _position(r: dict) -> str:
    status = r["status"]
    if status == "favorable":
        return "igual o mejor que el promedio de la industria"
    if status == "aceptable":
        return f"ligeramente por debajo de lo deseable frente a la industria (desviación {_pct(r['deviation'])})"
    if status == "desfavorable":
        return f"claramente desfavorable frente a la industria (desviación {_pct(r['deviation'])})"
    return "sin comparación posible con la industria"


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def _evolutions(items: List[dict], year: int, base_year: int) -> str:
    """Frase con la evolucion de varias razones; el motivo de un año base sin datos
    se dice una sola vez en lugar de repetirlo por cada razon."""
    missing = [r for r in items if r["value"] is not None and r["value_base"] is None]
    reasons = {_strip_nd(r["reason_base"]) for r in missing}
    shared = len(missing) > 1 and len(reasons) == 1
    text = _cap(_join([_evolution(r, year, base_year, base_note=not shared) for r in items]))
    if shared:
        text += f"; no hay datos comparables de {base_year} ({reasons.pop()})"
    return text + "."


def _join(items: List[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " y " + items[-1]


def _account_changes(data: Dataset, year: int, base_year: int, *buckets: str):
    """[(nombre, cambio)] por cuenta entre ambos periodos, mayor aumento primero."""
    current = {a.code: (a.display_name, amount) for a, amount in data.by_bucket(year, *buckets)}
    previous = {a.code: (a.display_name, amount) for a, amount in data.by_bucket(base_year, *buckets)}
    changes = []
    for code in set(current) | set(previous):
        name = (current.get(code) or previous.get(code))[0]
        new = current.get(code, (name, Decimal(0)))[1]
        old = previous.get(code, (name, Decimal(0)))[1]
        delta = D(new) - D(old)
        if delta != 0:
            changes.append((name, delta))
    changes.sort(key=lambda item: item[1], reverse=True)
    return changes


def _top_increases(changes, limit: int = 2) -> str:
    increases = [f"{name} con +{_money(delta)}" for name, delta in changes if delta > 0][:limit]
    return _join(increases)


# ----------------------------------------------------------------- categorias
def _profitability(r, t, b, year, base_year, has_base) -> List[str]:
    margin, roa, roe = r["margen"], r["roa"], r["roe"]
    points = [_evolutions([margin, roa, roe], year, base_year)]

    if margin["value"] is not None:
        cents = D(margin["value"]) * 100
        if cents >= 0:
            text = (f"En {year} la empresa retuvo {_num(cents)} centavos de utilidad neta por "
                    "cada dólar de ventas netas")
        else:
            text = (f"En {year} la empresa perdió {_num(abs(cents))} centavos por cada dólar de "
                    "ventas netas")
        if margin["value_base"] is not None:
            text += f", frente a {_num(D(margin['value_base']) * 100)} en {base_year}"
        if margin["industry"] is not None:
            text += f"; el promedio de la industria es {_num(D(margin['industry']) * 100)}"
        points.append(text + f". Su posición es {_position(margin)}.")

    # Causas: el margen neto se descompone exactamente en partidas sobre ventas.
    if (has_base and margin["value"] is not None and margin["value_base"] is not None
            and D(t["ventas_netas"]) > 0 and D(b["ventas_netas"]) > 0):
        items = [
            ("el costo de ventas", "costo_ventas", -1),
            ("los gastos de operación", "gastos_operativos", -1),
            ("los gastos por intereses", "intereses", -1),
            ("las pérdidas y otros gastos no operativos", "otros_no_operativos", -1),
            ("los ingresos financieros", "ingresos_no_operativos", 1),
            ("el ISR", "isr", -1),
        ]
        change = D(margin["value"]) - D(margin["value_base"])
        effects = []
        for label, key, sign in items:
            share_t = D(t[key]) / D(t["ventas_netas"])
            share_b = D(b[key]) / D(b["ventas_netas"])
            effect = sign * (share_t - share_b)
            effects.append((label, share_b, share_t, effect))
        if abs(change) < STABLE:
            points.append("El margen neto prácticamente no cambió: las variaciones de costos y "
                          "gastos sobre ventas se compensaron entre sí.")
        else:
            same_sign = [e for e in effects if (e[3] < 0) == (change < 0) and abs(e[3]) >= STABLE / 10]
            same_sign.sort(key=lambda e: abs(e[3]), reverse=True)
            detail = [f"{label} (de {_pct(sb)} a {_pct(st)} de las ventas, {_pp(eff)} en el margen)"
                      for label, sb, st, eff in same_sign[:3]]
            verb = "bajó" if change < 0 else "subió"
            sentence = f"El margen neto {verb} {_pp(change).lstrip('+−')}"
            if detail:
                sentence += ("; las partidas que más lo explican, medidas como porcentaje de las "
                             "ventas netas, son " + _join(detail))
            points.append(sentence + ".")
        sales_growth = _growth(t["ventas_netas"], b["ventas_netas"])
        cost_growth = _growth(t["costo_ventas"], b["costo_ventas"])
        if sales_growth is not None and cost_growth is not None:
            comparison = ("más rápido que" if cost_growth > sales_growth + STABLE else
                          "más lento que" if cost_growth < sales_growth - STABLE else
                          "al mismo ritmo que")
            points.append(
                f"Las ventas netas variaron {_signed_pct(sales_growth)} y el costo de ventas "
                f"{_signed_pct(cost_growth)}: el costo creció {comparison} las ventas, por lo que "
                f"la utilidad bruta pasó de {_pct(D(b['utilidad_bruta']) / D(b['ventas_netas']))} "
                f"a {_pct(D(t['utilidad_bruta']) / D(t['ventas_netas']))} de las ventas."
            )

    # ROA = margen x rotacion: cual componente domina.
    turnover = r["rotacion_activos"]
    if (has_base and None not in (margin["value"], margin["value_base"], turnover["value"],
                                  turnover["value_base"], roa["value"], roa["value_base"])
            and D(margin["value_base"]) != 0 and D(turnover["value_base"]) != 0):
        rel_margin = (D(margin["value"]) - D(margin["value_base"])) / abs(D(margin["value_base"]))
        rel_turnover = (D(turnover["value"]) - D(turnover["value_base"])) / D(turnover["value_base"])
        driver = "el margen" if abs(rel_margin) >= abs(rel_turnover) else "la rotación de activos"
        points.append(
            f"Como ROA = margen × rotación de activos, el ROA {_verb(D(roa['value']) - D(roa['value_base']), 'subió', 'bajó')} "
            f"principalmente por {driver} (margen {_signed_pct(rel_margin)} y rotación "
            f"{_signed_pct(rel_turnover)} en términos relativos)."
        )

    # ROE frente a ROA: apalancamiento.
    if roe["value"] is None and roe["reason"] and "patrimonio" in roe["reason"]:
        points.append(
            f"El ROE de {year} no es interpretable porque el patrimonio es "
            f"{_money(t['patrimonio'])}: con capital contable no positivo el cociente pierde "
            "sentido económico y no se clasifica como favorable."
        )
    elif roe["value"] is not None and D(t["patrimonio"]) > 0 and D(t["activos_totales"]) > 0:
        multiplier = D(t["activos_totales"]) / D(t["patrimonio"])
        text = (f"El multiplicador de capital (activos / patrimonio) es {_num(multiplier)} en {year}")
        if has_base and b["patrimonio"] is not None and D(b["patrimonio"]) > 0:
            previous = D(b["activos_totales"]) / D(b["patrimonio"])
            text += f" frente a {_num(previous)} en {base_year}"
            if multiplier > previous + STABLE:
                text += ("; un mayor apalancamiento separa más el ROE del ROA y amplifica tanto "
                         "las ganancias como las pérdidas de los accionistas")
            elif multiplier < previous - STABLE:
                text += "; un menor apalancamiento acerca el ROE al ROA y reduce el riesgo financiero"
        points.append(text + ".")
    if D(t["utilidad_neta"]) < 0:
        negatives = "el margen y el ROA son negativos" if roe["value"] is None else             "las tres razones de rentabilidad son negativas"
        points.append(f"La utilidad neta de {year} es negativa ({_money(t['utilidad_neta'])}), por "
                      f"lo que {negatives}.")
    return points


def _asset_use(r, t, b, year, base_year, has_base) -> List[str]:
    ppc, cxc = r["ppc"], r["rotacion_cxc"]
    points = [_evolutions([ppc, cxc], year, base_year)]

    if ppc["value"] is not None and ppc["industry"] is not None and D(t["dias"]) > 0:
        daily = D(t["ventas_netas_credito"]) / D(t["dias"])
        gap = D(ppc["value"]) - D(ppc["industry"])
        if gap > 0:
            points.append(
                f"La empresa tarda {_num(gap)} días más que la industria en cobrar; con ventas "
                f"diarias a crédito de {_money(daily.quantize(Decimal('0.01')))}, eso equivale a "
                f"unos {_money((gap * daily).quantize(Decimal('0.01')))} adicionales inmovilizados "
                "en cuentas por cobrar."
            )
        else:
            points.append(f"La empresa cobra {_num(abs(gap))} días antes que la industria, lo que "
                          "libera efectivo para la operación.")

    sales_growth = _growth(t["ventas_netas"], b["ventas_netas"]) if has_base else None
    if sales_growth is not None:
        cxc_growth = _growth(t["cxc_netas"], b["cxc_netas"])
        if cxc_growth is not None:
            if cxc_growth > sales_growth + Decimal("0.01"):
                meaning = ("la cartera crece más rápido que las ventas, señal de una política de "
                           "crédito más flexible o de una cobranza más lenta")
            elif cxc_growth < sales_growth - Decimal("0.01"):
                meaning = "la cartera crece menos que las ventas, señal de una cobranza más eficiente"
            else:
                meaning = "la cartera crece en proporción a las ventas"
            points.append(f"Las cuentas por cobrar netas variaron {_signed_pct(cxc_growth)} frente a "
                          f"{_signed_pct(sales_growth)} de las ventas netas: {meaning}.")

    inventory = r["rotacion_inventario"]
    text = _cap(_evolution(inventory, year, base_year))
    inventory_growth = _growth(t["inventarios"], b["inventarios"]) if has_base else None
    if sales_growth is not None and inventory_growth is not None:
        if inventory_growth > sales_growth + Decimal("0.01"):
            text += (f"; los inventarios variaron {_signed_pct(inventory_growth)} contra "
                     f"{_signed_pct(sales_growth)} de las ventas, así que hay más mercancía "
                     "inmovilizada por cada dólar vendido")
        elif inventory_growth < sales_growth - Decimal("0.01"):
            text += (f"; los inventarios variaron {_signed_pct(inventory_growth)} contra "
                     f"{_signed_pct(sales_growth)} de las ventas, lo que indica una mejor gestión "
                     "de existencias")
    points.append(text + ".")

    fixed, total = r["rotacion_fijos"], r["rotacion_activos"]
    text = _evolutions([fixed, total], year, base_year)[:-1]
    fixed_growth = _growth(t["activos_fijos_netos"], b["activos_fijos_netos"]) if has_base else None
    if sales_growth is not None and fixed_growth is not None:
        if fixed_growth > sales_growth + Decimal("0.01"):
            text += (f"; los activos fijos netos variaron {_signed_pct(fixed_growth)} frente a "
                     f"{_signed_pct(sales_growth)} de las ventas: la inversión reciente todavía "
                     "no genera ventas proporcionales")
        elif fixed_growth < sales_growth - Decimal("0.01"):
            text += (f"; las ventas ({_signed_pct(sales_growth)}) crecieron más que los activos "
                     f"fijos netos ({_signed_pct(fixed_growth)}): la capacidad instalada se "
                     "aprovecha mejor")
    points.append(text + ".")

    items = [ppc, cxc, inventory, fixed, total]
    meets = sum(1 for item in items if item["status"] == "favorable")
    computable = sum(1 for item in items if item["status"] != "no_calculable")
    if computable:
        points.append(f"En conjunto, {meets} de {computable} razones de actividad igualan o "
                      "superan a la industria: "
                      + ("la empresa usa sus activos con una eficiencia similar o mejor que el "
                         "sector." if meets == computable else
                         "la eficiencia en el uso de los activos es inferior a la del sector "
                         "en los indicadores señalados."))
    return points


def _liquidity(r, t, b, data, year, base_year, has_base) -> List[str]:
    current, quick = r["circulante"], r["rapida"]
    points = [_evolutions([current, quick], year, base_year)]

    if current["value"] is not None and quick["value"] is not None:
        text = (f"Por cada dólar de pasivo circulante la empresa dispone de "
                f"{_num(current['value'])} dólares de activos circulantes y de "
                f"{_num(quick['value'])} sin contar inventarios. ")
        if D(quick["value"]) < 1:
            text += ("Como la prueba ácida es menor que 1, sin vender inventario no alcanza a "
                     "cubrir sus obligaciones de corto plazo.")
        else:
            text += ("Puede cubrir sus obligaciones de corto plazo sin depender de la venta de "
                     "inventarios.")
        if D(t["activos_corrientes"]) > 0:
            text += (f" Los inventarios representan {_pct(D(t['inventarios']) / D(t['activos_corrientes']))} "
                     "de los activos circulantes.")
        points.append(text)

    if has_base and b["datos_balance"]:
        ac_growth = _growth(t["activos_corrientes"], b["activos_corrientes"])
        pc_growth = _growth(t["pasivos_corrientes"], b["pasivos_corrientes"])
        if ac_growth is not None and pc_growth is not None:
            text = (f"Los pasivos circulantes variaron {_signed_pct(pc_growth)} y los activos "
                    f"circulantes {_signed_pct(ac_growth)}")
            if pc_growth > ac_growth + STABLE:
                text += ", por eso la capacidad de pago de corto plazo se debilitó"
            elif pc_growth < ac_growth - STABLE:
                text += ", por eso la capacidad de pago de corto plazo se fortaleció"
            increases = _top_increases(_account_changes(data, year, base_year, "pasivo_corriente"))
            if increases:
                text += f". Los mayores aumentos de pasivo circulante fueron {increases}"
            cash_change = D(t["caja"]) - D(b["caja"])
            if cash_change != 0:
                text += (f". Caja y bancos {_verb(cash_change)} {_money(abs(cash_change))}")
            points.append(text + ".")
    return points


def _debt(r, t, b, data, year, base_year, has_base) -> List[str]:
    debt = r["deuda_activos"]
    points = [_cap(_evolution(debt, year, base_year)) + "."]
    if debt["value"] is not None:
        text = f"El {_pct(debt['value'])} de los activos se financia con recursos de terceros"
        if debt["industry"] is not None:
            if D(debt["value"]) > D(debt["industry"]):
                text += (f", por encima del {_pct(debt['industry'])} de la industria: la empresa "
                         "asume un riesgo financiero mayor que el promedio")
            else:
                text += (f", igual o por debajo del {_pct(debt['industry'])} de la industria: su "
                         "riesgo financiero es igual o menor que el promedio")
        points.append(text + ".")

    if has_base and b["datos_balance"]:
        liabilities_growth = _growth(t["pasivos_totales"], b["pasivos_totales"])
        assets_growth = _growth(t["activos_totales"], b["activos_totales"])
        if liabilities_growth is not None and assets_growth is not None:
            text = (f"Los pasivos totales variaron {_signed_pct(liabilities_growth)} frente a "
                    f"{_signed_pct(assets_growth)} de los activos totales")
            increases = _top_increases(
                _account_changes(data, year, base_year, "pasivo_corriente", "pasivo_largo"))
            if increases:
                text += f"; los mayores aumentos de deuda fueron {increases}"
            points.append(text + ".")

    interest = r["interes_ganado"]
    text = _cap(_evolution(interest, year, base_year))
    if interest["value"] is not None:
        value = D(interest["value"])
        if value > 1:
            text += (f". La UAII cubre {_num(value)} veces los intereses: podría caer "
                     f"{_pct(1 - 1 / value)} antes de no alcanzar para pagarlos")
        else:
            text += ". La UAII no alcanza para cubrir los gastos por intereses"
        if has_base:
            uaii_growth = _growth(t["uaii"], b["uaii"])
            interest_growth = _growth(t["intereses"], b["intereses"])
            if uaii_growth is not None and interest_growth is not None:
                text += (f". La UAII varió {_signed_pct(uaii_growth)} mientras los intereses "
                         f"variaron {_signed_pct(interest_growth)}")
    elif interest["reason"] and "intereses = 0" in interest["reason"]:
        text = (f"En {year} no hay gastos por intereses, así que la rotación del interés ganado no "
                "es calculable: no existe carga de intereses que cubrir")
    points.append(text + ".")

    coverage = r["cobertura_fijos"]
    text = _cap(_evolution(coverage, year, base_year))
    if coverage["value"] is not None:
        fixed_charges = D(t["intereses"]) + D(t["arrendamientos"])
        text += (f". Los cargos fijos (intereses + arrendamientos) suman {_money(fixed_charges)} en "
                 f"{year} y se cubren {_num(coverage['value'])} veces")
        if D(coverage["value"]) < 1:
            text += ": la utilidad antes de cargos fijos no alcanza para pagarlos"
        text += f"; su posición es {_position(coverage)}"
    points.append(text + ".")
    return points


def build_comments(ratios: list, target: Dict, base: Dict, data: Dataset, year: int,
                   base_year: int, provisional: bool) -> list:
    by_key = {r["key"]: r for r in ratios}
    has_base = bool(base.get("datos_resultados")) and bool(base.get("datos_balance"))
    builders = {
        "Rentabilidad": lambda: _profitability(by_key, target, base, year, base_year, has_base),
        "Utilización de activos": lambda: _asset_use(by_key, target, base, year, base_year, has_base),
        "Liquidez": lambda: _liquidity(by_key, target, base, data, year, base_year,
                                       bool(base.get("datos_balance"))),
        "Utilización de deudas": lambda: _debt(by_key, target, base, data, year, base_year,
                                               bool(base.get("datos_balance"))),
    }
    comments = []
    for category in CATEGORIES:
        points = builders[category]()
        if provisional:
            points.insert(0, "Resultados provisionales: el balance o alguna conciliación no "
                             "cuadra, así que estas cifras deben leerse con cautela.")
        comments.append({"category": category, "puntos": points, "text": " ".join(points)})
    return comments

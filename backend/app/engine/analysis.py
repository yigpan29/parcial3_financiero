"""RF-08 - Modulo 6: analisis horizontal y vertical.

Horizontal: variacion absoluta = periodo objetivo - periodo base; variacion
relativa = variacion absoluta / |base| x 100. El signo de la relativa siempre
coincide con el de la absoluta, tambien cuando la base es negativa (por ejemplo
las contracuentas, que se presentan en negativo). Con base cero la relativa es
N/D por division entre cero y la absoluta queda visible.

Vertical: cada partida sobre ventas netas (resultados) o sobre activos totales
(balance), x 100, en ambos periodos. La UPA no se expresa como porcentaje de
ventas (N/A).

Emparejamiento: las partidas se comparan por identidad contable, no por como
cada tipo de periodo arma sus lineas. Las utilidades retenidas de un periodo
cerrado (saldo final de la cuenta) y las de una balanza antes del cierre
(saldo inicial + utilidad neta - dividendos) se presentan con la misma
estructura y se comparan saldo final contra saldo final.

Datos faltantes: si un periodo no tiene estado de resultados (2023 solo trae
balance), sus partidas de resultados quedan "N/D — datos insuficientes" en vez
de cero.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional

from .balance import compute_balance, dividends_declared, retained_final
from .dataset import BALANCE_BUCKETS, INCOME_BUCKETS, Dataset, sort_key
from .income import compute_income
from .money import D, ZERO, safe_div

INSUFFICIENT = "N/D — datos insuficientes"
UPA_NOT_APPLICABLE = (
    "N/A — la UPA se expresa en dólares por acción; no tiene sentido como porcentaje de las "
    "ventas netas"
)

LEGEND = {
    "horizontal": (
        "Variación absoluta = año objetivo − año base. Variación % = variación absoluta ÷ "
        "|año base| × 100."
    ),
    "vertical": (
        "Vertical: cada partida del estado de resultados como % de las ventas netas y cada "
        "partida del balance como % del activo total, en ambos años."
    ),
    "base_cero": "Base cero: la variación % es N/D por división entre cero; la absoluta se muestra.",
    "base_negativa": (
        "Base negativa: la variación % se calcula sobre el valor absoluto de la base, así que "
        "su signo siempre coincide con el de la variación absoluta."
    ),
    "contracuentas": (
        "Contracuentas (estimación de incobrables, depreciación y amortización acumuladas): se "
        "presentan en negativo porque restan al activo. Una variación negativa significa que "
        "la deducción creció; la nota de cada fila indica cuánto aumentó o disminuyó el saldo "
        "que se resta."
    ),
    "colores": (
        "Colores: en el estado de resultados, verde si la variación favorece la utilidad "
        "(más ingresos o menos costos y gastos) y rojo si la perjudica. En el balance la "
        "variación no se califica como buena o mala por sí sola y se muestra sin color."
    ),
    "datos_faltantes": (
        "Si un año no tiene estado de resultados capturado, sus partidas se muestran como "
        "N/D — datos insuficientes, no como cero."
    ),
    "upa": "La UPA no se presenta en el análisis vertical (N/A): está en dólares por acción.",
    "signos": "Los importes conservan el signo de presentación: las contracuentas aparecen en negativo.",
}

# Etiquetas del estado de resultados con tildes para este modulo.
LABEL_FIXES = {
    "gastos_operativos": "Total gastos de operación",
    "otros_no_operativos": "Otras pérdidas y gastos no operativos",
    "upa": "Utilidad por acción (UPA)",
}

# Direccion favorable de las partidas de resultados.
FAVORABLE_UP_KEYS = {"ventas_brutas", "ventas_netas", "utilidad_bruta", "uaii", "uai",
                     "utilidad_neta", "upa", "ingresos_no_operativos"}
FAVORABLE_DOWN_KEYS = {"devoluciones", "costo_ventas", "gastos_operativos", "intereses",
                       "otros_no_operativos", "isr"}
FAVORABLE_UP_BUCKETS = {"ingreso_operativo", "ingreso_no_operativo"}
FAVORABLE_DOWN_BUCKETS = {"contra_ingreso", "costo_ventas", "gasto_operativo",
                          "gasto_no_operativo", "isr"}

CONTRA_TAGS = {"contra_cxc", "depreciacion_acumulada", "amortizacion_acumulada"}

# Orden contable de las cuentas dentro de cada seccion del balance, por etiqueta
# financiera (no por codigo, que depende del catalogo). Las cuentas sin
# etiqueta conocida van al final de su seccion, por codigo.
BALANCE_ORDER = {
    "activo_corriente": ["caja", "valores_negociables", "cxc", "contra_cxc", "inventario",
                         "anticipos"],
    "activo_fijo": ["activo_fijo_bruto", "depreciacion_acumulada"],
    "otros_activos": ["intangibles_brutos", "amortizacion_acumulada", "inversion_largo"],
    "pasivo_corriente": ["proveedores", "deuda", "acumulados", "isr_por_pagar",
                         "dividendos_por_pagar"],
    "pasivo_largo": ["deuda"],
    "patrimonio": ["capital_comun", "capital_adicional"],
}

RETAINED_PARTS = ("ret_inicial", "ret_utilidad", "ret_dividendos")


def _has_rows(data: Dataset, year: int, buckets) -> bool:
    wanted = set(buckets)
    return any((account.report_bucket or "") in wanted for account, _b in data.rows(year))


def _accent(reason: Optional[str]) -> Optional[str]:
    if not reason:
        return reason
    return reason.replace("division", "división").replace("periodo", "período")


def _horizontal(target: Optional[Decimal], base: Optional[Decimal]):
    """(absoluta, relativa, motivo_nd).

    Una cuenta que falta en uno de los dos periodos cuenta como saldo cero en ese
    periodo (la fila se marca "solo en"). La relativa se mide sobre |base|.
    """
    if target is None and base is None:
        return None, None, "N/D: sin datos en ninguno de los dos períodos"
    t = ZERO if target is None else D(target)
    b = ZERO if base is None else D(base)
    absolute = t - b
    if b == 0:
        return absolute, None, "N/D: división entre cero (base = 0)"
    return absolute, absolute / abs(b), None


def _vertical(amount: Optional[Decimal], denominator: Optional[Decimal], name: str):
    if amount is None:
        return None, "N/D: sin importe en el período"
    value, reason = safe_div(D(amount), denominator, denominator_name=name)
    return value, _accent(reason)


def _money(value) -> str:
    number = D(value)
    if number == number.to_integral_value():
        return f"{number:,.0f}"
    return f"{number:,.2f}"


# ------------------------------------------------------------------ utilidades retenidas
def _retained_rows(data: Dataset, year: int, lines: List[dict], has_income: bool) -> List[dict]:
    """Utilidades retenidas con la misma estructura en cualquier tipo de periodo.

    Devuelve: saldo al inicio, (+) utilidad neta, (-) dividendos y saldo al cierre.
    El saldo al cierre es la partida comparable entre años.
    """
    period = data.periods[year]
    retained_accounts = [a for a, _b in data.rows(year) if a.has_tag("retenidas")]
    by_key = {line["key"]: line for line in lines}

    if period.is_trial_balance:
        opening = sum((D(l["amount"]) for l in lines if l["key"].startswith("retenidas_ini:")),
                      ZERO)
        net = by_key.get("utilidad_neta_cierre", {}).get("amount")
        dividends = by_key.get("dividendos_cierre", {}).get("amount")
        closing = by_key.get("retenidas_cierre", {}).get("amount")
    else:
        closing = sum((D(l["amount"]) for l in lines if l["key"].startswith("retenidas:")), ZERO)
        previous = [y for y in data.periods if y < year]
        opening = net = dividends = None
        if has_income:
            net = compute_income(data, year)["totals"]["utilidad_neta"]
            amount, source = dividends_declared(data, year)
            dividends = None if source == "sin dato" else amount
            if previous:
                opening = retained_final(data, max(previous))

    catalog = ", ".join(f"{a.display_name} ({a.code})" for a in retained_accounts)
    code = retained_accounts[0].code if retained_accounts else None
    return [
        {"key": "ret_inicial", "label": "Utilidades retenidas al inicio del ejercicio",
         "amount": opening, "kind": "info", "level": 2, "account_code": None,
         "sources": [], "secondary_label": None},
        {"key": "ret_utilidad", "label": "(+) Utilidad neta del ejercicio", "amount": net,
         "kind": "info", "level": 2, "account_code": None, "sources": [],
         "secondary_label": None},
        {"key": "ret_dividendos", "label": "(−) Dividendos decretados", "amount": dividends,
         "kind": "info", "level": 2, "account_code": None, "sources": [],
         "secondary_label": None},
        {"key": "retenidas_cierre", "label": "Utilidades retenidas al cierre", "amount": closing,
         "kind": "detalle", "level": 1, "account_code": code,
         "sources": [a.code for a in retained_accounts], "secondary_label": None,
         "catalog_label": f"Cuenta del catálogo: {catalog}" if catalog else None},
    ]


def _canonical_balance_lines(data: Dataset, year: int, lines: List[dict],
                             has_income: bool) -> List[dict]:
    """Reemplaza las lineas de utilidades retenidas por la estructura comun."""
    retained = _retained_rows(data, year, lines, has_income)
    out = []
    for line in lines:
        key = line["key"]
        if (key.startswith("retenidas:") or key.startswith("retenidas_ini:")
                or key in ("utilidad_neta_cierre", "dividendos_cierre", "retenidas_cierre")):
            continue
        if key == "patrimonio":
            out.extend(retained)
        out.append(line)
    return out


# ------------------------------------------------------------------ armado de filas
def _redundant_subtotals(target_lines: List[dict], base_lines: List[dict]) -> set:
    """Subtotales que solo repiten una unica cuenta ya mostrada (en ambos años).

    Si se agrega una segunda cuenta al grupo, el subtotal vuelve a mostrarse.
    """
    def detail_codes(lines):
        return {l.get("account_code") for l in lines if l["kind"] == "detalle"}

    base_by_key = {l["key"]: l for l in base_lines}
    target_codes, base_codes = detail_codes(target_lines), detail_codes(base_lines)
    redundant = set()
    for line in target_lines:
        if line["kind"] != "subtotal" or len(line.get("sources") or []) != 1:
            continue
        code = line["sources"][0]
        if code not in target_codes:
            continue
        base_line = base_by_key.get(line["key"])
        if base_line is not None:
            base_sources = base_line.get("sources") or []
            if len(base_sources) > 1 or (base_sources and base_sources[0] != code):
                continue
            if base_sources and code not in base_codes:
                continue
        redundant.add(line["key"])
    return redundant


def _merged_order(target_lines: List[dict], base_lines: List[dict]) -> List[tuple]:
    """Pares (linea_objetivo, linea_base) en orden de presentacion.

    Las partidas que solo existen en el año base se insertan dentro de su
    seccion (antes del subtotal que las sigue en el año base), no al final.
    """
    target_keys = {l["key"] for l in target_lines}
    base_by_key = {l["key"]: l for l in base_lines}
    pending: Dict[str, List[dict]] = {}
    orphan: List[dict] = []
    for index, line in enumerate(base_lines):
        if line["key"] in target_keys or line["kind"] == "grupo":
            continue
        anchor = next((l["key"] for l in base_lines[index + 1:]
                       if l["kind"] != "detalle" and l["key"] in target_keys), None)
        if anchor is None:
            orphan.append(line)
        else:
            pending.setdefault(anchor, []).append(line)

    pairs = []
    for line in target_lines:
        for base_only in pending.get(line["key"], []):
            pairs.append((None, base_only))
        pairs.append((line, base_by_key.get(line["key"])))
    pairs.extend((None, line) for line in orphan)
    return pairs


def _income_direction(data: Dataset, key: str, account_code: Optional[str]) -> Optional[str]:
    if key in FAVORABLE_UP_KEYS:
        return "mayor"
    if key in FAVORABLE_DOWN_KEYS:
        return "menor"
    account = data.accounts.get(account_code) if account_code else None
    bucket = (account.report_bucket or "") if account else ""
    if bucket in FAVORABLE_UP_BUCKETS:
        return "mayor"
    if bucket in FAVORABLE_DOWN_BUCKETS:
        return "menor"
    return None


def _tone(absolute, direction: Optional[str]) -> str:
    if absolute is None or direction is None or D(absolute) == 0:
        return "neutral"
    favorable = D(absolute) > 0 if direction == "mayor" else D(absolute) < 0
    return "favorable" if favorable else "desfavorable"


def _contra_note(data: Dataset, line: dict, target, base) -> Optional[str]:
    account = data.accounts.get(line.get("account_code") or "")
    if account is None or not (CONTRA_TAGS & set(account.tags)) or target is None or base is None:
        return None
    old, new = abs(D(base)), abs(D(target))
    if old == 0:
        return None
    change = (new - old) / old * 100
    verb = "aumentó" if new > old else "disminuyó" if new < old else "no cambió"
    return (f"Contracuenta: el saldo que resta al activo {verb} de {_money(old)} a "
            f"{_money(new)} ({'+' if change > 0 else ''}{change:,.2f}%).")


def _combine(data: Dataset, target_lines, base_lines, denominator_target, denominator_base,
             denominator_name, *, statement: str, base_available: bool = True,
             base_missing_reason: Optional[str] = None):
    redundant = _redundant_subtotals(target_lines, base_lines)
    rows = []
    for line, base_line in _merged_order(target_lines, base_lines):
        source = line or base_line
        key = source["key"]
        if key in redundant:
            continue
        if source["kind"] == "grupo":
            rows.append({"key": key, "label": source["label"], "secondary_label": None,
                         "kind": "grupo", "level": source["level"], "account_code": None})
            continue

        target_amount = None if line is None else line["amount"]
        if base_available:
            base_amount = None if base_line is None else base_line["amount"]
        else:
            base_amount = None

        # Componentes informativos (saldo inicial, utilidad, dividendos) sin dato en
        # alguno de los años: N/D, nunca cero.
        info_missing = source["kind"] == "info" and (target_amount is None or base_amount is None)
        if not base_available:
            absolute = relative = None
            reason = base_missing_reason or INSUFFICIENT
        elif info_missing:
            absolute = relative = None
            reason = INSUFFICIENT
        else:
            absolute, relative, reason = _horizontal(target_amount, base_amount)

        vertical_target, vertical_reason = _vertical(
            target_amount, denominator_target, denominator_name)
        if base_available:
            vertical_base, vertical_base_reason = _vertical(
                base_amount, denominator_base, denominator_name)
        else:
            vertical_base, vertical_base_reason = None, base_missing_reason or INSUFFICIENT
        vertical_applies = key != "upa"
        if not vertical_applies:
            vertical_target = vertical_base = None
            vertical_reason = vertical_base_reason = UPA_NOT_APPLICABLE

        solo_en = None
        if base_available and source["kind"] in ("detalle", "subtotal", "total"):
            if base_line is None:
                solo_en = "objetivo"
            elif line is None:
                solo_en = "base"

        direction = _income_direction(data, key, source.get("account_code")) \
            if statement == "resultados" else None
        rows.append({
            "key": key,
            "label": LABEL_FIXES.get(key, source["label"]),
            "secondary_label": source.get("secondary_label"),
            "catalog_label": source.get("catalog_label"),
            "kind": source["kind"],
            "level": source["level"],
            "account_code": source.get("account_code"),
            "amount_target": target_amount,
            "amount_base": base_amount,
            "variacion_absoluta": absolute,
            "variacion_relativa": relative,
            "variacion_reason": reason,
            "variacion_nota": _contra_note(data, source, target_amount, base_amount)
            if statement == "balance" else None,
            "vertical_target": vertical_target,
            "vertical_base": vertical_base,
            "vertical_reason": vertical_reason or vertical_base_reason,
            "vertical_aplica": vertical_applies,
            "direccion_favorable": direction,
            "tono": _tone(absolute, direction),
            "solo_en": solo_en,
        })
    return rows


def _order_balance(rows: List[dict], data: Dataset) -> List[dict]:
    """Ordena las cuentas de cada seccion del balance por estructura contable."""
    def rank(row):
        section = row["key"].split(":", 1)[0]
        order = BALANCE_ORDER.get(section, [])
        account = data.accounts.get(row.get("account_code") or "")
        tags = set(account.tags) if account else set()
        position = next((i for i, tag in enumerate(order) if tag in tags), len(order))
        return (position, sort_key(row.get("account_code") or ""))

    out: List[dict] = []
    run: List[dict] = []
    for row in rows:
        if row["kind"] == "detalle" and ":" in row["key"]:
            run.append(row)
            continue
        out.extend(sorted(run, key=rank))
        run = []
        out.append(row)
    out.extend(sorted(run, key=rank))
    return out


def compute_analysis(data: Dataset, year: int, base_year: int) -> dict:
    has_income = {y: _has_rows(data, y, INCOME_BUCKETS) for y in (year, base_year)}
    has_balance = {y: _has_rows(data, y, BALANCE_BUCKETS) for y in (year, base_year)}

    income_target = compute_income(data, year)
    income_base = compute_income(data, base_year)
    balance_target = compute_balance(data, year, base_year)
    balance_base = compute_balance(data, base_year)

    income_missing = (f"N/D — datos insuficientes: {base_year} no tiene estado de resultados "
                      "capturado")
    balance_missing = f"N/D — datos insuficientes: {base_year} no tiene balance capturado"

    income_rows = _combine(
        data, income_target["lines"], income_base["lines"],
        income_target["totals"]["ventas_netas"], income_base["totals"]["ventas_netas"],
        "ventas netas", statement="resultados",
        base_available=has_income[base_year], base_missing_reason=income_missing,
    )
    balance_rows = _order_balance(_combine(
        data,
        _canonical_balance_lines(data, year, balance_target["lines"], has_income[year]),
        _canonical_balance_lines(data, base_year, balance_base["lines"], has_income[base_year]),
        balance_target["totals"]["activos_totales"], balance_base["totals"]["activos_totales"],
        "activos totales", statement="balance",
        base_available=has_balance[base_year], base_missing_reason=balance_missing,
    ), data)

    # Variaciones reales: cuentas presentes y con datos en ambos años.
    candidates = [
        r for r in income_rows + balance_rows
        if r["kind"] == "detalle" and r["solo_en"] is None
        and r["amount_base"] is not None and r["amount_target"] is not None
        and r["variacion_absoluta"] is not None and D(r["variacion_absoluta"]) != 0
    ]
    top_changes = sorted(candidates, key=lambda r: abs(D(r["variacion_absoluta"])),
                         reverse=True)[:8]

    def base_value(value, available):
        return value if available else None

    charts = {
        "ventas_utilidad": [
            {
                "year": base_year,
                "ventas_netas": base_value(income_base["totals"]["ventas_netas"],
                                           has_income[base_year]),
                "utilidad_bruta": base_value(income_base["totals"]["utilidad_bruta"],
                                             has_income[base_year]),
                "utilidad_neta": base_value(income_base["totals"]["utilidad_neta"],
                                            has_income[base_year]),
                "disponible": has_income[base_year],
            },
            {
                "year": year,
                "ventas_netas": income_target["totals"]["ventas_netas"],
                "utilidad_bruta": income_target["totals"]["utilidad_bruta"],
                "utilidad_neta": income_target["totals"]["utilidad_neta"],
                "disponible": has_income[year],
            },
        ],
        "composicion": [
            {
                "label": label,
                "base": base_value(balance_base["totals"][key], has_balance[base_year]),
                "target": balance_target["totals"][key],
            }
            for label, key in (("Pasivos circulantes", "pasivos_corrientes"),
                               ("Pasivos a largo plazo", "pasivos_largo_plazo"),
                               ("Capital contable", "patrimonio"))
        ],
        "variaciones_relevantes": [
            {
                "label": r["secondary_label"] or r["label"],
                "catalog_label": r["label"] if r["secondary_label"] else r.get("catalog_label"),
                "value": r["variacion_absoluta"],
                "tono": r["tono"],
                "estado": "Resultados" if r in income_rows else "Balance",
            }
            for r in top_changes
        ],
    }

    # El aviso de datos faltantes viaja en "datos_disponibles" y no en
    # "warnings", para no agregarlo a los reportes de los demas modulos.
    return {
        "year": year,
        "base_year": base_year,
        "income_rows": income_rows,
        "balance_rows": balance_rows,
        "charts": charts,
        "legend": LEGEND,
        "datos_disponibles": {
            "resultados_base": has_income[base_year],
            "balance_base": has_balance[base_year],
            "mensaje": None if has_income[base_year] else (
                f"{base_year} no tiene estado de resultados capturado: sus partidas de "
                "resultados se muestran como N/D — datos insuficientes, no como cero."),
        },
        "warnings": [],
    }

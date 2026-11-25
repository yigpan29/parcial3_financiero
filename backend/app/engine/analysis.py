"""RF-08 - Modulo 6: analisis horizontal y vertical.

Horizontal: variacion absoluta = periodo objetivo - periodo base; variacion
relativa = absoluta / base x 100. Con base cero la relativa es N/D por division
entre cero y la absoluta queda visible. Con base negativa la politica del PRD
sigue pendiente: se aplica la propuesta (N/D con monto visible) y se indica.

Vertical: cada partida sobre ventas netas (resultados) o sobre activos totales
(balance), x 100, en ambos periodos.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from .balance import compute_balance
from .dataset import Dataset
from .income import compute_income
from .money import D, ZERO, safe_div

BASE_NEGATIVE_NOTE = (
    "Base negativa: la politica de variacion relativa esta pendiente de "
    "confirmacion (propuesta aplicada: N/D con el monto absoluto visible)."
)


def _horizontal(target: Optional[Decimal], base: Optional[Decimal]):
    """(absoluta, relativa, motivo_nd)."""
    if target is None and base is None:
        return None, None, "N/D: sin datos en ninguno de los dos periodos"
    t = ZERO if target is None else D(target)
    b = ZERO if base is None else D(base)
    absolute = t - b
    if b == 0:
        return absolute, None, "N/D: division entre cero (base = 0)"
    if b < 0:
        return absolute, None, BASE_NEGATIVE_NOTE
    relative, reason = safe_div(absolute, b, denominator_name="importe del periodo base")
    return absolute, relative, reason


def _vertical(amount: Optional[Decimal], denominator: Optional[Decimal], name: str):
    if amount is None:
        return None, "N/D: sin importe en el periodo"
    value, reason = safe_div(D(amount), denominator, denominator_name=name)
    return value, reason


def _combine(target_lines, base_lines, denominator_target, denominator_base, denominator_name):
    base_by_key = {line["key"]: line for line in base_lines}
    seen = set()
    rows = []

    def add(line, base_line):
        key = line["key"]
        seen.add(key)
        if line["kind"] == "grupo":
            rows.append({
                "key": key, "label": line["label"], "secondary_label": None,
                "kind": "grupo", "level": line["level"],
                "account_code": None,
            })
            return
        target_amount = line["amount"]
        base_amount = None if base_line is None else base_line["amount"]
        absolute, relative, reason = _horizontal(target_amount, base_amount)
        vertical_target, vertical_reason = _vertical(
            target_amount, denominator_target, denominator_name)
        vertical_base, vertical_base_reason = _vertical(
            base_amount, denominator_base, denominator_name)
        rows.append({
            "key": key,
            "label": line["label"],
            "secondary_label": line.get("secondary_label"),
            "kind": line["kind"],
            "level": line["level"],
            "account_code": line.get("account_code"),
            "amount_target": target_amount,
            "amount_base": base_amount,
            "variacion_absoluta": absolute,
            "variacion_relativa": relative,
            "variacion_reason": reason,
            "vertical_target": vertical_target,
            "vertical_base": vertical_base,
            "vertical_reason": vertical_reason or vertical_base_reason,
            "solo_en": None if base_line is not None else "objetivo",
        })

    for line in target_lines:
        add(line, base_by_key.get(line["key"]))

    # Partidas que existen solo en el periodo base: se muestran con objetivo cero.
    for key, base_line in base_by_key.items():
        if key in seen or base_line["kind"] == "grupo":
            continue
        absolute, relative, reason = _horizontal(None, base_line["amount"])
        vertical_base, vertical_base_reason = _vertical(
            base_line["amount"], denominator_base, denominator_name)
        rows.append({
            "key": key,
            "label": base_line["label"],
            "secondary_label": base_line.get("secondary_label"),
            "kind": base_line["kind"],
            "level": base_line["level"],
            "account_code": base_line.get("account_code"),
            "amount_target": None,
            "amount_base": base_line["amount"],
            "variacion_absoluta": absolute,
            "variacion_relativa": relative,
            "variacion_reason": reason,
            "vertical_target": None,
            "vertical_base": vertical_base,
            "vertical_reason": vertical_base_reason,
            "solo_en": "base",
        })
    return rows


def compute_analysis(data: Dataset, year: int, base_year: int) -> dict:
    income_target = compute_income(data, year)
    income_base = compute_income(data, base_year)
    balance_target = compute_balance(data, year, base_year)
    balance_base = compute_balance(data, base_year)

    income_rows = _combine(
        income_target["lines"], income_base["lines"],
        income_target["totals"]["ventas_netas"], income_base["totals"]["ventas_netas"],
        "ventas netas",
    )
    balance_rows = _combine(
        balance_target["lines"], balance_base["lines"],
        balance_target["totals"]["activos_totales"], balance_base["totals"]["activos_totales"],
        "activos totales",
    )

    detail_rows = [
        r for r in income_rows + balance_rows
        if r["kind"] == "detalle" and r.get("variacion_absoluta") is not None
    ]
    top_changes = sorted(
        detail_rows, key=lambda r: abs(D(r["variacion_absoluta"])), reverse=True
    )[:8]

    charts = {
        "ventas_utilidad": [
            {
                "year": base_year,
                "ventas_netas": income_base["totals"]["ventas_netas"],
                "utilidad_bruta": income_base["totals"]["utilidad_bruta"],
                "utilidad_neta": income_base["totals"]["utilidad_neta"],
            },
            {
                "year": year,
                "ventas_netas": income_target["totals"]["ventas_netas"],
                "utilidad_bruta": income_target["totals"]["utilidad_bruta"],
                "utilidad_neta": income_target["totals"]["utilidad_neta"],
            },
        ],
        "composicion": [
            {
                "label": "Pasivos circulantes",
                "base": balance_base["totals"]["pasivos_corrientes"],
                "target": balance_target["totals"]["pasivos_corrientes"],
            },
            {
                "label": "Pasivos a largo plazo",
                "base": balance_base["totals"]["pasivos_largo_plazo"],
                "target": balance_target["totals"]["pasivos_largo_plazo"],
            },
            {
                "label": "Capital contable",
                "base": balance_base["totals"]["patrimonio"],
                "target": balance_target["totals"]["patrimonio"],
            },
        ],
        "variaciones_relevantes": [
            {"label": r["label"], "value": r["variacion_absoluta"]} for r in top_changes
        ],
    }

    return {
        "year": year,
        "base_year": base_year,
        "income_rows": income_rows,
        "balance_rows": balance_rows,
        "charts": charts,
        "legend": {
            "horizontal": "Variacion absoluta = objetivo - base. Variacion relativa = absoluta / base x 100.",
            "vertical": "Resultados sobre ventas netas; balance sobre activos totales.",
            "base_cero": "Base cero: relativa N/D por division entre cero, absoluta visible.",
            "base_negativa": BASE_NEGATIVE_NOTE,
            "signos": "Los importes conservan el signo de presentacion: las contracuentas aparecen en negativo.",
        },
        "warnings": [],
    }

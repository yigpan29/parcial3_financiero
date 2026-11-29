"""Formato de presentacion: dos decimales, separador de miles y N/D."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Optional

ND = "N/D"


def as_decimal(value) -> Optional[Decimal]:
    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _two(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def fmt_money(value) -> str:
    number = as_decimal(value)
    if number is None:
        return ND if value in (None, "") else str(value)
    number = _two(number)
    text = f"{abs(number):,.2f}"
    return f"({text})" if number < 0 else text


def fmt_number(value) -> str:
    number = as_decimal(value)
    if number is None:
        return ND if value in (None, "") else str(value)
    if number == number.to_integral_value():
        return f"{number:,.0f}"
    return f"{_two(number):,.2f}"


def fmt_percent(value) -> str:
    number = as_decimal(value)
    if number is None:
        return ND if value in (None, "") else str(value)
    return f"{_two(number * 100):,.2f}%"


def fmt_ratio(value) -> str:
    number = as_decimal(value)
    if number is None:
        return ND if value in (None, "") else str(value)
    return f"{_two(number):,.2f}"


def fmt_points(value) -> str:
    """Diferencia entre porcentajes, en puntos porcentuales: -0.0226 -> "-2.26 pp"."""
    number = as_decimal(value)
    if number is None:
        return ND if value in (None, "") else str(value)
    return f"{_two(number * 100):,.2f} pp"


def fmt_cell(value, kind: str, unit: Optional[str] = None) -> str:
    if kind == "unit_points":
        return fmt_points(value) if unit == "porcentaje" else fmt_ratio(value)
    if kind == "unit":
        if unit == "porcentaje":
            return fmt_percent(value)
        if unit in ("veces", "dias"):
            return fmt_ratio(value)
        return fmt_money(value)
    if kind == "money":
        return fmt_money(value)
    if kind == "percent":
        return fmt_percent(value)
    if kind == "ratio":
        return fmt_ratio(value)
    if kind == "number":
        return fmt_number(value)
    if value is None:
        return ""
    return str(value)


def numeric_for_excel(value, kind: str, unit: Optional[str] = None):
    """Devuelve el valor numerico que debe guardarse en la celda de Excel."""
    number = as_decimal(value)
    if number is None:
        return None
    effective = kind
    if kind in ("unit", "unit_points"):
        effective = "percent" if unit == "porcentaje" else "ratio"
    if effective == "percent":
        return float(_two(number * 100))
    return float(_two(number))

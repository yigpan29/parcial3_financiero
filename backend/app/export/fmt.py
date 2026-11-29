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


def fmt_money(value, *, digits: int = 2) -> str:
    number = as_decimal(value)
    if number is None:
        return ND if value in (None, "") else str(value)
    number = number.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
    text = f"{abs(number):,.{digits}f}"
    if digits > 2:
        integer, fractional = text.split(".")
        text = f"{integer}.{fractional.rstrip('0').ljust(2, '0')}"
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
    if kind == "upa":
        return fmt_money(value, digits=6)
    if kind in ("money", "income_money", "formal_upa"):
        return fmt_money(value)
    if kind == "percent":
        return fmt_percent(value)
    if kind == "ratio":
        return fmt_ratio(value)
    if kind in ("number", "integer"):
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
    if effective in ("integer", "formal_upa"):
        if len(number.normalize().as_tuple().digits) > 15:
            return fmt_cell(number, effective)
        return int(number) if effective == "integer" else float(number)
    if effective in ("income_money", "upa"):
        digits = 6 if effective == "upa" else 2
        rounded = number.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
        # Excel limita sus números a 15 cifras significativas. El texto
        # conserva la cifra completa cuando sobrepasa esa capacidad.
        if len(rounded.normalize().as_tuple().digits) > 15:
            return fmt_money(rounded, digits=digits)
        return float(rounded)
    return float(_two(number))

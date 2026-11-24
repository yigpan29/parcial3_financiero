"""Aritmetica monetaria exacta y division segura.

Todos los importes son Decimal. Las razones se calculan con precision superior
y se redondean solo al presentar (requisito no funcional de integridad).
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import Optional, Tuple

getcontext().prec = 34

ZERO = Decimal("0")
MONEY = Decimal("0.01")
RATIO = Decimal("0.000001")

# Tolerancia de conciliacion: un centavo (seccion 7 del PRD).
TOLERANCE = Decimal("0.01")


def D(value) -> Decimal:
    """Convierte a Decimal sin pasar por float."""
    if value is None:
        return ZERO
    if isinstance(value, Decimal):
        return value
    if isinstance(value, float):
        return Decimal(repr(value))
    return Decimal(str(value))


def q2(value: Optional[Decimal]) -> Optional[Decimal]:
    """Redondea a dos decimales (importes, porcentajes y razones presentados)."""
    if value is None:
        return None
    return D(value).quantize(MONEY, rounding=ROUND_HALF_UP)


def q6(value: Optional[Decimal]) -> Optional[Decimal]:
    if value is None:
        return None
    return D(value).quantize(RATIO, rounding=ROUND_HALF_UP)


def is_zero(value: Optional[Decimal]) -> bool:
    return value is not None and abs(D(value)) <= TOLERANCE


def safe_div(
    numerator: Optional[Decimal],
    denominator: Optional[Decimal],
    *,
    denominator_name: str = "denominador",
) -> Tuple[Optional[Decimal], Optional[str]]:
    """Division que nunca produce NaN ni infinito.

    Devuelve (valor, motivo_nd). Si no es calculable, valor es None y el motivo
    explica por que (division entre cero o dato faltante).
    """
    if numerator is None:
        return None, "N/D: falta el numerador"
    if denominator is None:
        return None, f"N/D: falta el {denominator_name}"
    den = D(denominator)
    if den == 0:
        return None, f"N/D: division entre cero ({denominator_name} = 0)"
    return D(numerator) / den, None


def pct(value: Optional[Decimal]) -> Optional[Decimal]:
    """Convierte una fraccion interna a porcentaje de presentacion."""
    if value is None:
        return None
    return D(value) * Decimal(100)

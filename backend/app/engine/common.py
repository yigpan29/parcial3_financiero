"""Construccion de lineas de reporte con trazabilidad (RF-11)."""

from __future__ import annotations

from decimal import Decimal
from typing import List, Optional, Sequence

CALC_VERSION = "1.0.0"


def line(
    key: str,
    label: str,
    amount,
    *,
    kind: str = "detalle",
    formula: str = "",
    sources: Sequence[str] = (),
    account_code: Optional[str] = None,
    level: int = 0,
    note: Optional[str] = None,
    editable: bool = False,
    substitution: str = "",
) -> dict:
    """Una fila de reporte.

    kind: grupo | detalle | subtotal | total | info
    editable: solo las filas de detalle vinculadas a una cuenta fuente lo son;
    los subtotales y resultados derivados son de solo lectura (seccion 3.2).
    """
    return {
        "key": key,
        "label": label,
        "amount": amount,
        "kind": kind,
        "formula": formula,
        "substitution": substitution,
        "sources": list(sources),
        "account_code": account_code,
        "level": level,
        "note": note,
        "editable": editable,
    }


def detail_lines(
    rows: Sequence[tuple],
    *,
    prefix: str,
    level: int = 1,
    negate: bool = False,
) -> List[dict]:
    """Convierte pares (cuenta, importe) en filas de detalle editables."""
    out = []
    for account, amount in rows:
        value: Decimal = -amount if negate else amount
        out.append(
            line(
                f"{prefix}:{account.code}",
                account.display_name,
                value,
                kind="detalle",
                account_code=account.code,
                sources=[account.code],
                level=level,
                editable=True,
                formula=f"Saldo de la cuenta {account.code}",
                note=None if account.mapping_confirmed else "Mapeo pendiente de confirmacion",
            )
        )
    return out

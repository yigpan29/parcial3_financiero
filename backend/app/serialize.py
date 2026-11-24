"""Serializacion exacta: los Decimal viajan como texto, nunca como float."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any


def clean(value: Any) -> Any:
    if isinstance(value, Decimal):
        return format(value.normalize(), "f") if value == value.to_integral_value() else str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(item) for item in value]
    return value

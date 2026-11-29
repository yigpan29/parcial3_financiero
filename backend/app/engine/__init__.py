"""Motor financiero: separado de la interfaz y de la persistencia.

Entrada: un Dataset (catalogo + periodos con saldos y parametros).
Salida: los siete modulos del parcial, calculados siempre a partir de los datos
de entrada, nunca de resultados precargados.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from .analysis import compute_analysis
from .balance import compute_balance, dividends_declared, retained_final
from .cashflow import compute_cashflow
from .common import CALC_VERSION
from .dataset import (
    Account,
    Balance,
    CashflowMovement,
    Dataset,
    Period,
    ProductSale,
    BUCKET_LABELS,
    INPUT_TYPE_LABELS,
)
from .extras import compute_extras
from .income import compute_income, income_statement
from .money import D, q2, q6, safe_div
from .ratios import RATIO_DEFS, compute_dupont, compute_ratios, metrics
from .validation import compute_validation, parse_amount, validate_balance_row

__all__ = [
    "Account", "Balance", "CashflowMovement", "Dataset", "Period", "ProductSale",
    "BUCKET_LABELS", "INPUT_TYPE_LABELS", "CALC_VERSION", "RATIO_DEFS",
    "compute_all", "compute_analysis", "compute_balance", "compute_cashflow",
    "compute_dupont", "compute_extras", "compute_income", "compute_ratios",
    "compute_validation", "dividends_declared", "metrics", "parse_amount",
    "retained_final", "validate_balance_row", "D", "q2", "q6", "safe_div",
]


def previous_year(data: Dataset, year: int) -> Optional[int]:
    years = sorted(y for y in data.periods if y < year)
    return years[-1] if years else None


def compute_all(data: Dataset, year: int, base_year: Optional[int] = None) -> dict:
    """Calcula los siete modulos para un periodo objetivo y su comparativo."""
    if year not in data.periods:
        raise KeyError(f"El periodo {year} no existe en el escenario")
    if base_year is None:
        base_year = previous_year(data, year)

    result = {
        "meta": {
            "version_calculo": CALC_VERSION,
            "calculado_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "year": year,
            "base_year": base_year,
            "input_type": data.periods[year].input_type,
            "input_type_label": INPUT_TYPE_LABELS.get(
                data.periods[year].input_type, data.periods[year].input_type),
        },
        "income": income_statement(data, year),
        "balance": compute_balance(data, year, base_year),
        "validation": compute_validation(data, year, base_year),
    }
    if base_year is not None:
        result["income_base"] = income_statement(data, base_year)
        result["balance_base"] = compute_balance(data, base_year, previous_year(data, base_year))
        result["cashflow"] = compute_cashflow(data, year, base_year)
        result["ratios"] = compute_ratios(data, year, base_year)
        result["analysis"] = compute_analysis(data, year, base_year)
        result["extras"] = compute_extras(data, year, base_year)
    else:
        result["income_base"] = None
        result["balance_base"] = None
        result["cashflow"] = None
        result["ratios"] = None
        result["analysis"] = None
        result["extras"] = None

    warnings = []
    for key, payload in result.items():
        if isinstance(payload, dict):
            for warning in payload.get("warnings", []) or []:
                warnings.append({**warning, "module": key})
    result["warnings"] = warnings
    return result

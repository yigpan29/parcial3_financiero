"""Calculo de los siete modulos. El backend es la unica fuente de verdad."""

from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import store
from ..db import get_session
from ..engine import compute_all, previous_year
from ..engine.dataset import Balance as EngineBalance
from ..engine.statement_view import statement_views
from ..engine.validation import parse_amount
from ..schemas import BalanceRowIn
from ..serialize import clean

router = APIRouter(prefix="/api", tags=["analisis"])


class PreviewIn(BaseModel):
    scenario_id: Optional[int] = None
    target: int
    base: Optional[int] = None
    rows: List[BalanceRowIn] = Field(default_factory=list)


def _resolve_years(dataset, target: int, base: Optional[int]):
    if target not in dataset.periods:
        raise HTTPException(404, f"El periodo {target} no existe en el escenario")
    if base is None:
        base = previous_year(dataset, target)
    elif base not in dataset.periods:
        raise HTTPException(404, f"El periodo base {base} no existe en el escenario")
    elif base == target:
        raise HTTPException(422, "El ejercicio comparativo debe ser distinto del seleccionado.")
    return target, base


@router.get("/analysis/{scenario_id}")
def analysis(
    scenario_id: int,
    target: int = Query(..., description="Periodo objetivo, por ejemplo 2025"),
    base: Optional[int] = Query(None, description="Periodo comparativo"),
    session: Session = Depends(get_session),
):
    scenario = store.get_scenario(session, scenario_id)
    dataset = store.load_dataset(session, scenario.id)
    target, base = _resolve_years(dataset, target, base)
    result = compute_all(dataset, target, base)
    result["statements"] = statement_views(result, dataset)
    result["scenario"] = {"id": scenario.id, "name": scenario.name, "is_base": scenario.is_base}
    result["periods"] = sorted(dataset.periods)
    return clean(result)


@router.post("/analysis/preview")
def preview(payload: PreviewIn, session: Session = Depends(get_session)):
    """Recalculo de borrador: aplica saldos propuestos sin guardarlos."""
    scenario = store.get_scenario(session, payload.scenario_id)
    dataset = store.load_dataset(session, scenario.id)
    target, base = _resolve_years(dataset, payload.target, payload.base)

    period = dataset.periods[target]
    for row in payload.rows:
        code = store.canonical_code(row.code)
        account = dataset.accounts.get(code)
        if account is None or not account.allows_balance:
            raise HTTPException(422, f"La cuenta {code} no admite saldos")
        if account.report_bucket == "isr":
            raise HTTPException(422, "El ISR es calculado y no admite edición.")
        try:
            debit = parse_amount(row.debit)
            credit = parse_amount(row.credit)
        except ValueError as exc:
            raise HTTPException(422, f"{code}: {exc}")
        if debit < 0 or credit < 0:
            raise HTTPException(422, f"{code}: los importes no admiten negativos")
        period.balances[code] = EngineBalance(code=code, debit=debit, credit=credit)

    result = compute_all(dataset, target, base)
    result["statements"] = statement_views(result, dataset)
    result["preview"] = True
    result["scenario"] = {"id": scenario.id, "name": scenario.name, "is_base": scenario.is_base}
    return clean(result)


@router.get("/dashboard/{scenario_id}")
def dashboard(
    scenario_id: int,
    target: Optional[int] = Query(None),
    session: Session = Depends(get_session),
):
    """Indicadores principales y estado de las conciliaciones para el inicio."""
    scenario = store.get_scenario(session, scenario_id)
    dataset = store.load_dataset(session, scenario.id)
    if not dataset.periods:
        raise HTTPException(404, "El escenario no tiene periodos")
    year = target or max(dataset.periods)
    year, base = _resolve_years(dataset, year, None)
    result = compute_all(dataset, year, base)

    income = result["income"]["totals"]
    balance = result["balance"]["totals"]
    cashflow = result["cashflow"]["totals"] if result["cashflow"] else {}
    ratios = result["ratios"]["ratios"] if result["ratios"] else []

    highlights = [
        {"key": "ventas_netas", "label": "Ventas netas", "value": income["ventas_netas"],
         "unit": "moneda"},
        {"key": "utilidad_neta", "label": "Utilidad neta", "value": income["utilidad_neta"],
         "unit": "moneda"},
        {"key": "activos_totales", "label": "Activos totales", "value": balance["activos_totales"],
         "unit": "moneda"},
        {"key": "patrimonio", "label": "Capital contable", "value": balance["patrimonio"],
         "unit": "moneda"},
        {"key": "flujo_operacion", "label": "Flujo de operacion",
         "value": cashflow.get("flujo_operacion"), "unit": "moneda"},
        {"key": "fcl", "label": "Flujo de caja libre", "value": cashflow.get("fcl"),
         "unit": "moneda"},
        {"key": "upa", "label": "UPA", "value": income["upa"], "unit": "moneda"},
    ]
    return clean({
        "scenario": {"id": scenario.id, "name": scenario.name, "is_base": scenario.is_base},
        "year": year,
        "base_year": base,
        "periods": sorted(dataset.periods),
        "highlights": highlights,
        "ratios": [
            {"key": r["key"], "label": r["label"], "unit": r["unit"], "value": r["value"],
             "industry": r["industry"], "status": r["status"], "trend": r["trend"]}
            for r in ratios
        ],
        "validation": result["validation"],
        "warnings": result["warnings"],
        "meta": result["meta"],
    })

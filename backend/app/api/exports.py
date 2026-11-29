"""RF-13 - Exportacion obligatoria de cada modulo a XLSX y PDF."""

from __future__ import annotations

import unicodedata
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from .. import models, store
from ..db import get_session
from ..engine import compute_all, previous_year
from ..engine.cashflow import statement_cashflow
from ..engine.statement_view import cashflow_lines, free_cash_line, statement_views
from ..engine.dataset import BUCKET_LABELS, INPUT_TYPE_LABELS
from ..export import pdf as pdf_export
from ..export import xlsx as xlsx_export
from ..export.report import MODULES, build_report
from ..export.statement import build_formal_report

router = APIRouter(prefix="/api", tags=["exportacion"])

MEDIA = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf",
}


def _slug(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "".join(c if c.isalnum() else "_" for c in normalized).strip("_").lower()


def _raw_balances(session: Session, period: models.Period) -> dict:
    accounts = store.all_accounts(session)
    by_id = {a.id: a for a in accounts}
    rows = []
    total_debit = Decimal("0")
    total_credit = Decimal("0")
    for balance in period.balances:
        account = by_id[balance.account_id]
        total_debit += Decimal(balance.debit)
        total_credit += Decimal(balance.credit)
        rows.append({
            "code": account.code,
            "display_name": account.display_name,
            "secondary_name": account.secondary_name,
            "report_bucket": account.report_bucket,
            "report_bucket_label": BUCKET_LABELS.get(account.report_bucket or ""),
            "debit": Decimal(balance.debit),
            "credit": Decimal(balance.credit),
            "readonly": account.report_bucket == "isr",
        })
    rows.sort(key=lambda r: store.code_sort_key(r["code"]))
    return {
        "period": {
            "year": period.year,
            "input_type": period.input_type,
            "input_type_label": INPUT_TYPE_LABELS.get(period.input_type, period.input_type),
        },
        "rows": rows,
        "totals": {
            "debe": total_debit,
            "haber": total_credit,
            "diferencia": total_debit - total_credit,
            "cuentas": len(rows),
        },
    }


@router.get("/exports/modules")
def list_modules():
    return {"modules": [{"key": key, "label": label} for key, label in MODULES.items()],
            "formats": list(MEDIA)}


@router.get("/exports/{scenario_id}/{module}.{file_format}")
def export_module(
    scenario_id: int,
    module: str,
    file_format: str,
    target: int = Query(...),
    base: Optional[int] = Query(None),
    comparative: Optional[bool] = Query(None),
    session: Session = Depends(get_session),
):
    if module not in MODULES:
        raise HTTPException(404, f"Modulo desconocido: {module}")
    if file_format not in MEDIA:
        raise HTTPException(404, "Formato no soportado: use xlsx o pdf")

    scenario = store.get_scenario(session, scenario_id)
    dataset = store.load_dataset(session, scenario.id)
    if target not in dataset.periods:
        raise HTTPException(404, f"El periodo {target} no existe en el escenario")
    if base is None:
        base = previous_year(dataset, target)
    elif base not in dataset.periods:
        raise HTTPException(404, f"El periodo base {base} no existe en el escenario")
    elif base == target:
        raise HTTPException(422, "El ejercicio comparativo debe ser distinto del seleccionado.")

    result = compute_all(dataset, target, base)
    result["scenario"] = {"id": scenario.id, "name": scenario.name}

    balances = None
    if module in ("captura", "completo"):
        period = store.get_period(session, scenario.id, target)
        balances = _raw_balances(session, period)

    if module in ("resultados", "balance", "flujo"):
        show_comparison = comparative if comparative is not None else module == "balance"
        period = store.get_period(session, scenario.id, target)
        result["validated"] = period.validated and not result["validation"]["provisional"]
        views = statement_views(result, dataset)
        if module == "flujo" and show_comparison and base in dataset.periods:
            base_flow = statement_cashflow(dataset, base)
            if base_flow:
                views["cashflow_base"] = cashflow_lines(base_flow, dataset)
                views["free_cash_base"] = free_cash_line(base_flow)
        report = build_formal_report(result, module, views, show_comparison)
    else:
        report = build_report(result, module, balances)
    payload = (xlsx_export.render(report) if file_format == "xlsx"
               else pdf_export.render(report))
    filename = f"altamira_{_slug(module)}_{target}.{file_format}"
    return Response(
        content=payload,
        media_type=MEDIA[file_format],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

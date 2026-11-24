"""Catalogo de cuentas: busqueda, sugerencia de codigo, creacion y edicion."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, store
from ..db import get_session
from ..engine.dataset import BUCKET_LABELS
from ..schemas import AccountIn, AccountPatch
from ..serialize import clean

router = APIRouter(prefix="/api", tags=["catalogo"])

ROOT_LABELS = {
    "1": "Activos", "2": "Pasivos", "3": "Capital (Patrimonio)",
    "4": "Ingresos", "5": "Costos", "6": "Gastos",
}


def account_dict(account: models.Account, parent_code: Optional[str] = None,
                 in_period: Optional[bool] = None) -> dict:
    return {
        "id": account.id,
        "code": account.code,
        "name": account.name,
        "alias": account.alias,
        "display_name": account.display_name,
        "parent_code": parent_code,
        "is_group": account.is_group,
        "nature": account.nature,
        "is_contra": account.is_contra,
        "report_bucket": account.report_bucket,
        "report_bucket_label": BUCKET_LABELS.get(account.report_bucket or "", None),
        "cashflow_bucket": account.cashflow_bucket,
        "tags": account.tag_list,
        "active": account.active,
        "mapping_confirmed": account.mapping_confirmed,
        "origin": account.origin,
        "source_code": account.source_code,
        "source_sheet": account.source_sheet,
        "case_number": account.case_number,
        "root": account.code.split(".")[0],
        "root_label": ROOT_LABELS.get(account.code.split(".")[0]),
        "level": account.code.count(".") + 1,
        "in_period": in_period,
    }


@router.get("/accounts")
def list_accounts(
    session: Session = Depends(get_session),
    query: str = Query("", description="Texto a buscar en codigo o nombre"),
    root: str = Query("", description="Raiz 1 a 6"),
    only_imputable: bool = Query(False),
    include_inactive: bool = Query(False),
    period_id: Optional[int] = Query(None, description="Marca las cuentas ya agregadas"),
    limit: int = Query(500, le=5000),
):
    rows = store.all_accounts(session)
    by_id = {a.id: a.code for a in rows}

    in_period_codes = set()
    if period_id is not None:
        period = session.get(models.Period, period_id)
        if period is None:
            raise HTTPException(404, "El periodo no existe")
        in_period_codes = {b.account.code for b in period.balances}

    needle = query.strip().lower()
    result = []
    for account in rows:
        if only_imputable and account.is_group:
            continue
        if not include_inactive and not account.active:
            continue
        if root and not (account.code == root or account.code.startswith(root + ".")):
            continue
        if needle:
            haystack = f"{account.code} {account.name} {account.alias or ''}".lower()
            if needle not in haystack:
                continue
        result.append(account_dict(
            account, by_id.get(account.parent_id),
            account.code in in_period_codes if period_id is not None else None,
        ))
    return clean({
        "total": len(result),
        "accounts": result[:limit],
        "truncated": len(result) > limit,
        "buckets": BUCKET_LABELS,
    })


@router.get("/accounts/suggest")
def suggest_code(prefix: str, session: Session = Depends(get_session)):
    """Sugiere el siguiente codigo hijo disponible del grupo indicado."""
    return clean(store.suggest_next_code(session, prefix))


@router.get("/accounts/classify")
def classify(code: str, session: Session = Depends(get_session)):
    """Vista previa de clasificacion para un codigo escrito manualmente."""
    canonical = store.canonical_code(code)
    errors = store.validate_code(canonical)
    if errors:
        return clean({"errors": errors, "classification": None})
    return clean({"errors": [], "classification": store.classify_code(session, canonical)})


@router.post("/accounts", status_code=201)
def create_account(payload: AccountIn, session: Session = Depends(get_session)):
    errors, classification = store.validate_new_account(session, payload.model_dump())
    if errors:
        raise HTTPException(422, clean({"errors": errors, "classification": classification}))
    account = store.create_account(session, payload.model_dump(), classification)

    added_to_period = None
    if payload.add_to_period_id is not None:
        period = session.get(models.Period, payload.add_to_period_id)
        if period is None:
            raise HTTPException(404, "El periodo indicado no existe")
        if account.is_group:
            raise HTTPException(422, "Un grupo no puede agregarse a un periodo")
        session.add(models.Balance(period_id=period.id, account_id=account.id))
        models.record_audit(session, "balances", f"{period.id}:{account.id}", "agregar_fila",
                            new_value=account.code, context="cuenta nueva agregada al periodo")
        added_to_period = period.year
    session.flush()
    by_id = {a.id: a.code for a in store.all_accounts(session)}
    return clean({
        "account": account_dict(account, by_id.get(account.parent_id)),
        "classification": classification,
        "added_to_period": added_to_period,
    })


@router.patch("/accounts/{account_id}")
def patch_account(account_id: int, payload: AccountPatch,
                  session: Session = Depends(get_session)):
    account = session.get(models.Account, account_id)
    if account is None:
        raise HTTPException(404, "La cuenta no existe")

    data = payload.model_dump(exclude_unset=True)
    has_history = store.account_has_history(session, account)

    if "name" in data and data["name"] and has_history and account.origin == "excel_original":
        raise HTTPException(422, (
            "No se modifica el nombre original del catalogo de una cuenta con historial. "
            "Use el alias para mostrar el nombre del caso."))
    if "active" in data and data["active"] is False and has_history:
        # Permitido: desactivar conserva relaciones (pendiente 6, propuesta aplicada).
        pass

    for field in ("name", "alias", "report_bucket", "cashflow_bucket", "active",
                  "mapping_confirmed", "is_contra", "nature"):
        if field in data and data[field] is not None:
            old = getattr(account, field)
            setattr(account, field, data[field])
            models.record_audit(session, "accounts", account.id, "editar", field=field,
                                old_value=old, new_value=data[field])
    if data.get("tags") is not None:
        old = account.tag_list
        account.tags.clear()
        session.flush()
        for tag in sorted(set(data["tags"])):
            session.add(models.AccountTag(account_id=account.id, tag=tag))
        models.record_audit(session, "accounts", account.id, "editar", field="tags",
                            old_value=",".join(old), new_value=",".join(sorted(set(data["tags"]))))
    session.flush()
    by_id = {a.id: a.code for a in store.all_accounts(session)}
    return clean({"account": account_dict(account, by_id.get(account.parent_id))})


@router.delete("/accounts/{account_id}")
def deactivate_account(account_id: int, session: Session = Depends(get_session)):
    """Sin historial se elimina; con historial se desactiva y conserva relaciones."""
    account = session.get(models.Account, account_id)
    if account is None:
        raise HTTPException(404, "La cuenta no existe")
    children = session.scalars(
        select(models.Account.id).where(models.Account.parent_id == account.id).limit(1)).first()
    if children:
        raise HTTPException(422, "La cuenta tiene subcuentas: desactivela en lugar de eliminarla")
    if store.account_has_history(session, account) or account.origin != "personalizada":
        account.active = False
        models.record_audit(session, "accounts", account.id, "desactivar",
                            new_value=account.code, context="tiene historial o es del catalogo")
        return clean({"accion": "desactivada", "account_id": account.id})
    session.delete(account)
    models.record_audit(session, "accounts", account_id, "eliminar", old_value=account.code)
    return clean({"accion": "eliminada", "account_id": account_id})

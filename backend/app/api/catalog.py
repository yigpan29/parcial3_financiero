"""Catalogo de cuentas: busqueda, sugerencia de codigo, creacion y edicion."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, store
from ..db import get_session
from ..engine.dataset import (
    BALANCE_SCOPE_LABELS,
    BUCKET_LABELS,
    KIND_HELP,
    KIND_LABELS,
)
from ..schemas import AccountIn, AccountPatch, GroupIn
from ..serialize import clean

router = APIRouter(prefix="/api", tags=["catalogo"])

ROOT_LABELS = {
    "1": "Activos", "2": "Pasivos", "3": "Capital (Patrimonio)",
    "4": "Ingresos", "5": "Costos", "6": "Gastos",
}


def _locked_account(session: Session, account_id: int) -> models.Account:
    account = session.get(models.Account, account_id)
    if account is None:
        raise HTTPException(404, "La cuenta no existe")
    store.lock_account_hierarchy(session, account.code, include_self=True)
    # Otra transaccion pudo cambiarla o eliminarla antes de obtener el lock.
    account = session.get(models.Account, account_id, populate_existing=True)
    if account is None:
        raise HTTPException(404, "La cuenta no existe")
    return account


def account_dict(account: models.Account, parent_code: Optional[str] = None,
                 in_period: Optional[bool] = None) -> dict:
    return {
        "id": account.id,
        "code": account.code,
        # name: nombre original del Excel (primera linea).
        # secondary_name: nombre que usa el caso Altamira (segunda linea, solo
        # si difiere). Los dos identifican la misma cuenta contable.
        "name": account.name,
        "alias": account.alias,
        "display_name": account.display_name,
        "secondary_name": account.secondary_name,
        "parent_code": parent_code,
        "is_group": account.is_group,
        "allows_children": account.allows_children,
        "allows_balance": account.allows_balance,
        "kind": account.kind,
        "kind_label": KIND_LABELS.get(account.kind),
        "kind_help": KIND_HELP.get(account.kind),
        "balance_scope": account.balance_scope,
        "balance_scope_label": BALANCE_SCOPE_LABELS.get(account.balance_scope or ""),
        "nature": account.nature,
        "is_contra": account.is_contra,
        "report_bucket": account.report_bucket,
        "report_bucket_label": BUCKET_LABELS.get(account.report_bucket or "", None),
        "cashflow_bucket": account.cashflow_bucket,
        "tags": account.tag_list,
        "active": account.active,
        "mapping_confirmed": account.mapping_confirmed,
        "needs_review": account.needs_review,
        "note": account.note,
        "origin": account.origin,
        "source_code": account.source_code,
        "source_sheet": account.source_sheet,
        "case_number": account.case_number,
        "previous_code": account.previous_code,
        "root": account.code.split(".")[0],
        "root_label": ROOT_LABELS.get(account.code.split(".")[0]),
        "level": account.code.count(".") + 1,
        "in_period": in_period,
    }


@router.get("/accounts")
def list_accounts(
    session: Session = Depends(get_session),
    query: str = Query(
        "", description="Texto a buscar en el codigo, el nombre original o el nombre de Altamira"),
    root: str = Query("", description="Raiz 1 a 6"),
    only_imputable: bool = Query(False, description="Solo cuentas que admiten saldos"),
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
        # Una cuenta general admite saldos aunque tenga subcuentas.
        if only_imputable and not account.allows_balance:
            continue
        if not include_inactive and not account.active:
            continue
        if root and not (account.code == root or account.code.startswith(root + ".")):
            continue
        if needle and needle not in account.search_text:
            # Busqueda por codigo, nombre original o nombre usado en Altamira.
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
        "kinds": KIND_LABELS,
        "kind_help": KIND_HELP,
        "balance_scopes": BALANCE_SCOPE_LABELS,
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


@router.post("/accounts/groups", status_code=201)
def create_group(payload: GroupIn, session: Session = Depends(get_session)):
    data = payload.model_dump()
    store.lock_account_hierarchy(session, payload.code)
    errors, classification = store.validate_new_group(session, data)
    if errors:
        raise HTTPException(422, clean({"errors": errors, "classification": classification}))
    try:
        account = store.create_account(session, data, classification)
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "No se pudo crear el grupo: el codigo o la jerarquia cambiaron. Actualice el catalogo.") from None
    by_id = {a.id: a.code for a in store.all_accounts(session)}
    return clean({"account": account_dict(account, by_id.get(account.parent_id)),
                  "classification": classification})


@router.post("/accounts", status_code=201)
def create_account(payload: AccountIn, session: Session = Depends(get_session)):
    store.lock_account_hierarchy(session, payload.code)
    errors, classification = store.validate_new_account(session, payload.model_dump())
    if errors:
        raise HTTPException(422, clean({"errors": errors, "classification": classification}))
    try:
        account = store.create_account(session, payload.model_dump(), classification)
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "No se pudo crear la cuenta: el codigo o la jerarquia cambiaron. Actualice el catalogo.") from None

    added_to_period = None
    if payload.add_to_period_id is not None:
        period = session.get(models.Period, payload.add_to_period_id)
        if period is None:
            raise HTTPException(404, "El periodo indicado no existe")
        if not account.allows_balance:
            raise HTTPException(422, "Una cuenta que solo agrupa no puede agregarse a un periodo")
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
    account = _locked_account(session, account_id)

    data, errors = store.validate_account_patch(account, payload.model_dump(exclude_unset=True))
    if errors:
        raise HTTPException(422, clean({"errors": errors}))
    has_history = store.account_has_history(session, account)

    if "name" in data and data["name"] and has_history and account.origin == "excel_original":
        raise HTTPException(422, (
            "No se modifica el nombre original del catalogo de una cuenta con historial. "
            "Use el nombre de Altamira (campo alias), que se muestra como segunda linea."))
    if "active" in data and data["active"] is False and has_history:
        # Permitido: desactivar conserva relaciones (pendiente 6, propuesta aplicada).
        pass
    if data.get("allows_children") is False and account.allows_children:
        children = session.scalars(
            select(models.Account.id)
            .where(models.Account.parent_id == account.id).limit(1)).first()
        if children:
            raise HTTPException(422, (
                f"{account.code} tiene subcuentas: no puede dejar de admitirlas. "
                "Desactive o reubique primero las subcuentas."))

    # Campos que admiten vaciarse: enviar null los deja sin valor. Los demas
    # son obligatorios y un null se ignora.
    nullable = ("alias", "report_bucket", "cashflow_bucket", "balance_scope")
    for field in ("name", "alias", "report_bucket", "cashflow_bucket", "active",
                  "mapping_confirmed", "needs_review", "is_contra", "nature",
                  "allows_children", "balance_scope"):
        if field not in data:
            continue
        if data[field] is None and field not in nullable:
            continue
        old = getattr(account, field)
        if old == data[field]:
            continue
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
    account = _locked_account(session, account_id)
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

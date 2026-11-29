"""Escenarios, periodos, captura de saldos y parametros."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from .. import models, store
from ..db import get_session
from ..engine.balance import retained_opening
from ..engine.cashflow import movement_problem
from ..engine.dataset import BUCKET_LABELS, INPUT_TYPE_LABELS
from ..engine.validation import compute_validation, parse_amount, validate_balance_row
from ..schemas import (
    AddAccountsIn,
    BalancesIn,
    BenchmarksIn,
    CloneIn,
    MovementIn,
    ParametersIn,
    PeriodIn,
    ProductsIn,
    ScenarioIn,
)
from ..serialize import clean
from .catalog import account_dict

router = APIRouter(prefix="/api", tags=["datos"])


def _lock_scenario(session: Session, scenario_id: int):
    session.scalar(select(models.Scenario.id).where(models.Scenario.id == scenario_id).with_for_update())


def _locked_period(session: Session, period_id: int):
    scenario_id = session.scalar(select(models.Period.scenario_id).where(models.Period.id == period_id))
    if scenario_id is None:
        return None
    _lock_scenario(session, scenario_id)
    return session.get(models.Period, period_id)


def _invalidate_statements(session: Session, period: models.Period):
    session.execute(update(models.Period).where(
        models.Period.scenario_id == period.scenario_id,
        models.Period.year >= period.year, models.Period.validated.is_(True),
    ).values(validated=False))


def _money(value) -> str:
    """Texto canonico de dos decimales para la bitacora de auditoria."""
    return format(Decimal(value).quantize(Decimal("0.01")), "f")


# --------------------------------------------------------------------------
# Escenarios
# --------------------------------------------------------------------------

def scenario_dict(scenario: models.Scenario) -> dict:
    return {
        "id": scenario.id,
        "name": scenario.name,
        "is_base": scenario.is_base,
        "source_id": scenario.source_id,
        "created_at": scenario.created_at,
        "periods": [period_dict(p) for p in sorted(scenario.periods, key=lambda p: p.year)],
    }


def period_dict(period: models.Period) -> dict:
    return {
        "id": period.id,
        "scenario_id": period.scenario_id,
        "year": period.year,
        "input_type": period.input_type,
        "input_type_label": INPUT_TYPE_LABELS.get(period.input_type, period.input_type),
        "label": period.label,
        "tax_rate": period.tax_rate,
        "shares": period.shares,
        "par_value": period.par_value,
        "commercial_days": period.commercial_days,
        "credit_sales_fraction": period.credit_sales_fraction,
        "dividends_declared": period.dividends_declared,
        "market_price": period.market_price,
        "no_asset_disposals": period.no_asset_disposals,
        "validated": period.validated,
        "rows": len(period.balances),
    }


@router.get("/scenarios")
def list_scenarios(session: Session = Depends(get_session)):
    rows = session.scalars(select(models.Scenario).order_by(models.Scenario.id)).all()
    return clean({"scenarios": [scenario_dict(s) for s in rows]})


@router.post("/scenarios", status_code=201)
def create_scenario(payload: ScenarioIn, session: Session = Depends(get_session)):
    if session.scalars(select(models.Scenario).where(models.Scenario.name == payload.name)).first():
        raise HTTPException(422, "Ya existe un escenario con ese nombre")
    scenario = models.Scenario(name=payload.name.strip(), is_base=False)
    session.add(scenario)
    session.flush()
    models.record_audit(session, "scenarios", scenario.id, "crear", new_value=scenario.name)
    return clean({"scenario": scenario_dict(scenario)})


@router.post("/scenarios/{scenario_id}/clone", status_code=201)
def clone_scenario(scenario_id: int, payload: CloneIn, session: Session = Depends(get_session)):
    """Duplica un escenario completo; el original queda intacto (RF-10)."""
    source = session.get(models.Scenario, scenario_id)
    if source is None:
        raise HTTPException(404, "El escenario de origen no existe")
    if session.scalars(select(models.Scenario).where(models.Scenario.name == payload.name)).first():
        raise HTTPException(422, "Ya existe un escenario con ese nombre")

    clone = models.Scenario(name=payload.name.strip(), source_id=source.id, is_base=False)
    session.add(clone)
    session.flush()

    for period in source.periods:
        copy = models.Period(
            scenario_id=clone.id, year=period.year, input_type=period.input_type,
            label=period.label, tax_rate=period.tax_rate, shares=period.shares,
            par_value=period.par_value, commercial_days=period.commercial_days,
            credit_sales_fraction=period.credit_sales_fraction,
            dividends_declared=period.dividends_declared, market_price=period.market_price,
            no_asset_disposals=period.no_asset_disposals, validated=False,
        )
        session.add(copy)
        session.flush()
        for balance in period.balances:
            session.add(models.Balance(period_id=copy.id, account_id=balance.account_id,
                                       debit=balance.debit, credit=balance.credit))
        for product in period.products:
            session.add(models.ProductSale(period_id=copy.id, product=product.product,
                                           quantity=product.quantity,
                                           unit_price=product.unit_price))
        for benchmark in period.benchmarks:
            session.add(models.IndustryBenchmark(period_id=copy.id,
                                                 ratio_key=benchmark.ratio_key,
                                                 value=benchmark.value, unit=benchmark.unit))
        for movement in period.movements:
            session.add(models.CashflowMovement(
                period_id=copy.id, account_id=movement.account_id, section=movement.section,
                movement_type=movement.movement_type, amount=movement.amount,
                non_cash=movement.non_cash, note=movement.note))
    session.flush()
    models.record_audit(session, "scenarios", clone.id, "clonar",
                        old_value=source.name, new_value=clone.name)
    session.refresh(clone)
    return clean({"scenario": scenario_dict(clone)})


@router.delete("/scenarios/{scenario_id}")
def delete_scenario(scenario_id: int, session: Session = Depends(get_session)):
    scenario = session.get(models.Scenario, scenario_id)
    if scenario is None:
        raise HTTPException(404, "El escenario no existe")
    if scenario.is_base:
        raise HTTPException(422, "El escenario base del caso no se elimina")
    name = scenario.name
    session.delete(scenario)
    models.record_audit(session, "scenarios", scenario_id, "eliminar", old_value=name)
    return clean({"accion": "eliminado", "scenario_id": scenario_id})


# --------------------------------------------------------------------------
# Periodos
# --------------------------------------------------------------------------

@router.post("/scenarios/{scenario_id}/periods", status_code=201)
def create_period(scenario_id: int, payload: PeriodIn, session: Session = Depends(get_session)):
    _lock_scenario(session, scenario_id)
    scenario = session.get(models.Scenario, scenario_id)
    if scenario is None:
        raise HTTPException(404, "El escenario no existe")
    if any(p.year == payload.year for p in scenario.periods):
        raise HTTPException(422, f"El periodo {payload.year} ya existe en el escenario")
    if payload.input_type not in INPUT_TYPE_LABELS:
        raise HTTPException(422, "Tipo de periodo invalido")

    source = None
    if payload.copy_parameters_from is not None:
        source = session.get(models.Period, payload.copy_parameters_from)
        if source is None:
            raise HTTPException(404, "El periodo de referencia de parametros no existe")

    period = models.Period(
        scenario_id=scenario.id, year=payload.year, input_type=payload.input_type,
        label=payload.label or f"Ejercicio {payload.year}",
        tax_rate=source.tax_rate if source else Decimal("0.25"),
        shares=source.shares if source else 0,
        par_value=source.par_value if source else None,
        commercial_days=source.commercial_days if source else 360,
        credit_sales_fraction=source.credit_sales_fraction if source else Decimal("1"),
        no_asset_disposals=False,
    )
    session.add(period)
    session.flush()

    copied = 0
    if payload.copy_accounts_from is not None:
        origin = session.get(models.Period, payload.copy_accounts_from)
        if origin is None:
            raise HTTPException(404, "El periodo de origen de cuentas no existe")
        for balance in origin.balances:
            session.add(models.Balance(period_id=period.id, account_id=balance.account_id))
            copied += 1

    retained = None
    if payload.load_retained_from is not None:
        origin = session.get(models.Period, payload.load_retained_from)
        if origin is None:
            raise HTTPException(404, "El periodo de origen de retenidas no existe")
        dataset = store.load_dataset(session, origin.scenario_id)
        retained = retained_opening(dataset, origin.year)
        accounts = store.accounts_by_code(session)
        target = next(
            (a for a in sorted(accounts.values(), key=lambda x: store.code_sort_key(x.code))
             if any(t.tag == "retenidas" for t in a.tags) and a.allows_balance), None)
        if target is not None:
            existing = next((b for b in period.balances if b.account_id == target.id), None)
            if existing is None:
                session.add(models.Balance(period_id=period.id, account_id=target.id,
                                           debit=max(-retained, Decimal("0")),
                                           credit=max(retained, Decimal("0"))))
            else:
                existing.credit = max(retained, Decimal("0"))
                existing.debit = max(-retained, Decimal("0"))
    _invalidate_statements(session, period)
    session.flush()
    models.record_audit(session, "periods", period.id, "crear", new_value=str(payload.year),
                        context=f"cuentas copiadas: {copied}")
    return clean({"period": period_dict(period), "cuentas_copiadas": copied,
                  "retenidas_iniciales": retained})


@router.get("/periods/{period_id}")
def get_period(period_id: int, session: Session = Depends(get_session)):
    period = session.get(models.Period, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    return clean({"period": period_dict(period)})


@router.put("/periods/{period_id}/parameters")
def put_parameters(period_id: int, payload: ParametersIn,
                   session: Session = Depends(get_session)):
    """Parametros del periodo. El ISR no figura: siempre es calculado."""
    period = _locked_period(session, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")

    data = payload.model_dump(exclude_unset=True)
    decimal_fields = ("tax_rate", "par_value", "credit_sales_fraction",
                      "dividends_declared", "market_price")
    for field, value in data.items():
        if value is None and field not in ("par_value", "market_price", "dividends_declared"):
            continue
        if field in decimal_fields:
            try:
                value = None if value is None else parse_amount(value)
            except ValueError:
                raise HTTPException(422, f"El valor de {field} debe ser numerico")
            if field == "tax_rate" and value is not None and not (
                    Decimal("0") <= value <= Decimal("1")):
                raise HTTPException(422, "La tasa de ISR se expresa como fraccion entre 0 y 1")
            if field == "credit_sales_fraction" and value is not None and not (
                    Decimal("0") <= value <= Decimal("1")):
                raise HTTPException(422, "La fraccion de ventas a credito va entre 0 y 1")
            if field in ("par_value", "market_price") and value is not None and value < 0:
                raise HTTPException(422, f"{field} no admite valores negativos")
        if field == "input_type" and value not in INPUT_TYPE_LABELS:
            raise HTTPException(422, "Tipo de periodo invalido")
        if field == "shares" and value is not None and value < 0:
            raise HTTPException(422, "El numero de acciones no admite valores negativos")
        old = getattr(period, field)
        setattr(period, field, value)
        models.record_audit(session, "periods", period.id, "parametro", field=field,
                            old_value=old, new_value=value)
    _invalidate_statements(session, period)
    session.flush()
    return clean({"period": period_dict(period),
                  "validation": _validation_for(session, period)})


# --------------------------------------------------------------------------
# Captura de saldos
# --------------------------------------------------------------------------

def _engine_accounts_by_code(session: Session) -> Dict[str, object]:
    rows = store.all_accounts(session)
    by_id = {a.id: a.code for a in rows}
    return {
        a.code: store.to_engine_account(a, by_id.get(a.parent_id) if a.parent_id else None)
        for a in rows
    }


def _relatives_with_balance(accounts: List[models.Account],
                            codes_with_balance: set) -> Dict[str, dict]:
    """Para cada cuenta: subcuentas y cuentas generales superiores con saldo.

    Permite avisar de una posible doble contabilizacion al capturar, sin
    eliminar ni modificar ningun importe.
    """
    by_id = {a.id: a for a in accounts}
    out: Dict[str, dict] = {}
    for account in accounts:
        ancestors = []
        probe = by_id.get(account.parent_id) if account.parent_id else None
        while probe is not None:
            if probe.allows_balance and probe.code in codes_with_balance:
                ancestors.append(probe.code)
            probe = by_id.get(probe.parent_id) if probe.parent_id else None
        out[account.code] = {"ancestors": ancestors, "descendants": []}
    for account in accounts:
        if account.code not in codes_with_balance:
            continue
        probe = by_id.get(account.parent_id) if account.parent_id else None
        while probe is not None:
            out[probe.code]["descendants"].append(account.code)
            probe = by_id.get(probe.parent_id) if probe.parent_id else None
    for entry in out.values():
        entry["descendants"].sort(key=store.code_sort_key)
    return out


def _validation_for(session: Session, period: models.Period) -> dict:
    dataset = store.load_dataset(session, period.scenario_id)
    years = sorted(dataset.periods)
    base = max((y for y in years if y < period.year), default=None)
    return compute_validation(dataset, period.year, base)


@router.get("/periods/{period_id}/balances")
def get_balances(period_id: int, session: Session = Depends(get_session),
                 include_validation: bool = Query(True)):
    period = session.get(models.Period, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")

    accounts = store.all_accounts(session)
    by_id = {a.id: a for a in accounts}
    parent_by_id = {a.id: a.code for a in accounts}

    with_balance = {by_id[b.account_id].code for b in period.balances if b.account_id in by_id}
    relatives = _relatives_with_balance(accounts, with_balance)

    rows = []
    total_debit = Decimal("0")
    total_credit = Decimal("0")
    for balance in period.balances:
        account = by_id[balance.account_id]
        total_debit += Decimal(balance.debit)
        total_credit += Decimal(balance.credit)
        relative = relatives.get(account.code, {"ancestors": [], "descendants": []})
        rows.append({
            **account_dict(account, parent_by_id.get(account.parent_id)),
            "balance_id": balance.id,
            "debit": balance.debit,
            "credit": balance.credit,
            "net": Decimal(balance.debit) - Decimal(balance.credit),
            # Contexto de cuentas generales y especificas: subcuentas o cuentas
            # generales superiores que tambien tienen saldo en el periodo.
            "subcuentas_con_saldo": relative["descendants"],
            "generales_con_saldo": relative["ancestors"],
            "readonly": account.report_bucket == "isr",
            "readonly_reason": ("El ISR es calculado automáticamente y no es editable."
                                if account.report_bucket == "isr" else None),
        })
    rows.sort(key=lambda r: store.code_sort_key(r["code"]))

    payload = {
        "period": period_dict(period),
        "rows": rows,
        "totals": {
            "debe": total_debit,
            "haber": total_credit,
            "diferencia": total_debit - total_credit,
            "cuentas": len(rows),
        },
        "buckets": BUCKET_LABELS,
    }
    if include_validation:
        payload["validation"] = _validation_for(session, period)
        if period.input_type == "balanza_precierre":
            balance_check = next(c for c in payload["validation"]["checks"] if c["key"] == "balanza")
            payload["effective_totals"] = balance_check["detail"]
    return clean(payload)


@router.put("/periods/{period_id}/balances")
def put_balances(period_id: int, payload: BalancesIn, session: Session = Depends(get_session)):
    """Guarda un lote de saldos de forma atomica.

    Si alguna fila es invalida no se guarda nada y se devuelven los errores con
    su fila, campo y mensaje (T19).
    """
    period = _locked_period(session, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")

    engine_accounts = _engine_accounts_by_code(session)
    all_rows = store.all_accounts(session)
    db_accounts = {a.code: a for a in all_rows}

    # Codigos con saldo despues de aplicar el lote: el aviso de duplicidad se
    # calcula sobre el estado resultante, no sobre el anterior.
    code_by_id = {a.id: a.code for a in all_rows}
    with_balance = {code_by_id[b.account_id] for b in period.balances
                    if b.account_id in code_by_id}
    with_balance |= {store.canonical_code(r.code) for r in payload.rows}
    relatives = _relatives_with_balance(all_rows, with_balance)

    errors: List[dict] = []
    warnings: List[dict] = []
    prepared = []
    seen = set()

    for index, row in enumerate(payload.rows):
        code = store.canonical_code(row.code)
        reference = {"row": row.row if row.row is not None else index + 1, "code": code}
        if code in seen:
            errors.append({**reference, "field": "code",
                           "message": "La cuenta aparece dos veces en el mismo lote."})
            continue
        seen.add(code)

        account = db_accounts.get(code)
        if account is not None and account.report_bucket == "isr":
            errors.append({**reference, "field": "debit",
                           "message": ("El ISR es calculado automáticamente al "
                                       f"{(Decimal(period.tax_rate) * 100).normalize()}% y no "
                                       "admite edicion.")})
            continue

        relative = relatives.get(code, {"ancestors": [], "descendants": []})
        row_errors, row_warnings, debit, credit = validate_balance_row(
            engine_accounts.get(code), row.debit, row.credit,
            input_type=period.input_type, code=code,
            descendants_with_balance=relative["descendants"],
            ancestors_with_balance=relative["ancestors"],
        )
        for item in row_errors:
            errors.append({**reference, **item})
        for item in row_warnings:
            warnings.append({**reference, **item})
        if not row_errors:
            prepared.append((account, debit, credit, reference))

    if errors:
        raise HTTPException(422, clean({
            "errors": errors, "warnings": warnings, "guardado": False,
            "message": "No se guardo ninguna fila del lote: corrija los errores senalados.",
        }))

    if payload.dry_run:
        return clean({
            "guardado": False, "dry_run": True, "errors": [], "warnings": warnings,
            "filas": len(prepared),
        })

    existing = {b.account_id: b for b in period.balances}
    applied = []
    for account, debit, credit, reference in prepared:
        balance = existing.get(account.id)
        if balance is None:
            balance = models.Balance(period_id=period.id, account_id=account.id,
                                     debit=debit, credit=credit)
            session.add(balance)
            models.record_audit(session, "balances", f"{period.id}:{account.id}", "crear",
                                new_value=f"{_money(debit)}/{_money(credit)}",
                                context=payload.context)
        else:
            if Decimal(balance.debit) != debit:
                models.record_audit(session, "balances", f"{period.id}:{account.id}", "editar",
                                    field="debit", old_value=_money(balance.debit),
                                    new_value=_money(debit), context=payload.context)
            if Decimal(balance.credit) != credit:
                models.record_audit(session, "balances", f"{period.id}:{account.id}", "editar",
                                    field="credit", old_value=_money(balance.credit),
                                    new_value=_money(credit), context=payload.context)
            balance.debit = debit
            balance.credit = credit
        applied.append({**reference, "debit": debit, "credit": credit})

    _invalidate_statements(session, period)
    session.flush()
    # Las altas por FK no actualizan una colección ya cargada en esta sesión.
    session.expire(period, ["balances"])
    return clean({
        "guardado": True,
        "errors": [],
        "warnings": warnings,
        "filas": applied,
        "validation": _validation_for(session, period),
    })


@router.post("/periods/{period_id}/accounts")
def add_accounts_to_period(period_id: int, payload: AddAccountsIn,
                           session: Session = Depends(get_session)):
    """Agrega filas al periodo desde el catalogo, sin saldos ficticios (RF-01A)."""
    period = _locked_period(session, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")

    db_accounts = store.accounts_by_code(session)
    existing = {b.account_id for b in period.balances}
    errors: List[dict] = []
    added: List[dict] = []

    for raw in payload.codes:
        code = store.canonical_code(raw)
        account = db_accounts.get(code)
        if account is None:
            errors.append({"code": code, "message": "La cuenta no existe en el catalogo."})
            continue
        if not account.allows_balance:
            errors.append({"code": code,
                           "message": (f"{code} solo agrupa otras cuentas y no admite saldos. "
                                       "Use una de sus subcuentas.")})
            continue
        if account.id in existing:
            errors.append({"code": code,
                           "message": "La cuenta ya esta agregada a este periodo."})
            continue
        session.add(models.Balance(period_id=period.id, account_id=account.id))
        existing.add(account.id)
        added.append({"code": code, "name": account.display_name,
                      "secondary_name": account.secondary_name})
        models.record_audit(session, "balances", f"{period.id}:{account.id}", "agregar_fila",
                            new_value=code, context="seleccion desde el catalogo")

    if errors and not added:
        raise HTTPException(422, clean({"errors": errors, "agregadas": []}))
    if added:
        _invalidate_statements(session, period)
    session.flush()
    return clean({"agregadas": added, "errors": errors})


@router.delete("/periods/{period_id}/balances/{code}")
def remove_row(period_id: int, code: str, session: Session = Depends(get_session)):
    """Quita una fila del periodo. La confirmacion se hace en la interfaz."""
    period = _locked_period(session, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    account = store.accounts_by_code(session).get(store.canonical_code(code))
    if account is None:
        raise HTTPException(404, "La cuenta no existe")
    balance = next((b for b in period.balances if b.account_id == account.id), None)
    if balance is None:
        raise HTTPException(404, "La cuenta no esta en el periodo")
    if account.report_bucket == "isr":
        raise HTTPException(422, "La fila del ISR es calculada y no se elimina manualmente")

    models.record_audit(session, "balances", f"{period.id}:{account.id}", "quitar_fila",
                        old_value=f"{balance.debit}/{balance.credit}", new_value=None)
    session.delete(balance)
    _invalidate_statements(session, period)
    session.flush()
    session.expire(period, ["balances"])
    return clean({"accion": "eliminada", "code": account.code,
                  "validation": _validation_for(session, period)})


# --------------------------------------------------------------------------
# Productos, industria y movimientos complementarios
# --------------------------------------------------------------------------

@router.get("/periods/{period_id}/products")
def get_products(period_id: int, session: Session = Depends(get_session)):
    period = session.get(models.Period, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    return clean({"items": [
        {"id": p.id, "product": p.product, "quantity": p.quantity,
         "unit_price": p.unit_price, "amount": Decimal(p.quantity) * Decimal(p.unit_price)}
        for p in sorted(period.products, key=lambda p: p.product)
    ]})


@router.put("/periods/{period_id}/products")
def put_products(period_id: int, payload: ProductsIn, session: Session = Depends(get_session)):
    period = session.get(models.Period, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    prepared = []
    for index, item in enumerate(payload.items):
        if not item.product.strip():
            raise HTTPException(422, f"Fila {index + 1}: el nombre del producto es obligatorio")
        try:
            quantity = parse_amount(item.quantity)
            price = parse_amount(item.unit_price)
        except ValueError as exc:
            raise HTTPException(422, f"Fila {index + 1}: {exc}")
        if quantity < 0 or price < 0:
            raise HTTPException(422, f"Fila {index + 1}: no se admiten valores negativos")
        prepared.append((item.product.strip(), quantity, price))

    session.execute(delete(models.ProductSale).where(models.ProductSale.period_id == period.id))
    for product, quantity, price in prepared:
        session.add(models.ProductSale(period_id=period.id, product=product,
                                       quantity=quantity, unit_price=price))
    models.record_audit(session, "products_sales", period.id, "reemplazar",
                        new_value=str(len(prepared)))
    session.flush()
    return get_products(period_id, session)


@router.get("/periods/{period_id}/industry")
def get_industry(period_id: int, session: Session = Depends(get_session)):
    period = session.get(models.Period, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    return clean({"items": [
        {"id": b.id, "ratio_key": b.ratio_key, "value": b.value, "unit": b.unit}
        for b in sorted(period.benchmarks, key=lambda b: b.ratio_key)
    ]})


@router.put("/periods/{period_id}/industry")
def put_industry(period_id: int, payload: BenchmarksIn, session: Session = Depends(get_session)):
    period = session.get(models.Period, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    from ..engine import RATIO_DEFS

    valid_keys = {definition[0] for definition in RATIO_DEFS}
    prepared = []
    for item in payload.items:
        if item.ratio_key not in valid_keys:
            raise HTTPException(422, f"Razon desconocida: {item.ratio_key}")
        try:
            value = parse_amount(item.value)
        except ValueError as exc:
            raise HTTPException(422, f"{item.ratio_key}: {exc}")
        prepared.append((item.ratio_key, value, item.unit or "veces"))

    session.execute(
        delete(models.IndustryBenchmark).where(models.IndustryBenchmark.period_id == period.id))
    for key, value, unit in prepared:
        session.add(models.IndustryBenchmark(period_id=period.id, ratio_key=key,
                                              value=value, unit=unit))
    models.record_audit(session, "industry_benchmarks", period.id, "reemplazar",
                        new_value=str(len(prepared)))
    session.flush()
    return get_industry(period_id, session)


@router.get("/periods/{period_id}/movements")
def get_movements(period_id: int, session: Session = Depends(get_session)):
    period = session.get(models.Period, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    return clean({"items": [
        {"id": m.id, "account_code": m.account.code, "account_name": m.account.display_name,
         "account_secondary_name": m.account.secondary_name,
         "section": m.section, "movement_type": m.movement_type, "amount": m.amount,
         "non_cash": m.non_cash, "note": m.note}
        for m in sorted(period.movements, key=lambda m: m.id)
    ]})


@router.post("/periods/{period_id}/movements", status_code=201)
def add_movement(period_id: int, payload: MovementIn, session: Session = Depends(get_session)):
    period = _locked_period(session, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    account = store.accounts_by_code(session).get(store.canonical_code(payload.account_code))
    if account is None:
        raise HTTPException(404, "La cuenta del movimiento no existe")
    if not account.allows_balance:
        raise HTTPException(422, "Una cuenta que solo agrupa no admite movimientos")
    if payload.section not in ("operacion", "inversion", "financiamiento"):
        raise HTTPException(422, "Seccion invalida")
    try:
        amount = parse_amount(payload.amount)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    movement_type = payload.movement_type.strip().lower() or "movimiento"
    problem = movement_problem(payload.section, movement_type, amount, payload.non_cash)
    if problem:
        raise HTTPException(422, problem)
    if movement_type == "dividendo" and (payload.section != "financiamiento"
            or not any(t.tag in ("dividendos_por_pagar", "dividendos_declarados") for t in account.tags)):
        raise HTTPException(422, "Registre el pago en Financiamiento con una cuenta de dividendos.")

    movement = models.CashflowMovement(
        period_id=period.id, account_id=account.id, section=payload.section,
        movement_type=movement_type, amount=amount,
        non_cash=payload.non_cash, note=payload.note,
    )
    session.add(movement)
    _invalidate_statements(session, period)
    session.flush()
    session.expire(period, ["movements"])
    models.record_audit(session, "cashflow_movements", movement.id, "crear",
                        new_value=f"{account.code} {payload.section} {amount}")
    return get_movements(period_id, session)


@router.delete("/periods/{period_id}/movements/{movement_id}")
def delete_movement(period_id: int, movement_id: int, session: Session = Depends(get_session)):
    period = _locked_period(session, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    movement = session.get(models.CashflowMovement, movement_id)
    if movement is None or movement.period_id != period_id:
        raise HTTPException(404, "El movimiento no existe")
    session.delete(movement)
    _invalidate_statements(session, period)
    models.record_audit(session, "cashflow_movements", movement_id, "eliminar")
    session.flush()
    session.expire(period, ["movements"])
    return get_movements(period_id, session)


@router.post("/periods/{period_id}/validate")
def mark_validated(period_id: int, session: Session = Depends(get_session)):
    """Marca el periodo como validado solo si todas las conciliaciones estan bien."""
    period = _locked_period(session, period_id)
    if period is None:
        raise HTTPException(404, "El periodo no existe")
    validation = _validation_for(session, period)
    if validation["provisional"]:
        raise HTTPException(422, clean({
            "message": ("No se puede marcar como validado: hay conciliaciones fallidas. "
                        "Los datos quedan guardados como borrador provisional."),
            "validation": validation,
        }))
    period.validated = True
    models.record_audit(session, "periods", period.id, "validar", new_value="validado")
    session.flush()
    return clean({"period": period_dict(period), "validation": validation})

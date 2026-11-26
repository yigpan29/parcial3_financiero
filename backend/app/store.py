"""Puente entre PostgreSQL y el motor financiero.

El backend es la unica fuente de verdad: la interfaz nunca calcula resultados
definitivos por su cuenta.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .engine.dataset import (
    BUCKET_LABELS,
    CASHFLOW_BY_TAG,
    NOMINAL_BUCKETS,
    Account as EngineAccount,
    Balance as EngineBalance,
    CashflowMovement as EngineMovement,
    Dataset,
    Period as EnginePeriod,
    ProductSale as EngineProduct,
)

CODE_RE = re.compile(r"^[1-6](\.\d{1,2})*$")
CANONICAL_RE = re.compile(r"^[1-6](\.\d{1,2})(\.\d{2})*$")

# Rubros que admite cada raiz del catalogo, en el orden en que se ofrecen.
BUCKET_ROOTS = {
    "1": ("activo_corriente", "activo_fijo", "otros_activos"),
    "2": ("pasivo_corriente", "pasivo_largo"),
    "3": ("patrimonio", "cierre_patrimonio"),
    "4": ("ingreso_operativo", "contra_ingreso", "ingreso_no_operativo"),
    "5": ("costo_ventas",),
    "6": ("gasto_operativo", "gasto_no_operativo", "isr"),
}

# Tratamiento de flujo por omision segun el rubro.
CASHFLOW_BY_BUCKET = {
    "activo_corriente": "operacion", "activo_fijo": "inversion",
    "otros_activos": "inversion", "pasivo_corriente": "operacion",
    "pasivo_largo": "financiamiento", "patrimonio": "financiamiento",
    "cierre_patrimonio": "cierre_sin_flujo",
}


def default_cashflow(bucket: Optional[str]) -> Optional[str]:
    """Flujo por omision de un rubro; las cuentas de resultados van a la utilidad."""
    if not bucket:
        return None
    return CASHFLOW_BY_BUCKET.get(bucket, "utilidad_neta" if bucket in NOMINAL_BUCKETS else None)


# --------------------------------------------------------------------------
# Lectura
# --------------------------------------------------------------------------

def code_sort_key(code: str):
    """Orden numerico y jerarquico por segmento.

    El orden alfabetico del texto coloca '6.10' antes de '6.5'; el catalogo se
    presenta y se recorre siempre con esta clave.
    """
    return [(0, int(part)) if part.isdigit() else (1, part) for part in (code or "").split(".")]


def all_accounts(session: Session) -> List[models.Account]:
    """Catalogo completo ordenado numerica y jerarquicamente por codigo."""
    rows = list(session.scalars(select(models.Account)))
    rows.sort(key=lambda account: code_sort_key(account.code))
    return rows


def accounts_by_code(session: Session) -> Dict[str, models.Account]:
    return {a.code: a for a in all_accounts(session)}


def to_engine_account(account: models.Account, parent_code: Optional[str]) -> EngineAccount:
    return EngineAccount(
        id=account.id,
        code=account.code,
        name=account.name,
        alias=account.alias,
        is_group=account.is_group,
        nature=account.nature,
        is_contra=account.is_contra,
        report_bucket=account.report_bucket,
        cashflow_bucket=account.cashflow_bucket,
        tags=tuple(account.tag_list),
        parent_code=parent_code,
        active=account.active,
        mapping_confirmed=account.mapping_confirmed,
        origin=account.origin,
        case_number=account.case_number,
        allows_children=account.allows_children,
        balance_scope=account.balance_scope,
        needs_review=account.needs_review,
        note=account.note,
        previous_code=account.previous_code,
    )


def engine_accounts(session: Session) -> List[EngineAccount]:
    rows = all_accounts(session)
    by_id = {a.id: a.code for a in rows}
    return [to_engine_account(a, by_id.get(a.parent_id) if a.parent_id else None) for a in rows]


def base_scenario(session: Session) -> models.Scenario:
    scenario = session.scalars(
        select(models.Scenario).where(models.Scenario.is_base.is_(True))).first()
    if scenario is None:
        raise LookupError("No existe el escenario base")
    return scenario


def get_scenario(session: Session, scenario_id: Optional[int]) -> models.Scenario:
    if scenario_id is None:
        return base_scenario(session)
    scenario = session.get(models.Scenario, scenario_id)
    if scenario is None:
        raise LookupError(f"El escenario {scenario_id} no existe")
    return scenario


def get_period(session: Session, scenario_id: int, year: int) -> models.Period:
    period = session.scalars(
        select(models.Period).where(
            models.Period.scenario_id == scenario_id, models.Period.year == year)
    ).first()
    if period is None:
        raise LookupError(f"El periodo {year} no existe en el escenario {scenario_id}")
    return period


def load_dataset(session: Session, scenario_id: int) -> Dataset:
    """Construye el Dataset del motor para un escenario completo."""
    accounts = engine_accounts(session)
    code_by_id = {a.id: a.code for a in all_accounts(session)}

    periods: List[EnginePeriod] = []
    rows = session.scalars(
        select(models.Period).where(models.Period.scenario_id == scenario_id)
        .order_by(models.Period.year)
    )
    for period in rows:
        balances = {}
        for balance in period.balances:
            code = code_by_id.get(balance.account_id)
            if code is None:
                continue
            balances[code] = EngineBalance(
                code=code, debit=Decimal(balance.debit), credit=Decimal(balance.credit))
        periods.append(EnginePeriod(
            id=period.id,
            year=period.year,
            input_type=period.input_type,
            label=period.label,
            tax_rate=Decimal(period.tax_rate),
            shares=int(period.shares),
            par_value=None if period.par_value is None else Decimal(period.par_value),
            commercial_days=int(period.commercial_days),
            credit_sales_fraction=Decimal(period.credit_sales_fraction),
            dividends_declared_param=(
                None if period.dividends_declared is None
                else Decimal(period.dividends_declared)),
            market_price=None if period.market_price is None else Decimal(period.market_price),
            no_asset_disposals=period.no_asset_disposals,
            balances=balances,
            products=[
                EngineProduct(product=p.product, quantity=Decimal(p.quantity),
                              unit_price=Decimal(p.unit_price))
                for p in period.products
            ],
            industry={b.ratio_key: Decimal(b.value) for b in period.benchmarks},
            movements=[
                EngineMovement(
                    account_code=code_by_id.get(m.account_id, ""),
                    section=m.section,
                    movement_type=m.movement_type,
                    amount=Decimal(m.amount),
                    non_cash=m.non_cash,
                    note=m.note,
                )
                for m in period.movements
            ],
        ))
    return Dataset(accounts, periods)


# --------------------------------------------------------------------------
# Catalogo: codigos, sugerencias y creacion validada (RF-01A, RF-02)
# --------------------------------------------------------------------------

def canonical_code(raw: str) -> str:
    code = (raw or "").strip()
    while code.endswith("."):
        code = code[:-1]
    if CODE_RE.fullmatch(code):
        parts = code.split(".")
        code = ".".join(str(int(part)) if index < 2 else f"{int(part):02d}"
                        for index, part in enumerate(parts))
    return code


def validate_code(code: str) -> List[dict]:
    errors = []
    if not code:
        errors.append({"field": "code", "message": "El codigo es obligatorio."})
        return errors
    if not CODE_RE.match(code):
        errors.append({
            "field": "code",
            "message": ("Codigo invalido. Use raiz 1 a 6 y segmentos numericos separados "
                        "por punto, por ejemplo 1.1.05.04."),
        })
    return errors


def classify_code(session: Session, code: str) -> dict:
    """Deduce jerarquia, padre, naturaleza y rubro a partir del catalogo."""
    code = canonical_code(code)
    by_code = accounts_by_code(session)
    by_id = {a.id: a for a in by_code.values()}
    segments = code.split(".")
    parent_code = ".".join(segments[:-1]) if len(segments) > 1 else None
    parent = by_code.get(parent_code) if parent_code else None
    root = by_code.get(segments[0])

    # Rubro heredado del ancestro mas cercano que lo tenga definido.
    inherited = None
    probe = parent
    while probe is not None:
        if probe.report_bucket:
            inherited = probe.report_bucket
            break
        probe = by_id.get(probe.parent_id) if probe.parent_id else None

    # Se usan coincidencias de la familia, nunca un hermano arbitrario.
    sibling_bucket = None
    family = []
    family_buckets: List[str] = []
    if parent is not None:
        family = [a for a in by_code.values() if a.active and not a.is_group
                  and a.code.startswith(parent.code + ".")]
        family_buckets = sorted({
            candidate.report_bucket for candidate in family if candidate.report_bucket
        })
        if len(family_buckets) == 1:
            sibling_bucket = family_buckets[0]
    # Si la familia reparte sus cuentas en varios rubros, el codigo no basta
    # para saber en cual cae la cuenta nueva: no se adivina, se pide elegir.
    ambiguous = inherited is None and len(family_buckets) > 1

    section = ".".join(segments[:2])
    section_buckets = {
        "1.1": "activo_corriente", "1.2": "activo_fijo", "1.3": "otros_activos",
        "2.1": "pasivo_corriente", "2.2": "pasivo_largo",
        "6.3": "gasto_no_operativo", "6.7": "gasto_no_operativo",
    }
    root_buckets = {"1": "otros_activos", "2": "pasivo_corriente", "3": "patrimonio",
                    "4": "ingreso_operativo", "5": "costo_ventas", "6": "gasto_operativo"}
    if inherited:
        bucket, bucket_source = inherited, "herencia"
    elif sibling_bucket:
        bucket, bucket_source = sibling_bucket, "hermanos"
    elif ambiguous:
        bucket, bucket_source = None, "ambiguo"
    elif section_buckets.get(section):
        bucket, bucket_source = section_buckets[section], "seccion"
    else:
        bucket, bucket_source = root_buckets.get(segments[0]), "raiz"
    # Rubros que el usuario puede elegir: los que ya usa el grupo y, despues,
    # el resto de los que admite la raiz.
    root_choices = BUCKET_ROOTS.get(segments[0], ())
    bucket_choices = ([b for b in family_buckets if b in root_choices]
                      + [b for b in root_choices if b not in family_buckets]) if ambiguous else []
    source = parent if parent and not parent.is_group else None
    tags = (list(source.tag_list) if source else
            sorted(set.intersection(*(set(a.tag_list) for a in family))) if family else [])
    flows = {a.cashflow_bucket for a in family if a.cashflow_bucket}
    cashflow = source.cashflow_bucket if source else next(iter(flows)) if len(flows) == 1 else None
    if ambiguous:
        # El flujo depende del rubro que se elija: se completa despues.
        cashflow = None
    if not cashflow:
        cashflow = next((CASHFLOW_BY_TAG[t] for t in tags if t in CASHFLOW_BY_TAG), None)
    if not cashflow:
        cashflow = default_cashflow(bucket)
    normal_nature = "deudora" if segments[0] in ("1", "5", "6") else "acreedora"
    natures = {a.nature for a in family}
    nature = source.nature if source else next(iter(natures)) if len(natures) == 1 else normal_nature
    path = []
    for index in range(1, len(segments)):
        ancestor = by_code.get(".".join(segments[:index]))
        if ancestor:
            path.append({"code": ancestor.code, "name": ancestor.display_name})
    return {
        "code": code,
        "level": len(segments),
        "parent_code": parent_code,
        "parent_name": parent.display_name if parent else None,
        "parent_secondary_name": parent.secondary_name if parent else None,
        "parent_exists": parent is not None,
        "parent_is_group": bool(parent and parent.is_group),
        # Una cuenta general admite subcuentas sin dejar de recibir saldos: lo
        # que decide si se puede crear la subcuenta es allows_children, no
        # is_group (seccion 2 del encargo).
        "parent_allows_children": bool(parent and parent.allows_children),
        "parent_kind": parent.kind if parent else None,
        "root_code": segments[0],
        "root_name": root.display_name if root else None,
        "nature": nature,
        "is_contra": nature != normal_nature,
        "report_bucket": bucket,
        # ambiguo: el grupo usa varios rubros y el usuario debe elegir uno.
        "bucket_source": bucket_source,
        "bucket_ambiguous": ambiguous,
        "bucket_options": family_buckets if ambiguous else [],
        "bucket_choices": bucket_choices,
        "cashflow_bucket": cashflow,
        "suggested_tags": tags,
        "path": path,
        "canonical_ok": bool(CANONICAL_RE.match(code)),
        "exists": code in by_code,
        "existing_name": by_code[code].display_name if code in by_code else None,
        "existing_allows_balance": by_code[code].allows_balance if code in by_code else False,
    }


def _code_of(session: Session, account_id: int) -> Optional[str]:
    account = session.get(models.Account, account_id)
    return account.code if account else None


def suggest_next_code(session: Session, prefix: str) -> dict:
    """Siguiente codigo disponible dentro del grupo indicado (decision 2).

    Se sugiere el codigo siguiente al mayor en uso, nunca un codigo que acaba
    de quedar libre por la recodificacion: reutilizarlo confundiria dos cuentas
    distintas. Los huecos de la numeracion se devuelven aparte en
    ``codigos_libres`` para que la interfaz pueda ofrecerlos de forma explicita.
    """
    prefix = canonical_code(prefix)
    by_code = accounts_by_code(session)
    group = by_code.get(prefix)
    if group is None:
        return {"prefix": prefix, "found": False,
                "message": f"El grupo {prefix} no existe en el catalogo."}

    children = [a for a in by_code.values() if a.parent_id == group.id]
    subgroups = [
        {"code": a.code, "name": a.display_name, "secondary_name": a.secondary_name,
         "is_group": a.is_group, "kind": a.kind}
        for a in sorted(children, key=lambda a: code_sort_key(a.code))
        if a.allows_children
    ]
    # Ancho del segmento: un digito en el segundo nivel (1.1, 6.10) y dos a
    # partir del tercero (1.1.05). El numero manda, no el texto: en el grupo 6
    # el ultimo codigo es 6.10 y el siguiente es 6.11, no 6.07.
    dotted = prefix.count(".") >= 1
    width = 2 if dotted else 1
    used = set()
    highest = 0
    for child in children:
        last = child.code.rsplit(".", 1)[-1]
        if last.isdigit():
            if dotted:
                width = max(width, len(last))
            highest = max(highest, int(last))
            used.add(int(last))
    suggestion = f"{prefix}.{str(highest + 1).zfill(width)}"
    free = [f"{prefix}.{str(n).zfill(width)}"
            for n in range(1, highest + 1) if n not in used]
    return {
        "prefix": prefix,
        "found": True,
        "group_name": group.display_name,
        "group_secondary_name": group.secondary_name,
        "group_is_group": group.is_group,
        "group_kind": group.kind,
        "group_allows_children": group.allows_children,
        "root_name": by_code.get(prefix.split(".")[0]).display_name if prefix.split(".")[0] in by_code else None,
        "nature": "deudora" if prefix.split(".")[0] in ("1", "5", "6") else "acreedora",
        "children": len(children),
        "subgroups": subgroups,
        "suggested_code": suggestion,
        "codigos_libres": free,
        "message": (
            f"Siguiente codigo disponible en {prefix} ({group.display_name})."
            if group.allows_children else
            f"{prefix} es una cuenta especifica sin subcuentas. Puede convertirse en "
            "cuenta general para admitir subcuentas sin perder su saldo directo."
        ),
    }


def validate_new_account(session: Session, payload: dict) -> Tuple[List[dict], dict]:
    """Valida en backend la creacion de una cuenta (RF-02)."""
    errors: List[dict] = []
    code = canonical_code(payload.get("code", ""))
    errors += validate_code(code)
    name = (payload.get("name") or "").strip()
    if not name:
        errors.append({"field": "name", "message": "El nombre es obligatorio."})

    if errors:
        return errors, {}

    classification = classify_code(session, code)
    by_code = accounts_by_code(session)

    if code in by_code:
        existing = by_code[code]
        errors.append({
            "field": "code",
            "message": (f"El codigo {code} ya existe ({existing.display_name}). "
                        "Seleccione esa cuenta en el buscador en lugar de crear otra."),
            "existing_account": {"code": existing.code, "name": existing.display_name},
        })
        return errors, classification

    if classification["parent_code"] is None:
        errors.append({
            "field": "code",
            "message": ("Una cuenta imputable requiere al menos dos niveles; las raices "
                        "1 a 6 son grupos del catalogo."),
        })
    elif not classification["parent_exists"]:
        errors.append({
            "field": "code",
            "message": (f"El grupo padre {classification['parent_code']} no existe. "
                        "Use el codigo de un grupo existente para ubicar la cuenta."),
        })
    elif not classification["parent_allows_children"]:
        # La cuenta padre es especifica. No se la convierte en silencio: la
        # conversion a cuenta general es explicita y conserva su saldo directo.
        if payload.get("convert_parent_to_general"):
            classification["convert_parent_to_general"] = classification["parent_code"]
        else:
            errors.append({
                "field": "code",
                "message": (f"{classification['parent_code']} es una cuenta especifica y no "
                            "admite subcuentas. Puede convertirla en cuenta general, que "
                            "conserva su saldo directo y admite subcuentas, marcando la "
                            "opcion correspondiente; no se crean subcuentas innecesarias "
                            "solo para poder capturar un saldo."),
            })

    is_group = bool(payload.get("is_group"))
    bucket = payload.get("report_bucket") or classification["report_bucket"]
    if not is_group and not bucket:
        if classification.get("bucket_ambiguous"):
            options = classification["bucket_options"]
            labels = ", ".join(BUCKET_LABELS.get(b, b) for b in options)
            errors.append({
                "field": "report_bucket",
                "message": (f"Las cuentas de {classification['parent_code']} usan mas de un "
                            f"rubro ({labels}): elija el rubro de la cuenta nueva."),
                "options": classification["bucket_choices"],
            })
        else:
            errors.append({
                "field": "report_bucket",
                "message": ("No se pudo deducir el rubro financiero desde el catalogo: "
                            "indiquelo para poder calcular los reportes."),
            })

    root = code.split(".")[0]
    expected_nature = "deudora" if root in ("1", "5", "6") else "acreedora"
    contra = payload.get("is_contra")
    if contra is None:
        contra = classification["is_contra"]
    nature = payload.get("nature") or (
        ("acreedora" if expected_nature == "deudora" else "deudora") if contra else expected_nature)
    if nature not in ("deudora", "acreedora"):
        errors.append({"field": "nature", "message": "Naturaleza invalida."})

    if bucket and bucket not in BUCKET_ROOTS.get(root, ()):
        errors.append({
            "field": "report_bucket",
            "message": (f"El rubro {bucket} no es compatible con la raiz {root} "
                        f"({classification['root_name']})."),
        })

    # Los ajustes explicitos prevalecen sobre la propuesta del codigo.
    tags = list(payload["tags"] if payload.get("tags") is not None
                else classification["suggested_tags"])
    cashflow = payload.get("cashflow_bucket") or None
    if not cashflow:
        for tag in tags:
            if tag in CASHFLOW_BY_TAG:
                cashflow = CASHFLOW_BY_TAG[tag]
                break
    if not cashflow and bucket == classification["report_bucket"]:
        cashflow = classification["cashflow_bucket"]
    if not cashflow:
        # Rubro elegido por el usuario (o ajustado): flujo por omision del rubro.
        cashflow = default_cashflow(bucket)

    allows_children = bool(payload.get("allows_children")) or is_group
    scope = payload.get("balance_scope")
    if is_group:
        scope = None
    elif allows_children and not scope:
        # Cuenta general nueva: hasta que se indique el alcance del saldo
        # propio, la validacion avisa de la posible doble contabilizacion.
        scope = "indeterminado"
    classification["resolved"] = {
        "nature": nature,
        "is_contra": nature != expected_nature,
        "report_bucket": bucket,
        "cashflow_bucket": cashflow,
        "is_group": is_group,
        "allows_children": allows_children,
        "balance_scope": scope,
        "tags": tags,
        "mapping_confirmed": is_group or bool(bucket and cashflow),
        "kind": "grupo" if is_group else ("general" if allows_children else "especifica"),
    }
    return errors, classification


def create_account(session: Session, payload: dict, classification: dict) -> models.Account:
    resolved = classification["resolved"]
    by_code = accounts_by_code(session)
    parent = by_code.get(classification["parent_code"]) if classification["parent_code"] else None
    tags = resolved.get("tags") or payload.get("tags") or []

    account = models.Account(
        code=canonical_code(payload["code"]),
        name=payload["name"].strip(),
        alias=(payload.get("alias") or None),
        parent_id=parent.id if parent else None,
        is_group=resolved["is_group"],
        allows_children=resolved["allows_children"],
        balance_scope=resolved["balance_scope"],
        nature=resolved["nature"],
        is_contra=resolved["is_contra"],
        report_bucket=resolved["report_bucket"],
        cashflow_bucket=resolved["cashflow_bucket"],
        active=True,
        mapping_confirmed=resolved["mapping_confirmed"],
        origin="personalizada",
    )
    session.add(account)

    # Conversion explicita de la cuenta padre especifica en cuenta general:
    # conserva su saldo directo y pasa a admitir subcuentas.
    converted = classification.get("convert_parent_to_general")
    if converted and parent is not None and not parent.allows_children:
        parent.allows_children = True
        if not parent.balance_scope:
            parent.balance_scope = "indeterminado"
        models.record_audit(session, "accounts", parent.id, "editar",
                            field="allows_children", old_value=False, new_value=True,
                            context=("conversion a cuenta general al crear la subcuenta "
                                     f"{account.code}"))
    session.flush()
    for tag in sorted(set(tags)):
        session.add(models.AccountTag(account_id=account.id, tag=tag))
    models.record_audit(session, "accounts", account.id, "crear",
                        new_value=f"{account.code} {account.name}",
                        context="creacion manual desde captura de datos")
    session.flush()
    return account


def account_has_history(session: Session, account: models.Account) -> bool:
    used = session.scalars(
        select(models.Balance.id).where(models.Balance.account_id == account.id).limit(1)).first()
    if used:
        return True
    moved = session.scalars(
        select(models.CashflowMovement.id)
        .where(models.CashflowMovement.account_id == account.id).limit(1)).first()
    return bool(moved)

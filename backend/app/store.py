"""Puente entre PostgreSQL y el motor financiero.

El backend es la unica fuente de verdad: la interfaz nunca calcula resultados
definitivos por su cuenta.
"""

from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .engine.account_rules import (
    BUCKET_ROOTS, CASHFLOWS_BY_BUCKET, prepare_account_patch,
    tag_cashflow, validate_account_mapping,
)
from .engine.account_codes import (
    CANONICAL_RE, canonical_code, next_child_codes, validate_code, validate_new_account_code,
    validate_new_group_code,
)
from .engine.dataset import (
    BUCKET_LABELS,
    NOMINAL_BUCKETS,
    Account as EngineAccount,
    Balance as EngineBalance,
    CashflowMovement as EngineMovement,
    Dataset,
    Period as EnginePeriod,
    ProductSale as EngineProduct,
)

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

def reserved_account_codes(session: Session) -> set[str]:
    """Conserva identidades de migraciones, codigos anteriores y auditoria."""
    from .seedload import migration_plan

    reserved = set()

    def add(raw):
        code = canonical_code(raw or "")
        if code and not validate_code(code):
            reserved.add(code)

    def visit(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in ("from", "to", "codigo_anterior", "codigo_nuevo") and isinstance(child, str):
                    add(child)
                else:
                    visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(migration_plan())
    for previous in session.scalars(select(models.Account.previous_code)):
        add(previous)
    for row in session.scalars(select(models.AuditLog).where(models.AuditLog.entity == "accounts")):
        if row.field == "code" or row.action == "eliminar":
            add(row.old_value)
            if row.field == "code":
                add(row.new_value)
        elif row.action == "crear" and row.new_value:
            add(row.new_value.split(" ", 1)[0])
    return reserved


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
        if probe.report_bucket and probe.mapping_confirmed and not probe.needs_review:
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
        conclusive_family = all(
            candidate.mapping_confirmed and not candidate.needs_review for candidate in family)
        if len(family_buckets) == 1 and conclusive_family:
            sibling_bucket = family_buckets[0]
    # Si la familia reparte sus cuentas en varios rubros, el codigo no basta
    # para saber en cual cae la cuenta nueva: no se adivina, se pide elegir.
    unknown_custom_group = bool(
        parent and parent.origin == "personalizada" and inherited is None
        and sibling_bucket is None and len(BUCKET_ROOTS.get(segments[0], ())) > 1)
    ambiguous = inherited is None and (len(family_buckets) > 1 or unknown_custom_group)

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
    source = parent if (parent and not parent.is_group and parent.mapping_confirmed
                        and not parent.needs_review) else None
    trusted_family = bool(family) and all(a.mapping_confirmed and not a.needs_review for a in family)
    tags = (list(source.tag_list) if source else
            sorted(set.intersection(*(set(a.tag_list) for a in family))) if trusted_family else [])
    flows = {a.cashflow_bucket for a in family if a.cashflow_bucket}
    cashflow = source.cashflow_bucket if source else next(iter(flows)) if len(flows) == 1 and trusted_family else None
    if ambiguous:
        # El flujo depende del rubro que se elija: se completa despues.
        cashflow = None
        tags = []
    if not cashflow:
        cashflow = tag_cashflow(tags)
    pending_parent = bool(parent and not parent.is_group and (parent.needs_review or not parent.mapping_confirmed))
    flow_ambiguous = not ambiguous and source is None and (len(flows) > 1 or pending_parent) and not cashflow
    if not cashflow and not flow_ambiguous:
        cashflow = default_cashflow(bucket)
    normal_nature = "deudora" if segments[0] in ("1", "5", "6") else "acreedora"
    natures = {a.nature for a in family}
    nature = source.nature if source else next(iter(natures)) if len(natures) == 1 and trusted_family else normal_nature
    review_sources = []
    probe = parent
    while probe is not None:
        if not probe.is_group and (probe.needs_review or not probe.mapping_confirmed):
            review_sources.append({"code": probe.code, "name": probe.display_name, "note": probe.note})
        probe = by_id.get(probe.parent_id) if probe.parent_id else None
    review_sources += [{"code": a.code, "name": a.display_name, "note": a.note}
                       for a in family if a.needs_review or not a.mapping_confirmed]
    review_reasons = []
    if review_sources:
        review_reasons.append("La jerarquia contiene cuentas con clasificacion pendiente. Revise rubro, flujo y etiquetas.")
    if nature != normal_nature:
        review_reasons.append("La propuesta hereda una contracuenta. Confirme que la nueva cuenta tambien corrige ese concepto.")
    if bucket_source in ("seccion", "raiz") and len(BUCKET_ROOTS.get(segments[0], ())) > 1:
        review_reasons.append("El rubro se propone por una regla general, sin una familia confirmada.")
    path = []
    for index in range(1, len(segments)):
        ancestor = by_code.get(".".join(segments[:index]))
        if ancestor:
            path.append({"code": ancestor.code, "name": ancestor.display_name})
    result = {
        "code": code,
        "level": len(segments),
        "parent_code": parent_code,
        "parent_name": parent.display_name if parent else None,
        "parent_secondary_name": parent.secondary_name if parent else None,
        "parent_exists": parent is not None,
        "hierarchy_active": all(
            by_code.get(".".join(segments[:index])) is not None
            and by_code[".".join(segments[:index])].active
            for index in range(1, len(segments))),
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
        "bucket_reason": "grupo_sin_clasificacion" if unknown_custom_group and len(family_buckets) <= 1 else "varios_rubros" if ambiguous else None,
        "bucket_options": family_buckets if ambiguous else [],
        "bucket_choices": bucket_choices,
        "cashflow_bucket": cashflow,
        "flow_ambiguous": flow_ambiguous,
        "flow_options": list(CASHFLOWS_BY_BUCKET.get(bucket, ())),
        "review_reasons": review_reasons,
        "review_sources": review_sources,
        "code_reserved": code not in by_code and code in reserved_account_codes(session),
        "suggested_tags": tags,
        "path": path,
        "canonical_ok": bool(CANONICAL_RE.match(code)),
        "exists": code in by_code,
        "existing_name": by_code[code].display_name if code in by_code else None,
        "existing_allows_balance": by_code[code].allows_balance if code in by_code else False,
    }
    result["token"] = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
    return result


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
    reserved = reserved_account_codes(session)
    historical_children = {code for code in reserved if code.startswith(prefix + ".")
                           and code.count(".") == prefix.count(".") + 1}
    suggestion, free = next_child_codes(prefix, {a.code for a in children} | historical_children)
    at_max_depth = prefix.count(".") >= 3
    parts = prefix.split(".")
    hierarchy_active = all(
        by_code.get(".".join(parts[:index])) is not None
        and by_code[".".join(parts[:index])].active
        for index in range(1, len(parts) + 1))
    if not hierarchy_active:
        suggestion, free = None, []
        message = f"{prefix} o uno de sus grupos esta inactivo: seleccione una jerarquia activa."
    elif at_max_depth:
        message = "El codigo ya tiene cuatro segmentos: no admite otro nivel."
    elif suggestion is None:
        message = (f"{prefix} llego al segmento 99. Puede elegir expresamente un codigo "
                   "libre de la lista; no se reutilizan huecos automaticamente." if free else
                   f"{prefix} no tiene numeros disponibles entre 01 y 99. Elija otra cuenta principal.")
    elif not group.allows_children:
        message = (f"{prefix} es una cuenta especifica. Debe habilitar sus subcuentas "
                   "expresamente para crear la cuenta nueva; conserva su saldo directo.")
    else:
        message = f"Siguiente codigo disponible en {prefix} ({group.display_name})."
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
        "exhausted": suggestion is None and not at_max_depth and hierarchy_active,
        "at_max_depth": at_max_depth,
        "codigos_libres": free,
        "codigos_reservados": sorted(historical_children - {a.code for a in children}, key=code_sort_key),
        "message": message,
    }


def validate_new_account(session: Session, payload: dict, *, group_creation: bool = False) -> Tuple[List[dict], dict]:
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
    if payload.get("classification_token") and payload["classification_token"] != classification["token"]:
        errors.append({"field": "classification_token", "message": (
            "La propuesta cambio mientras editaba la cuenta. Actualice la clasificacion y revise los campos antes de guardar.")})
        return errors, classification

    if code in by_code:
        existing = by_code[code]
        errors.append({
            "field": "code",
            "message": (f"El codigo {code} ya existe ({existing.display_name}). "
                        "Seleccione esa cuenta en el buscador en lugar de crear otra."),
            "existing_account": {"code": existing.code, "name": existing.display_name},
        })
        return errors, classification

    errors += validate_new_group_code(code) if group_creation else validate_new_account_code(code)
    if classification["code_reserved"]:
        errors.append({"field": "code", "message": (
            f"El codigo {code} esta reservado por su historial. Use el siguiente codigo disponible.")})
    if not group_creation and payload.get("is_group"):
        errors.append({"field": "is_group", "message": (
            "Los agrupadores se crean expresamente desde Crear grupo, con dos o tres segmentos.")})
    if not classification["hierarchy_active"] and classification["parent_exists"]:
        errors.append({"field": "code", "message": (
            "La cuenta principal o uno de sus grupos esta inactivo. "
            "Seleccione una jerarquia activa.")})

    if classification["parent_code"] is None:
        errors.append({
            "field": "code",
            "message": ("Una cuenta nueva requiere cuatro segmentos; las raices "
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
            message = (f"La cuenta principal {classification['parent_code']} todavia no tiene "
                       "una familia con clasificacion concluyente: elija el rubro de la cuenta nueva."
                       if classification.get("bucket_reason") == "grupo_sin_clasificacion" else
                       f"Las cuentas de {classification['parent_code']} usan mas de un "
                       f"rubro ({labels}): elija el rubro de la cuenta nueva.")
            errors.append({
                "field": "report_bucket",
                "message": message,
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
        contra = bucket == "contra_ingreso" or classification["is_contra"]
    nature = payload.get("nature") or (
        ("acreedora" if expected_nature == "deudora" else "deudora") if contra else expected_nature)
    # Los ajustes explicitos prevalecen sobre la propuesta del codigo.
    tags = list(payload["tags"] if payload.get("tags") is not None
                else classification["suggested_tags"])
    if payload.get("tags") is None and bucket != classification["report_bucket"]:
        tags = []
    cashflow = payload.get("cashflow_bucket") or None
    if not cashflow:
        cashflow = tag_cashflow(tags)
    if not cashflow and bucket == classification["report_bucket"]:
        cashflow = classification["cashflow_bucket"]
    choose_flow = classification["flow_ambiguous"] or (
        bucket != classification["report_bucket"] and len(CASHFLOWS_BY_BUCKET.get(bucket, ())) > 1)
    if not cashflow and not choose_flow:
        # Rubro elegido por el usuario (o ajustado): flujo por omision del rubro.
        cashflow = default_cashflow(bucket)
    if not is_group and choose_flow and not cashflow:
        errors.append({"field": "cashflow_bucket", "message": (
            "Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta."),
            "options": list(CASHFLOWS_BY_BUCKET.get(bucket, ()))})
    if not group_creation and payload.get("allows_children"):
        errors.append({"field": "allows_children", "message": (
            "Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos.")})

    allows_children = bool(payload.get("allows_children")) or is_group
    scope = payload.get("balance_scope")
    if is_group:
        scope = None
    elif allows_children and not scope:
        # Cuenta general nueva: hasta que se indique el alcance del saldo
        # propio, la validacion avisa de la posible doble contabilizacion.
        scope = "indeterminado"
    resolved_contra = nature != expected_nature
    if payload.get("is_contra") is not None:
        resolved_contra = bool(contra)
    classification["resolved"] = {
        "nature": nature,
        "is_contra": resolved_contra,
        "report_bucket": bucket,
        "cashflow_bucket": cashflow,
        "is_group": is_group,
        "allows_children": allows_children,
        "balance_scope": scope,
        "tags": tags,
        "mapping_confirmed": is_group or bool(bucket and cashflow) and (
            not classification["review_reasons"] or bool(payload.get("classification_reviewed"))),
        "needs_review": bool(classification["review_reasons"]) and not payload.get("classification_reviewed", False),
        "note": " ".join(dict.fromkeys(
            source["note"] for source in classification["review_sources"] if source["note"])) or None,
        "kind": "grupo" if is_group else ("general" if allows_children else "especifica"),
    }
    if group_creation:
        # Los padres definen la jerarquia, no una partida financiera. El
        # mapeo se resolvera para cada subcuenta que realmente reciba saldo.
        classification["resolved"].update({
            "nature": expected_nature, "is_contra": False, "is_group": True,
            "allows_children": True, "balance_scope": None,
            "report_bucket": None, "cashflow_bucket": None, "tags": [],
            "mapping_confirmed": True, "kind": "grupo",
            "needs_review": False, "note": None,
        })
    errors += validate_account_mapping(code, {"name": name, **classification["resolved"]})
    return errors, classification


def validate_new_group(session: Session, payload: dict) -> Tuple[List[dict], dict]:
    return validate_new_account(session, {**payload, "is_group": True}, group_creation=True)


def lock_account_hierarchy(session: Session, code: str, *, include_self: bool = False) -> None:
    """Serializa altas y ediciones concurrentes de los padres existentes."""
    parts = canonical_code(code).split(".")
    ancestors = [".".join(parts[:index]) for index in range(1, len(parts) + int(include_self))]
    if ancestors:
        list(session.scalars(select(models.Account).where(models.Account.code.in_(ancestors))
                             .order_by(models.Account.code).with_for_update(of=models.Account)
                             .execution_options(populate_existing=True)))


def validate_account_patch(account: models.Account, changes: dict) -> Tuple[dict, List[dict]]:
    current = {field: getattr(account, field) for field in (
        "name", "is_group", "nature", "is_contra", "report_bucket", "cashflow_bucket",
        "mapping_confirmed", "allows_children", "balance_scope",
    )}
    current["tags"] = account.tag_list
    data, errors = prepare_account_patch(account.code, current, changes)
    if data.get("allows_children") and account.code.count(".") >= 3:
        errors.append({"field": "allows_children", "message": "El ultimo nivel no admite subcuentas."})
    if account.is_group and data.get("allows_children") is False:
        errors.append({"field": "allows_children", "message": "Un agrupador debe admitir subcuentas."})
    return data, errors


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
        needs_review=resolved["needs_review"],
        note=resolved["note"],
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
                        context="creacion manual desde captura de datos; " + json.dumps({
                            "clasificacion": resolved,
                            "revision_explicita": bool(payload.get("classification_reviewed")),
                            "origen_rubro": classification["bucket_source"],
                        }, ensure_ascii=False, sort_keys=True))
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

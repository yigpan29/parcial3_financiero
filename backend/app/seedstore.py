"""Carga inicial y restablecimiento desde los seeds inmutables.

La carga es transaccional e idempotente: reiniciar no duplica cuentas ni
sobrescribe las ediciones del usuario. El restablecimiento solo toca el
escenario base del caso Altamira y nunca borra el volumen de datos.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import models
from .seedload import code_sort_key, seed_payload

BASE_SCENARIO_NAME = "Caso base Altamira"


class SeedError(RuntimeError):
    pass


# --------------------------------------------------------------------------
# Catalogo
# --------------------------------------------------------------------------

def _seed_accounts() -> List[dict]:
    """Filas del catalogo de los seeds, en orden numerico y jerarquico."""
    payload = seed_payload()
    return sorted(
        payload["catalog_original"]["accounts"] + payload["catalog_altamira"]["accounts"],
        key=lambda row: code_sort_key(row["code"]),
    )


def _apply_seed_fields(account: models.Account, row: dict) -> None:
    account.name = row["name"]
    account.alias = row.get("alias")
    account.is_group = row["is_group"]
    account.allows_children = row.get("allows_children", row["is_group"])
    account.balance_scope = row.get("balance_scope")
    account.nature = row["nature"]
    account.is_contra = row.get("is_contra", False)
    account.report_bucket = row.get("report_bucket")
    account.cashflow_bucket = row.get("cashflow_bucket")
    account.active = row.get("active", True)
    account.mapping_confirmed = row.get("mapping_confirmed", False)
    account.needs_review = row.get("needs_review", False)
    account.note = row.get("note")
    account.origin = row.get("origin", "excel_original")
    account.source_code = row.get("source_code")
    account.source_sheet = row.get("source_sheet")
    account.source_row = row.get("source_row")
    account.case_number = row.get("case_number")
    account.previous_code = row.get("previous_code")


def upsert_catalog(session: Session, *, restore: bool = False) -> dict:
    """Inserta el catalogo completo. Con restore=True devuelve los campos de
    mapeo de las cuentas del seed a su estado original."""
    rows = _seed_accounts()
    existing = {a.code: a for a in session.scalars(select(models.Account))}
    created = 0
    restored = 0

    for row in rows:
        account = existing.get(row["code"])
        if account is None:
            account = models.Account(code=row["code"])
            session.add(account)
            existing[row["code"]] = account
            created += 1
        elif not restore:
            continue
        else:
            restored += 1
        _apply_seed_fields(account, row)
    session.flush()

    # Segunda pasada: jerarquia y etiquetas.
    by_code = {a.code: a for a in session.scalars(select(models.Account))}
    for row in rows:
        account = by_code[row["code"]]
        parent_code = row.get("parent_code")
        if parent_code:
            parent = by_code.get(parent_code)
            if parent is None:
                raise SeedError(f"El padre {parent_code} de {row['code']} no existe en el seed")
            account.parent_id = parent.id
        current = {t.tag for t in account.tags}
        wanted = set(row.get("tags") or ())
        if current != wanted:
            session.execute(
                delete(models.AccountTag).where(models.AccountTag.account_id == account.id))
            for tag in sorted(wanted):
                session.add(models.AccountTag(account_id=account.id, tag=tag))
    session.flush()
    return {"creadas": created, "restauradas": restored, "total_seed": len(rows)}


# --------------------------------------------------------------------------
# Escenario base, periodos y saldos
# --------------------------------------------------------------------------

def load_case_data(session: Session, scenario: models.Scenario) -> dict:
    payload = seed_payload()
    by_code = {a.code: a for a in session.scalars(select(models.Account))}
    industry = payload["industry"]
    industry_years = set(industry["applies_to_years"])

    products: Dict[int, list] = {}
    for row in payload["parameters"]["products_sales"]:
        products.setdefault(row["year"], []).append(row)

    balances_by_year = {block["year"]: block for block in payload["balances"]}
    report = {"periodos": [], "cuentas_con_saldo": 0}

    for row in payload["parameters"]["periods"]:
        year = row["year"]
        period = models.Period(
            scenario_id=scenario.id,
            year=year,
            input_type=row["input_type"],
            label=row.get("label") or str(year),
            tax_rate=Decimal(row["tax_rate"]),
            shares=row["shares"],
            par_value=None if row.get("par_value") is None else Decimal(row["par_value"]),
            commercial_days=row["commercial_days"],
            credit_sales_fraction=Decimal(row["credit_sales_fraction"]),
            dividends_declared=(
                None if row.get("dividends_declared") is None
                else Decimal(row["dividends_declared"])),
            market_price=None if row.get("market_price") is None else Decimal(row["market_price"]),
            no_asset_disposals=bool(row.get("no_asset_disposals")),
        )
        session.add(period)
        session.flush()

        block = balances_by_year.get(year)
        count = 0
        total_debit = Decimal("0")
        total_credit = Decimal("0")
        if block:
            for balance_row in block["rows"]:
                account = by_code.get(balance_row["code"])
                if account is None:
                    raise SeedError(
                        f"La cuenta {balance_row['code']} del periodo {year} no esta en el catalogo")
                if not account.allows_balance:
                    raise SeedError(
                        f"La cuenta {balance_row['code']} solo agrupa otras cuentas y no "
                        "admite saldos")
                debit = Decimal(balance_row["debit"])
                credit = Decimal(balance_row["credit"])
                if debit < 0 or credit < 0:
                    raise SeedError(f"Importe negativo en {balance_row['code']} ({year})")
                session.add(models.Balance(
                    period_id=period.id, account_id=account.id, debit=debit, credit=credit))
                total_debit += debit
                total_credit += credit
                count += 1

        for product in products.get(year, []):
            session.add(models.ProductSale(
                period_id=period.id,
                product=product["product"],
                quantity=Decimal(product["quantity"]),
                unit_price=Decimal(product["unit_price"]),
            ))
        if year in industry_years:
            for benchmark in industry["benchmarks"]:
                session.add(models.IndustryBenchmark(
                    period_id=period.id,
                    ratio_key=benchmark["ratio_key"],
                    value=Decimal(benchmark["value"]),
                    unit=benchmark["unit"],
                ))

        report["periodos"].append({
            "year": year,
            "input_type": row["input_type"],
            "cuentas": count,
            "debe": total_debit,
            "haber": total_credit,
            "diferencia": total_debit - total_credit,
        })
        report["cuentas_con_saldo"] += count

    session.flush()
    return report


def ensure_base_scenario(session: Session) -> models.Scenario:
    scenario = session.scalars(
        select(models.Scenario).where(models.Scenario.is_base.is_(True))).first()
    if scenario is None:
        scenario = models.Scenario(name=BASE_SCENARIO_NAME, is_base=True)
        session.add(scenario)
        session.flush()
    return scenario


def validate_load(session: Session, scenario: models.Scenario, report: dict) -> None:
    """Valida la carga antes de confirmarla (seccion 8 del PRD)."""
    problems = []

    accounts = session.scalar(select(models.Account.id).limit(1))
    if accounts is None:
        problems.append("El catalogo quedo vacio")

    periods = {p["year"]: p for p in report["periodos"]}
    if 2025 not in periods:
        problems.append("Falta el periodo 2025")
    else:
        if periods[2025]["cuentas"] != 50:
            problems.append(
                f"El periodo 2025 debe tener 50 cuentas y tiene {periods[2025]['cuentas']}")
        if periods[2025]["diferencia"] != Decimal("0"):
            problems.append(
                f"La balanza 2025 no cuadra: diferencia {periods[2025]['diferencia']}")
        if periods[2025]["debe"] != Decimal("20116250.00"):
            problems.append(
                f"La balanza 2025 suma {periods[2025]['debe']} y debe sumar 20,116,250.00")
    for year in (2023, 2024):
        if year not in periods:
            problems.append(f"Falta el periodo {year}")

    orphan = session.scalars(
        select(models.Account.code).where(
            models.Account.parent_id.is_(None), models.Account.code.like("%.%")).limit(5)
    ).all()
    if orphan:
        problems.append("Cuentas sin padre asignado: " + ", ".join(orphan))

    problems += catalog_problems(session)

    if problems:
        raise SeedError("Carga invalida: " + "; ".join(problems))


def catalog_problems(session: Session) -> list:
    """Validaciones de codificacion y jerarquia del catalogo (seccion 6).

    Codigos unicos, padres existentes, jerarquia coherente con la codificacion,
    las 50 cuentas del caso vinculadas y ningun alias convertido en cuenta
    independiente.
    """
    problems: List[str] = []
    accounts = list(session.scalars(select(models.Account)))
    by_id = {a.id: a for a in accounts}

    codes = [a.code for a in accounts]
    duplicated = sorted({c for c in codes if codes.count(c) > 1})
    if duplicated:
        problems.append("Codigos duplicados: " + ", ".join(duplicated))

    known = set(codes)
    for account in accounts:
        segments = account.code.split(".")
        expected_parent = ".".join(segments[:-1]) if len(segments) > 1 else None
        parent = by_id.get(account.parent_id) if account.parent_id else None
        if expected_parent and expected_parent not in known:
            problems.append(
                f"La cuenta {account.code} no tiene cuenta padre {expected_parent}")
        elif expected_parent and (parent is None or parent.code != expected_parent):
            problems.append(
                f"La cuenta {account.code} cuelga de {parent.code if parent else 'nada'} "
                f"y su codificacion exige {expected_parent}")
        if parent is not None and not parent.allows_children:
            problems.append(
                f"{parent.code} no admite subcuentas y {account.code} depende de el")

    cases = sorted(a.case_number for a in accounts if a.case_number is not None)
    if cases != list(range(1, 51)):
        missing = sorted(set(range(1, 51)) - set(cases))
        repeated = sorted({c for c in cases if cases.count(c) > 1})
        detail = []
        if missing:
            detail.append("faltan " + ", ".join(str(c) for c in missing))
        if repeated:
            detail.append("repetidas " + ", ".join(str(c) for c in repeated))
        problems.append(
            f"Las 50 cuentas del caso Altamira no estan vinculadas ({'; '.join(detail)})")

    # Un alias del caso nunca debe existir tambien como cuenta aparte con el
    # mismo nombre: ambos nombres representan la misma cuenta contable.
    names = {}
    for account in accounts:
        names.setdefault(account.name.strip().lower(), []).append(account.code)
    for account in accounts:
        if not account.alias or account.alias == account.name:
            continue
        twins = [c for c in names.get(account.alias.strip().lower(), [])
                 if c != account.code]
        if twins:
            problems.append(
                f"El nombre de Altamira de {account.code} ({account.alias}) existe tambien "
                f"como cuenta independiente: {', '.join(twins)}")
    return problems


def seed_database(session: Session) -> dict:
    """Carga inicial idempotente. Devuelve el informe de la carga."""
    scenario = ensure_base_scenario(session)
    catalog = upsert_catalog(session)

    already = session.scalars(
        select(models.Period.id).where(models.Period.scenario_id == scenario.id).limit(1)).first()
    if already:
        total = session.scalar(select(models.Account.id).limit(1))
        counts = {
            "cuentas": session.scalar(
                select(models.Account.id).order_by(models.Account.id.desc()).limit(1)),
        }
        return {
            "accion": "sin_cambios",
            "mensaje": ("La base ya contiene el caso base; no se duplican registros. "
                        "Las ediciones del usuario se conservan."),
            "catalogo": catalog,
            "detalle": counts,
            "escenario": scenario.name,
        }

    report = load_case_data(session, scenario)
    validate_load(session, scenario, report)
    models.record_audit(session, "scenarios", scenario.id, "carga_inicial",
                        new_value=scenario.name, context="seed inicial desde anexos del PRD")
    return {
        "accion": "cargado",
        "mensaje": "Carga inicial completada y validada.",
        "catalogo": catalog,
        "detalle": report,
        "escenario": scenario.name,
    }


def reset_case(session: Session) -> dict:
    """Restablece el caso base desde los seeds, en una sola transaccion.

    Borra unicamente los periodos del escenario base y vuelve a cargarlos. Las
    cuentas personalizadas creadas por el usuario se conservan; las cuentas del
    seed recuperan su mapeo original. Otros escenarios no se modifican.
    """
    scenario = ensure_base_scenario(session)
    removed = session.execute(
        delete(models.Period).where(models.Period.scenario_id == scenario.id))
    catalog = upsert_catalog(session, restore=True)
    report = load_case_data(session, scenario)
    validate_load(session, scenario, report)
    models.record_audit(session, "scenarios", scenario.id, "restablecer",
                        new_value=scenario.name,
                        context="restablecimiento desde seeds inmutables")
    return {
        "accion": "restablecido",
        "mensaje": "Caso base restablecido desde los seeds originales.",
        "periodos_eliminados": removed.rowcount,
        "catalogo": catalog,
        "detalle": report,
        "escenario": scenario.name,
    }

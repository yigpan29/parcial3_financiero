"""Lectura de los archivos seed y construccion de un Dataset del motor.

Los seeds son inmutables: ni la API ni la interfaz los modifican. Se usan para
la carga inicial, para el boton de restablecer y en las pruebas unitarias.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Dict, List

from .engine.dataset import Account, Balance, Dataset, Period, ProductSale

SEED_DIR = Path(__file__).resolve().parent.parent / "seed"

BALANCE_FILES = ("balances_2023.json", "statements_2024.json", "trial_balance_2025.json")


def _read(name: str) -> dict:
    return json.loads((SEED_DIR / name).read_text(encoding="utf-8"))


def seed_payload() -> dict:
    payload = {
        "catalog_original": _read("catalog_original.json"),
        "catalog_altamira": _read("catalog_altamira.json"),
        "parameters": _read("parameters.json"),
        "industry": _read("industry.json"),
        "balances": [_read(name) for name in BALANCE_FILES],
        "migracion": _read("migracion_altamira.json"),
    }
    return payload


def migration_plan() -> dict:
    """Plan de recodificacion del mapeo v3 (seccion migracion_altamira)."""
    return _read("migracion_altamira.json")


def fixtures_2024() -> Dict[str, Decimal]:
    data = _read("fixtures_2024.json")["values"]
    return {key: Decimal(value) for key, value in data.items()}


def code_sort_key(code: str):
    """Orden numerico y jerarquico por segmento: '6.10' va despues de '6.5'."""
    return [(0, int(part)) if part.isdigit() else (1, part) for part in code.split(".")]


def seed_accounts() -> List[Account]:
    """Catalogo completo, ordenado numerica y jerarquicamente.

    Los seeds estan separados por origen (Excel original y cuentas nuevas del
    caso); el catalogo se devuelve siempre como una sola jerarquia ordenada.
    """
    payload = seed_payload()
    rows = sorted(
        payload["catalog_original"]["accounts"] + payload["catalog_altamira"]["accounts"],
        key=lambda row: code_sort_key(row["code"]),
    )
    accounts = []
    for row in rows:
        accounts.append(Account(
            code=row["code"],
            name=row["name"],
            is_group=row["is_group"],
            nature=row["nature"],
            report_bucket=row.get("report_bucket"),
            cashflow_bucket=row.get("cashflow_bucket"),
            tags=tuple(row.get("tags") or ()),
            alias=row.get("alias"),
            parent_code=row.get("parent_code"),
            is_contra=row.get("is_contra", False),
            active=row.get("active", True),
            mapping_confirmed=row.get("mapping_confirmed", False),
            origin=row.get("origin", "excel_original"),
            case_number=row.get("case_number"),
            allows_children=row.get("allows_children", row["is_group"]),
            balance_scope=row.get("balance_scope"),
            needs_review=row.get("needs_review", False),
            note=row.get("note"),
            previous_code=row.get("previous_code"),
        ))
    return accounts


def build_dataset() -> Dataset:
    payload = seed_payload()
    accounts = seed_accounts()

    industry = {
        row["ratio_key"]: Decimal(row["value"])
        for row in payload["industry"]["benchmarks"]
    }
    industry_years = set(payload["industry"]["applies_to_years"])

    products: Dict[int, List[ProductSale]] = {}
    for row in payload["parameters"]["products_sales"]:
        products.setdefault(row["year"], []).append(ProductSale(
            product=row["product"],
            quantity=Decimal(row["quantity"]),
            unit_price=Decimal(row["unit_price"]),
        ))

    balances_by_year = {}
    for block in payload["balances"]:
        balances_by_year[block["year"]] = {
            row["code"]: Balance(
                code=row["code"],
                debit=Decimal(row["debit"]),
                credit=Decimal(row["credit"]),
            )
            for row in block["rows"]
        }

    periods = []
    for row in payload["parameters"]["periods"]:
        year = row["year"]
        periods.append(Period(
            year=year,
            input_type=row["input_type"],
            label=row.get("label") or str(year),
            tax_rate=Decimal(row["tax_rate"]),
            shares=row["shares"],
            par_value=None if row.get("par_value") is None else Decimal(row["par_value"]),
            commercial_days=row["commercial_days"],
            credit_sales_fraction=Decimal(row["credit_sales_fraction"]),
            dividends_declared_param=(
                None if row.get("dividends_declared") is None
                else Decimal(row["dividends_declared"])
            ),
            market_price=None if row.get("market_price") is None else Decimal(row["market_price"]),
            no_asset_disposals=bool(row.get("no_asset_disposals")),
            balances=balances_by_year.get(year, {}),
            products=products.get(year, []),
            industry=dict(industry) if year in industry_years else {},
        ))

    return Dataset(accounts, periods)

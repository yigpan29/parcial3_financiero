"""Esquemas de entrada de la API. La validacion de negocio vive en el motor."""

from __future__ import annotations

from typing import List, Optional, Union

from pydantic import BaseModel, Field

Number = Union[str, int, float, None]


class BalanceRowIn(BaseModel):
    code: str
    debit: Number = None
    credit: Number = None
    row: Optional[int] = None  # numero de fila de origen, para reportar errores


class BalancesIn(BaseModel):
    rows: List[BalanceRowIn] = Field(default_factory=list)
    dry_run: bool = False
    context: Optional[str] = None


class AccountIn(BaseModel):
    model_config = {"extra": "forbid"}
    code: str
    name: str
    alias: Optional[str] = None
    is_group: bool = False
    # Cuenta general: admite saldo directo y, a la vez, subcuentas.
    allows_children: bool = False
    balance_scope: Optional[str] = None
    nature: Optional[str] = None
    is_contra: Optional[bool] = None
    report_bucket: Optional[str] = None
    cashflow_bucket: Optional[str] = None
    tags: Optional[List[str]] = None
    add_to_period_id: Optional[int] = None
    # Convierte la cuenta padre especifica en cuenta general, de forma
    # explicita: conserva su saldo directo y pasa a admitir subcuentas.
    convert_parent_to_general: bool = False
    classification_reviewed: bool = False
    classification_token: Optional[str] = Field(default=None, max_length=64)


class GroupIn(BaseModel):
    """Alta explicita de un agrupador; nunca agrega filas ni importes al periodo."""
    model_config = {"extra": "forbid"}

    code: str
    name: str
    convert_parent_to_general: bool = False


class AccountPatch(BaseModel):
    model_config = {"extra": "forbid"}
    name: Optional[str] = None
    alias: Optional[str] = None
    report_bucket: Optional[str] = None
    cashflow_bucket: Optional[str] = None
    tags: Optional[List[str]] = None
    active: Optional[bool] = None
    mapping_confirmed: Optional[bool] = None
    needs_review: Optional[bool] = None
    is_contra: Optional[bool] = None
    nature: Optional[str] = None
    allows_children: Optional[bool] = None
    balance_scope: Optional[str] = None


class AddAccountsIn(BaseModel):
    codes: List[str]


class ParametersIn(BaseModel):
    label: Optional[str] = None
    input_type: Optional[str] = None
    tax_rate: Number = None
    shares: Optional[int] = None
    par_value: Number = None
    commercial_days: Optional[int] = None
    credit_sales_fraction: Number = None
    dividends_declared: Number = None
    market_price: Number = None
    no_asset_disposals: Optional[bool] = None


class ProductIn(BaseModel):
    product: str
    quantity: Number = 0
    unit_price: Number = 0


class ProductsIn(BaseModel):
    items: List[ProductIn] = Field(default_factory=list)


class BenchmarkIn(BaseModel):
    ratio_key: str
    value: Number
    unit: Optional[str] = "veces"


class BenchmarksIn(BaseModel):
    items: List[BenchmarkIn] = Field(default_factory=list)


class MovementIn(BaseModel):
    account_code: str
    section: str
    movement_type: str
    amount: Number
    non_cash: bool = False
    note: Optional[str] = None


class ScenarioIn(BaseModel):
    name: str


class CloneIn(BaseModel):
    name: str


class PeriodIn(BaseModel):
    year: int
    input_type: str = "balanza_precierre"
    label: Optional[str] = None
    copy_accounts_from: Optional[int] = None  # periodo del que copiar cuentas sin importes
    copy_parameters_from: Optional[int] = None
    load_retained_from: Optional[int] = None  # cargar retenidas iniciales del cierre anterior

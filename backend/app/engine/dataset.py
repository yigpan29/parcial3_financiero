"""Estructuras neutrales de entrada del motor financiero.

El motor no conoce la base de datos ni la interfaz: recibe cuentas, saldos y
parametros ya cargados. Esto permite ejecutarlo en pruebas unitarias contra los
seeds y en la API contra PostgreSQL con el mismo codigo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, Iterable, List, Optional, Sequence

from .money import D, ZERO

# Rubros (report_bucket)
ASSET_BUCKETS = ("activo_corriente", "activo_fijo", "otros_activos")
LIABILITY_BUCKETS = ("pasivo_corriente", "pasivo_largo")
EQUITY_BUCKETS = ("patrimonio",)
CLOSING_BUCKETS = ("cierre_patrimonio",)
INCOME_BUCKETS = (
    "ingreso_operativo",
    "contra_ingreso",
    "costo_ventas",
    "gasto_operativo",
    "ingreso_no_operativo",
    "gasto_no_operativo",
    "isr",
)
BALANCE_BUCKETS = ASSET_BUCKETS + LIABILITY_BUCKETS + EQUITY_BUCKETS + CLOSING_BUCKETS

# Rubros cuyo importe de presentacion es deudor (debe - haber).
DEBIT_SIDE_BUCKETS = set(ASSET_BUCKETS) | {
    "contra_ingreso",
    "costo_ventas",
    "gasto_operativo",
    "gasto_no_operativo",
    "isr",
    "cierre_patrimonio",
}

NOMINAL_BUCKETS = frozenset(INCOME_BUCKETS)

# Anexo B.2: etiqueta financiera -> clasificacion de flujo de efectivo.
CASHFLOW_BY_TAG = {
    "caja": "conciliacion_caja",
    "valores_negociables": "inversion",
    "inversion_largo": "inversion",
    "activo_fijo_bruto": "inversion",
    "intangibles_brutos": "inversion",
    "deuda": "financiamiento",
    "capital_comun": "financiamiento",
    "capital_adicional": "financiamiento",
    "dividendos_por_pagar": "financiamiento",
    "dividendos_declarados": "financiamiento",
    "cxc": "operacion",
    "contra_cxc": "operacion",
    "inventario": "operacion",
    "anticipos": "operacion",
    "proveedores": "operacion",
    "acumulados": "operacion",
    "isr_por_pagar": "operacion",
    "depreciacion": "ajuste_no_monetario",
    "amortizacion": "ajuste_no_monetario",
    "depreciacion_acumulada": "sin_flujo",
    "amortizacion_acumulada": "sin_flujo",
    "retenidas": "cierre_sin_flujo",
}

BUCKET_LABELS = {
    "activo_corriente": "Activos circulantes",
    "activo_fijo": "Activos fijos",
    "otros_activos": "Otros activos",
    "pasivo_corriente": "Pasivos circulantes",
    "pasivo_largo": "Pasivos a largo plazo",
    "patrimonio": "Capital contable",
    "cierre_patrimonio": "Movimientos de cierre del patrimonio",
    "ingreso_operativo": "Ingresos operativos",
    "contra_ingreso": "Devoluciones y descuentos",
    "costo_ventas": "Costo de ventas",
    "gasto_operativo": "Gastos de operación",
    "ingreso_no_operativo": "Ingresos no operativos",
    "gasto_no_operativo": "Gastos y pérdidas no operativos",
    "isr": "Impuesto sobre la renta",
}

INPUT_TYPE_LABELS = {
    "balanza_precierre": "Balanza antes del cierre",
    "estados_cerrados": "Estados financieros cerrados",
    "balance_cerrado": "Balance general cerrado",
}


@dataclass(frozen=True)
class Account:
    code: str
    name: str
    is_group: bool
    nature: str
    report_bucket: Optional[str] = None
    cashflow_bucket: Optional[str] = None
    tags: Sequence[str] = ()
    alias: Optional[str] = None
    parent_code: Optional[str] = None
    is_contra: bool = False
    active: bool = True
    mapping_confirmed: bool = True
    origin: str = "excel_original"
    case_number: Optional[int] = None
    id: Optional[int] = None

    @property
    def display_name(self) -> str:
        return self.alias or self.name

    @property
    def debit_side(self) -> bool:
        return (self.report_bucket or "") in DEBIT_SIDE_BUCKETS

    def has_tag(self, *tags: str) -> bool:
        return any(t in self.tags for t in tags)


@dataclass(frozen=True)
class Balance:
    code: str
    debit: Decimal = ZERO
    credit: Decimal = ZERO
    missing: bool = False  # dato no suministrado, distinto de cero


@dataclass(frozen=True)
class ProductSale:
    product: str
    quantity: Decimal
    unit_price: Decimal

    @property
    def amount(self) -> Decimal:
        return D(self.quantity) * D(self.unit_price)


@dataclass(frozen=True)
class CashflowMovement:
    """Movimiento complementario declarado por el usuario (pendiente 24).

    Permite registrar compras, ventas o bajas cuando el cambio de saldo no
    describe el movimiento real. movement_type: compra, venta, baja, prestamo,
    pago_deuda, aporte, dividendo. section: operacion | inversion | financiamiento.
    """

    account_code: str
    section: str
    movement_type: str
    amount: Decimal
    non_cash: bool = False
    note: Optional[str] = None


@dataclass
class Period:
    year: int
    input_type: str
    label: str = ""
    tax_rate: Decimal = Decimal("0.25")
    shares: int = 0
    par_value: Optional[Decimal] = None
    commercial_days: int = 360
    credit_sales_fraction: Decimal = Decimal("1")
    dividends_declared_param: Optional[Decimal] = None
    market_price: Optional[Decimal] = None
    no_asset_disposals: bool = False
    balances: Dict[str, Balance] = field(default_factory=dict)
    products: List[ProductSale] = field(default_factory=list)
    industry: Dict[str, Decimal] = field(default_factory=dict)
    movements: List[CashflowMovement] = field(default_factory=list)
    id: Optional[int] = None

    @property
    def is_trial_balance(self) -> bool:
        return self.input_type == "balanza_precierre"

    @property
    def is_closed(self) -> bool:
        return self.input_type in ("estados_cerrados", "balance_cerrado")


class Dataset:
    """Catalogo + periodos de un escenario, con indices de consulta."""

    def __init__(self, accounts: Iterable[Account], periods: Iterable[Period]):
        self.accounts: Dict[str, Account] = {a.code: a for a in accounts}
        self.periods: Dict[int, Period] = {p.year: p for p in periods}

    # ---------------- acceso a cuentas ----------------

    def account(self, code: str) -> Optional[Account]:
        return self.accounts.get(code)

    def imputable(self) -> List[Account]:
        return [a for a in self.accounts.values() if not a.is_group]

    def children_of(self, code: str) -> List[Account]:
        return [a for a in self.accounts.values() if a.parent_code == code]

    # ---------------- acceso a saldos ----------------

    def period(self, year: int) -> Optional[Period]:
        return self.periods.get(year)

    def rows(self, year: int) -> List[tuple]:
        """Pares (cuenta, saldo) del periodo, ordenados por codigo."""
        period = self.periods[year]
        out = []
        for code, balance in period.balances.items():
            account = self.accounts.get(code)
            if account is None:
                continue
            out.append((account, balance))
        out.sort(key=lambda pair: _sort_key(pair[0].code))
        return out

    def presentation(self, year: int, code: str) -> Decimal:
        """Importe de presentacion de una cuenta en un periodo.

        Activos: debe - haber (las contracuentas quedan negativas).
        Pasivos, patrimonio e ingresos: haber - debe.
        Costos, gastos, ISR, devoluciones y dividendos decretados: debe - haber.
        """
        period = self.periods.get(year)
        account = self.accounts.get(code)
        if period is None or account is None:
            return ZERO
        balance = period.balances.get(code)
        if balance is None:
            return ZERO
        if account.debit_side:
            return D(balance.debit) - D(balance.credit)
        return D(balance.credit) - D(balance.debit)

    def has_balance(self, year: int, code: str) -> bool:
        period = self.periods.get(year)
        return bool(period and code in period.balances)

    def by_bucket(self, year: int, *buckets: str) -> List[tuple]:
        wanted = set(buckets)
        return [
            (account, self.presentation(year, account.code))
            for account, _balance in self.rows(year)
            if (account.report_bucket or "") in wanted
        ]

    def sum_bucket(self, year: int, *buckets: str) -> Decimal:
        return sum((amount for _a, amount in self.by_bucket(year, *buckets)), ZERO)

    def by_tag(self, year: int, *tags: str) -> List[tuple]:
        return [
            (account, self.presentation(year, account.code))
            for account, _balance in self.rows(year)
            if account.has_tag(*tags)
        ]

    def sum_tag(self, year: int, *tags: str) -> Decimal:
        return sum((amount for _a, amount in self.by_tag(year, *tags)), ZERO)

    def by_cashflow(self, year: int, *buckets: str) -> List[Account]:
        wanted = set(buckets)
        return [
            account
            for account, _balance in self.rows(year)
            if (account.cashflow_bucket or "") in wanted
        ]


def _sort_key(code: str):
    return [(0, int(s)) if s.isdigit() else (1, s) for s in code.split(".")]


def sort_key(code: str):
    return _sort_key(code)

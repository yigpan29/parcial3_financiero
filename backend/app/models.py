"""Modelo de datos (SQLAlchemy 2.0)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

MONEY = Numeric(18, 2)
RATE = Numeric(9, 6)


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    alias: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("accounts.id"), nullable=True)
    is_group: Mapped[bool] = mapped_column(Boolean, default=False)
    allows_children: Mapped[bool] = mapped_column(Boolean, default=False)
    balance_scope: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    nature: Mapped[str] = mapped_column(Text)
    is_contra: Mapped[bool] = mapped_column(Boolean, default=False)
    report_bucket: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cashflow_bucket: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    mapping_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    origin: Mapped[str] = mapped_column(Text, default="personalizada")
    source_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_sheet: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_row: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    case_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    previous_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    parent: Mapped[Optional["Account"]] = relationship(remote_side=[id], lazy="joined",
                                                       join_depth=1)
    tags: Mapped[List["AccountTag"]] = relationship(
        back_populates="account", cascade="all, delete-orphan", lazy="selectin")

    @property
    def tag_list(self) -> List[str]:
        return sorted(t.tag for t in self.tags)

    @property
    def display_name(self) -> str:
        """Nombre principal: el del catalogo original del Excel.

        El nombre que usa el caso Altamira se expone aparte en
        ``secondary_name`` y se presenta como segunda linea. Ambos identifican
        la misma cuenta contable y nunca generan registros independientes.
        """
        return self.name

    @property
    def secondary_name(self) -> Optional[str]:
        """Nombre del caso Altamira, solo si difiere del principal."""
        if self.alias and self.alias != self.name:
            return self.alias
        return None

    @property
    def kind(self) -> str:
        """grupo (agrupador puro) | general (admite saldo y subcuentas) |
        especifica (admite saldo, sin subcuentas)."""
        if self.is_group:
            return "grupo"
        return "general" if self.allows_children else "especifica"

    @property
    def allows_balance(self) -> bool:
        """Un agrupador puro no recibe saldos; las demas cuentas si."""
        return not self.is_group

    @property
    def search_text(self) -> str:
        """Texto de busqueda: codigo, nombre original y nombre de Altamira."""
        return f"{self.code} {self.name} {self.alias or ''}".lower()


class AccountTag(Base):
    __tablename__ = "account_tags"

    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"),
                                            primary_key=True)
    tag: Mapped[str] = mapped_column(Text, primary_key=True)

    account: Mapped[Account] = relationship(back_populates="tags")


class Scenario(Base):
    __tablename__ = "scenarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True)
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("scenarios.id"), nullable=True)
    is_base: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    periods: Mapped[List["Period"]] = relationship(
        back_populates="scenario", cascade="all, delete-orphan", lazy="selectin")


class Period(Base):
    __tablename__ = "periods"
    __table_args__ = (UniqueConstraint("scenario_id", "year"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id", ondelete="CASCADE"))
    year: Mapped[int] = mapped_column(Integer)
    input_type: Mapped[str] = mapped_column(Text)
    label: Mapped[str] = mapped_column(Text, default="")
    tax_rate: Mapped[Decimal] = mapped_column(RATE, default=Decimal("0.25"))
    shares: Mapped[int] = mapped_column(BigInteger, default=0)
    par_value: Mapped[Optional[Decimal]] = mapped_column(MONEY, nullable=True)
    commercial_days: Mapped[int] = mapped_column(Integer, default=360)
    credit_sales_fraction: Mapped[Decimal] = mapped_column(RATE, default=Decimal("1"))
    dividends_declared: Mapped[Optional[Decimal]] = mapped_column(MONEY, nullable=True)
    market_price: Mapped[Optional[Decimal]] = mapped_column(MONEY, nullable=True)
    no_asset_disposals: Mapped[bool] = mapped_column(Boolean, default=False)
    validated: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    scenario: Mapped[Scenario] = relationship(back_populates="periods")
    balances: Mapped[List["Balance"]] = relationship(
        back_populates="period", cascade="all, delete-orphan", lazy="selectin")
    products: Mapped[List["ProductSale"]] = relationship(
        back_populates="period", cascade="all, delete-orphan", lazy="selectin")
    benchmarks: Mapped[List["IndustryBenchmark"]] = relationship(
        back_populates="period", cascade="all, delete-orphan", lazy="selectin")
    movements: Mapped[List["CashflowMovement"]] = relationship(
        back_populates="period", cascade="all, delete-orphan", lazy="selectin")


class Balance(Base):
    __tablename__ = "balances"
    __table_args__ = (UniqueConstraint("period_id", "account_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    period_id: Mapped[int] = mapped_column(ForeignKey("periods.id", ondelete="CASCADE"))
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    debit: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    credit: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    period: Mapped[Period] = relationship(back_populates="balances")
    account: Mapped[Account] = relationship(lazy="joined")


class ProductSale(Base):
    __tablename__ = "products_sales"
    __table_args__ = (UniqueConstraint("period_id", "product"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    period_id: Mapped[int] = mapped_column(ForeignKey("periods.id", ondelete="CASCADE"))
    product: Mapped[str] = mapped_column(Text)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))

    period: Mapped[Period] = relationship(back_populates="products")


class IndustryBenchmark(Base):
    __tablename__ = "industry_benchmarks"
    __table_args__ = (UniqueConstraint("period_id", "ratio_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    period_id: Mapped[int] = mapped_column(ForeignKey("periods.id", ondelete="CASCADE"))
    ratio_key: Mapped[str] = mapped_column(Text)
    value: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    unit: Mapped[str] = mapped_column(Text, default="veces")

    period: Mapped[Period] = relationship(back_populates="benchmarks")


class CashflowMovement(Base):
    __tablename__ = "cashflow_movements"

    id: Mapped[int] = mapped_column(primary_key=True)
    period_id: Mapped[int] = mapped_column(ForeignKey("periods.id", ondelete="CASCADE"))
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    section: Mapped[str] = mapped_column(Text)
    movement_type: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(MONEY)
    non_cash: Mapped[bool] = mapped_column(Boolean, default=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    period: Mapped[Period] = relationship(back_populates="movements")
    account: Mapped[Account] = relationship(lazy="joined")


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    entity: Mapped[str] = mapped_column(Text)
    entity_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    action: Mapped[str] = mapped_column(Text)
    field: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    old_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    new_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    context: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


def record_audit(
    session,
    entity: str,
    entity_id,
    action: str,
    *,
    field: Optional[str] = None,
    old_value=None,
    new_value=None,
    context: Optional[str] = None,
) -> None:
    session.add(AuditLog(
        entity=entity,
        entity_id=None if entity_id is None else str(entity_id),
        action=action,
        field=field,
        old_value=None if old_value is None else str(old_value),
        new_value=None if new_value is None else str(new_value),
        context=context,
    ))

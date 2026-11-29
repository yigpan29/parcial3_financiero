"""Salud, metadatos, bitacora de auditoria y restablecimiento del caso."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models, store
from ..db import get_session
from ..engine import CALC_VERSION, RATIO_DEFS
from ..engine.dataset import (
    BALANCE_SCOPE_LABELS,
    BUCKET_LABELS,
    DEBIT_SIDE_BUCKETS,
    INPUT_TYPE_LABELS,
    KIND_HELP,
    KIND_LABELS,
)
from ..seedstore import SeedError, catalog_problems, reset_case
from ..serialize import clean

router = APIRouter(prefix="/api", tags=["administracion"])

CASHFLOW_LABELS = {
    "operacion": "Operación",
    "inversion": "Inversión",
    "financiamiento": "Financiamiento",
    "conciliacion_caja": "Conciliación de efectivo",
    "ajuste_no_monetario": "Ajuste no monetario",
    "sin_flujo": "Sin flujo propio",
    "cierre_sin_flujo": "Cierre sin flujo directo",
    "utilidad_neta": "Integra la utilidad neta",
}

# Etiquetas financieras del anexo B.2, ampliadas con las del mapeo v3. Son las
# que usan las razones financieras y el flujo de efectivo.
TAGS = [
    "caja", "valores_negociables", "cxc", "contra_cxc", "inventario", "anticipos",
    "proveedores", "acumulados", "isr_por_pagar", "deuda", "capital_comun",
    "capital_adicional", "retenidas", "resultado_ejercicio", "reserva_legal",
    "dividendos_declarados", "dividendos_por_pagar",
    "activo_fijo_bruto", "depreciacion_acumulada", "intangibles_brutos",
    "amortizacion_acumulada", "inversion_largo", "ventas_brutas", "devoluciones",
    "materiales", "mano_obra", "costos_indirectos", "intereses", "arrendamientos",
    "depreciacion", "amortizacion", "depreciacion_amortizacion",
    "sueldos", "sueldos_ventas", "honorarios", "servicios", "seguros", "mantenimiento",
    "fletes", "publicidad", "otros_gastos",
    "isr_gasto", "ingreso_financiero", "perdidas",
]


@router.get("/health")
def health(session: Session = Depends(get_session)):
    accounts = session.scalar(select(func.count()).select_from(models.Account))
    scenarios = session.scalar(select(func.count()).select_from(models.Scenario))
    periods = session.scalar(select(func.count()).select_from(models.Period))
    balances = session.scalar(select(func.count()).select_from(models.Balance))
    return clean({
        "status": "ok",
        "version_calculo": CALC_VERSION,
        "cuentas": accounts,
        "escenarios": scenarios,
        "periodos": periods,
        "saldos": balances,
    })


@router.get("/meta")
def meta():
    """Catalogos de apoyo para la interfaz."""
    return clean({
        "version_calculo": CALC_VERSION,
        "report_buckets": BUCKET_LABELS,
        "debit_side_buckets": sorted(DEBIT_SIDE_BUCKETS),
        "cashflow_buckets": CASHFLOW_LABELS,
        "input_types": INPUT_TYPE_LABELS,
        "tags": TAGS,
        "account_kinds": KIND_LABELS,
        "account_kind_help": KIND_HELP,
        "balance_scopes": BALANCE_SCOPE_LABELS,
        "ratios": [
            {"key": key, "category": category, "label": label, "unit": unit,
             "direction": direction, "formula": formula}
            for key, category, label, unit, direction, formula in RATIO_DEFS
        ],
        "politicas": {
            "isr": "Calculado al 25% sobre la UAI positiva; no editable por UI ni API.",
            "isr_perdidas": "UAI no positiva: ISR cero, sin crédito fiscal (propuesta, pendiente 17).",
            "base_negativa": "Variación % = variación absoluta / |base|; su signo coincide con el de la variación absoluta.",
            "celda_vacia": "Una celda vacia se guarda como cero; la ausencia de la fila es dato faltante.",
            "semaforo": "Favorable si iguala o mejora la referencia; amarillo hasta 10%; rojo sobre 10%.",
            "redondeo": "Dos decimales al presentar; precisión superior en el cálculo interno.",
            "cuentas_generales": (
                "El caso Altamira presenta muchas cuentas de forma general: el último nivel "
                "de codificación no es obligatorio. Una cuenta general admite saldo directo "
                "y conserva sus subcuentas; tener subcuentas no la vuelve invalida."),
            "duplicidad": (
                "Si el saldo de una cuenta general ya incluye el de sus subcuentas, estas no "
                "se vuelven a sumar. Cuando no se puede determinar, se avisa y se pide "
                "aclaracion sin eliminar ni modificar importes."),
            "nombres": (
                "Nombre principal: el del catálogo original del Excel. Debajo, en tipografía "
                "secundaria, el nombre que usa Altamira cuando es distinto. Ambos nombres son "
                "la misma cuenta contable y se pueden buscar."),
            "codigos": (
                "La sugerencia automática propone el siguiente código del grupo. Los códigos "
                "que quedaron libres por la recodificación se ofrecen aparte y nunca se "
                "reutilizan de forma automatica."),
        },
    })


@router.get("/admin/catalog-check")
def catalog_check(session: Session = Depends(get_session)):
    """Validaciones de codificacion y jerarquia del catalogo (seccion 6)."""
    problems = catalog_problems(session)
    accounts = store.all_accounts(session)
    pending = [
        {"code": a.code, "name": a.display_name, "secondary_name": a.secondary_name,
         "nota": a.note, "rubro": a.report_bucket, "cashflow": a.cashflow_bucket}
        for a in accounts if a.needs_review
    ]
    generales = [
        {"code": a.code, "name": a.display_name, "secondary_name": a.secondary_name,
         "balance_scope": a.balance_scope,
         "balance_scope_label": BALANCE_SCOPE_LABELS.get(a.balance_scope or "")}
        for a in accounts if a.kind == "general"
    ]
    return clean({
        "ok": not problems,
        "problemas": problems,
        "cuentas": len(accounts),
        "cuentas_del_caso": sum(1 for a in accounts if a.case_number is not None),
        "mapeos_por_revisar": pending,
        "cuentas_generales": generales,
        # Solo las cuentas del caso cuyo codigo cambio realmente; las demas
        # conservan su codificacion anterior y no se listan como migradas.
        "recodificadas": [
            {"code": a.code, "previous_code": a.previous_code, "name": a.display_name,
             "secondary_name": a.secondary_name, "case_number": a.case_number}
            for a in accounts if a.previous_code and a.previous_code != a.code
        ],
    })


@router.get("/audit")
def audit(
    session: Session = Depends(get_session),
    limit: int = Query(100, le=1000),
    entity: str = Query(""),
):
    query = select(models.AuditLog).order_by(models.AuditLog.at.desc()).limit(limit)
    if entity:
        query = select(models.AuditLog).where(models.AuditLog.entity == entity) \
            .order_by(models.AuditLog.at.desc()).limit(limit)
    rows = session.scalars(query).all()
    return clean({"items": [
        {"id": r.id, "entity": r.entity, "entity_id": r.entity_id, "action": r.action,
         "field": r.field, "old_value": r.old_value, "new_value": r.new_value,
         "context": r.context, "at": r.at}
        for r in rows
    ]})


@router.post("/admin/reset")
def reset(confirm: str = Query("", description="Debe ser exactamente RESTABLECER"),
          session: Session = Depends(get_session)):
    """Restablece el caso base desde los seeds inmutables, en una transaccion."""
    if confirm != "RESTABLECER":
        raise HTTPException(422, (
            "Confirmacion requerida: envie confirm=RESTABLECER para restablecer los "
            "datos originales de Altamira."))
    try:
        report = reset_case(session)
    except SeedError as exc:
        session.rollback()
        raise HTTPException(500, f"No se pudo restablecer: {exc}")
    return clean(report)

"""Salud, metadatos, bitacora de auditoria y restablecimiento del caso."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models, store
from ..db import get_session
from ..engine import CALC_VERSION, RATIO_DEFS
from ..engine.dataset import BUCKET_LABELS, DEBIT_SIDE_BUCKETS, INPUT_TYPE_LABELS
from ..seedstore import SeedError, reset_case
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

TAGS = [
    "caja", "valores_negociables", "cxc", "contra_cxc", "inventario", "anticipos",
    "proveedores", "acumulados", "isr_por_pagar", "deuda", "capital_comun",
    "capital_adicional", "retenidas", "dividendos_declarados", "dividendos_por_pagar",
    "activo_fijo_bruto", "depreciacion_acumulada", "intangibles_brutos",
    "amortizacion_acumulada", "inversion_largo", "ventas_brutas", "devoluciones",
    "materiales", "mano_obra", "costos_indirectos", "intereses", "arrendamientos",
    "depreciacion", "amortizacion", "isr_gasto", "ingreso_financiero", "perdidas",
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
        "ratios": [
            {"key": key, "category": category, "label": label, "unit": unit,
             "direction": direction, "formula": formula}
            for key, category, label, unit, direction, formula in RATIO_DEFS
        ],
        "politicas": {
            "isr": "Calculado al 25% sobre la UAI positiva; no editable por UI ni API.",
            "isr_perdidas": "UAI no positiva: ISR cero, sin credito fiscal (propuesta, pendiente 17).",
            "base_negativa": "Variacion relativa N/D con monto visible (propuesta, pendiente 21).",
            "celda_vacia": "Una celda vacia se guarda como cero; la ausencia de la fila es dato faltante.",
            "semaforo": "Favorable si iguala o mejora la referencia; amarillo hasta 10%; rojo sobre 10%.",
            "redondeo": "Dos decimales al presentar; precision superior en el calculo interno.",
        },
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

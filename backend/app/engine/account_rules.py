"""Reglas del catalogo compartidas por altas, ediciones y metadatos."""

from __future__ import annotations

from .dataset import BALANCE_SCOPE_LABELS

BUCKET_ROOTS = {
    "1": ("activo_corriente", "activo_fijo", "otros_activos"),
    "2": ("pasivo_corriente", "pasivo_largo"),
    "3": ("patrimonio", "cierre_patrimonio"),
    "4": ("ingreso_operativo", "contra_ingreso", "ingreso_no_operativo"),
    "5": ("costo_ventas",),
    "6": ("gasto_operativo", "gasto_no_operativo", "isr"),
}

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

# Contrato compartido con los metadatos: el rubro determina que tratamientos
# tienen sentido. Un gasto ya integra la utilidad; tratarlo como un pasivo
# operativo volveria a sumarlo y anularia su efecto sobre el efectivo.
CASHFLOWS_BY_BUCKET: dict[str, tuple[str, ...]] = {
    "activo_corriente": ("operacion", "inversion", "conciliacion_caja", "sin_flujo"),
    "activo_fijo": ("inversion", "sin_flujo"),
    "otros_activos": ("operacion", "inversion", "sin_flujo"),
    "pasivo_corriente": ("operacion", "financiamiento", "sin_flujo"),
    "pasivo_largo": ("operacion", "financiamiento", "sin_flujo"),
    "patrimonio": ("financiamiento", "cierre_sin_flujo", "sin_flujo"),
    "cierre_patrimonio": ("cierre_sin_flujo", "sin_flujo"),
    "ingreso_operativo": ("utilidad_neta",),
    "contra_ingreso": ("utilidad_neta",),
    "ingreso_no_operativo": ("utilidad_neta",),
    "costo_ventas": ("utilidad_neta", "ajuste_no_monetario"),
    "gasto_operativo": ("utilidad_neta", "ajuste_no_monetario"),
    "gasto_no_operativo": ("utilidad_neta", "ajuste_no_monetario"),
    "isr": ("utilidad_neta", "ajuste_no_monetario"),
}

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


def normal_nature(code: str) -> str:
    return "deudora" if code.split(".")[0] in ("1", "5", "6") else "acreedora"


def opposite_nature(nature: str) -> str:
    return "acreedora" if nature == "deudora" else "deudora"


def validate_account_mapping(code: str, values: dict) -> list[dict]:
    """Valida el estado resultante, antes de escribir cuentas o etiquetas."""
    errors = []
    root = code.split(".")[0]
    bucket = values.get("report_bucket")
    flow = values.get("cashflow_bucket")
    nature = values.get("nature")
    if "name" in values and not (values.get("name") or "").strip():
        errors.append({"field": "name", "message": "El nombre es obligatorio."})
    if bucket and bucket not in BUCKET_ROOTS.get(root, ()):
        errors.append({"field": "report_bucket", "message": (
            f"El rubro {bucket} no es compatible con la raiz {root}.")})
    if flow and flow not in CASHFLOW_LABELS:
        errors.append({"field": "cashflow_bucket", "message": (
            f"Tratamiento de flujo invalido: {flow}.")})
    elif bucket in CASHFLOWS_BY_BUCKET and flow and flow not in CASHFLOWS_BY_BUCKET[bucket]:
        errors.append({"field": "cashflow_bucket", "message": (
            f"El tratamiento de flujo {flow} no es compatible con el rubro {bucket}.")})
    unknown_tags = sorted(set(values.get("tags") or ()) - set(TAGS))
    if unknown_tags:
        errors.append({"field": "tags", "message": (
            "Etiquetas financieras invalidas: " + ", ".join(unknown_tags) + ".")})
    if nature not in ("deudora", "acreedora"):
        errors.append({"field": "nature", "message": "Naturaleza invalida."})
    elif bool(values.get("is_contra")) != (nature != normal_nature(code)):
        errors.append({"field": "is_contra", "message": (
            "La naturaleza y la opcion de contracuenta no son coherentes.")})
    scope = values.get("balance_scope")
    if scope is not None and scope not in BALANCE_SCOPE_LABELS:
        errors.append({"field": "balance_scope", "message": (
            "El alcance del saldo debe ser propio, incluye_subcuentas o indeterminado.")})
    if values.get("mapping_confirmed") and not values.get("is_group") and not (bucket and flow):
        errors.append({"field": "mapping_confirmed", "message": (
            "Para confirmar el mapeo indique el rubro y el tratamiento de flujo.")})
    return errors


def prepare_account_patch(code: str, current: dict, changes: dict) -> tuple[dict, list[dict]]:
    """Completa cambios relacionados y valida la cuenta sin mutar su estado."""
    nullable = {"alias", "report_bucket", "cashflow_bucket", "balance_scope"}
    data = {key: value for key, value in changes.items()
            if value is not None or key in nullable}
    if "name" in data:
        data["name"] = data["name"].strip()

    # Editar solo la marca o solo la naturaleza mantiene ambos sincronizados.
    if "is_contra" in data and "nature" not in data:
        expected = normal_nature(code)
        data["nature"] = opposite_nature(expected) if data["is_contra"] else expected
    elif "nature" in data and "is_contra" not in data:
        data["is_contra"] = data["nature"] != normal_nature(code)

    if data.get("allows_children") is False:
        data["balance_scope"] = None
    elif data.get("allows_children") is True and not data.get("balance_scope", current.get("balance_scope")):
        data["balance_scope"] = "indeterminado"

    result = {**current, **data}
    return data, validate_account_mapping(code, result)

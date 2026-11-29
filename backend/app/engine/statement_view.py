"""Presentación institucional de los estados, sobre resultados ya calculados."""
from __future__ import annotations

from .common import line

COMPANY = "INDUSTRIAS PLÁSTICAS ALTAMIRA, S.A."
CURRENCY = "Expresado en dólares estadounidenses (USD)."

INCOME_LABELS = {
    "h_costos": "Costo de ventas",
    "h_opex": "Gastos de operación",
    "ventas_brutas": "Ventas brutas",
    "devoluciones": "(−) Devoluciones y descuentos",
    "costo_ventas": "(−) Total costo de ventas",
    "gastos_operativos": "(−) Total gastos de operación",
    "uaii": "Utilidad de operación (UAII)",
    "ingresos_no_operativos": "(+) Ingresos no operativos",
    "intereses": "(−) Gastos por intereses",
    "otros_no_operativos": "(−) Otras pérdidas y gastos no operativos",
    "uai": "Utilidad antes de impuestos (UAI)",
    "utilidad_neta": "UTILIDAD NETA",
}

BALANCE_LABELS = {
    "activo_corriente": "Total de activos circulantes",
    "activo_fijo": "Activos fijos netos",
    "otros_activos": "Total de otros activos",
    "activos_totales": "TOTAL DE ACTIVOS",
    "pasivo_corriente": "Total de pasivos circulantes",
    "pasivo_largo": "Total de pasivos a largo plazo",
    "pasivos_totales": "Total de pasivos",
    "patrimonio": "Total de capital contable",
    "pasivo_patrimonio": "TOTAL DE PASIVOS Y CAPITAL CONTABLE",
    "retenidas_cierre": "Utilidades retenidas",
}

INCOME_ORDER = {
    "cos:": ("materiales", "mano_obra", "costos_indirectos"),
    "gop:": ("sueldos", "sueldos_ventas", "publicidad", "arrendamientos", "servicios",
             "seguros", "mantenimiento", "honorarios", "fletes", "otros_gastos",
             "depreciacion", "amortizacion"),
}


def _labels(rows, labels):
    return [{**row, "label": labels.get(row["key"], row["label"])} for row in rows]


def _published_names(rows):
    return [
        {**row, "label": row["secondary_label"], "secondary_label": None}
        if row.get("secondary_label") else row for row in rows
    ]


def income_lines(report, data):
    rows = _labels(_published_names(report["lines"]), INCOME_LABELS)
    for prefix, tags in INCOME_ORDER.items():
        ranks = {tag: index for index, tag in enumerate(tags)}
        positions = [index for index, row in enumerate(rows) if row["key"].startswith(prefix)]

        def rank(index):
            account = data.account(rows[index]["account_code"])
            return min((ranks.get(tag, len(tags)) for tag in account.tags), default=len(tags))

        ordered = [rows[index] for index in sorted(positions, key=rank)]
        for index, row in zip(positions, ordered):
            rows[index] = row

    result = []
    for row in rows:
        key = row["key"]
        if key in ("h_ingresos", "h_nooper"):
            continue
        prefix = next((sign for name, sign in (
            ("dev:", "(−) "), ("ino:", "(+) "), ("int:", "(−) "), ("ono:", "(−) ")
        ) if key.startswith(name)), "")
        if key == "isr":
            prefix = "(−) "
        label = row["label"]
        if key == "isr":
            label = label.replace("%", " %")
        result.append({**row, "label": prefix + label})
        if key == "utilidad_neta":
            result.append(line("acciones", "Acciones comunes en circulación",
                               data.periods[report["year"]].shares, kind="info",
                               formula="Acciones comunes configuradas para el período"))
    return result


def balance_lines(report, data):
    rows = _labels(_published_names(report["lines"]), BALANCE_LABELS)
    accumulated = []
    result = []
    closed_retained = [row for row in rows if row["key"].startswith("retenidas:")]
    for row in rows:
        key = row["key"]
        if key.startswith("retenidas_ini:") or key in ("utilidad_neta_cierre", "dividendos_cierre"):
            continue
        if key.startswith("retenidas:") and len(closed_retained) == 1:
            row = {**row, "key": "retenidas_cierre", "label": "Utilidades retenidas"}
        if key.startswith("activo_fijo:") and data.account(row["account_code"]).has_tag("depreciacion_acumulada"):
            accumulated.append(row)
            continue
        if key == "activo_fijo":
            result.extend(accumulated)
        result.append(row)
    return result


def retained_lines(report):
    """Desglose de presentación. El cierre y la conciliación vienen del motor."""
    totals = report["totals"]
    by_key = {row["key"]: row for row in report["lines"]}
    opening_rows = [row for key, row in by_key.items() if key.startswith("retenidas_ini:")]
    opening = totals["retenidas_iniciales"]
    first = line("ret_inicial", "Saldo inicial de utilidades retenidas", opening,
                 formula="Saldo inicial registrado o saldo final del período base")
    if len(opening_rows) == 1:
        first = {**opening_rows[0], "label": first["label"], "secondary_label": None}
    detail = _published_names(opening_rows) if len(opening_rows) > 1 else []
    net = by_key.get("utilidad_neta_cierre") or line(
        "utilidad_neta_cierre", "(+) Utilidad neta del ejercicio", totals["utilidad_neta"],
        formula="Utilidad neta del estado de resultados")
    dividends = by_key.get("dividendos_cierre") or line(
        "dividendos_cierre", "(−) Dividendos declarados",
        totals["dividendos_decretados"] if report["input_type"] != "balance_cerrado" else None,
        formula="Dividendos declarados del ejercicio")
    final = by_key.get("retenidas_cierre") or line(
        "ret_final", "Saldo final de utilidades retenidas", totals["retenidas_cierre"],
        formula="Saldo final del balance general")
    separated_result = totals["resultado_registrado_separado"]
    transfer = [line("ret_resultado_separado", "(−) Resultado mostrado por separado", separated_result,
                     formula="resultado incluido en el patrimonio fuera de utilidades retenidas")
                ] if separated_result and net["amount"] is not None else []
    return [first, *detail, {**net, "kind": "detalle"},
            {**dividends, "label": "(−) Dividendos declarados", "kind": "detalle"},
            *transfer, {**final, "key": "ret_final", "label": "Saldo final de utilidades retenidas", "kind": "total"}]


def cashflow_lines(flow, data):
    rows = _labels(flow["lines"], {
        "h_op": "Actividades de operación",
        "h_inv": "Actividades de inversión",
        "h_fin": "Actividades de financiamiento",
        "h_con": "Conciliación de efectivo",
        "cambio_caja": "Aumento o disminución neta de efectivo",
        "caja_inicial": "Caja y bancos al inicio",
        "caja_final_calculada": "Caja y bancos al final (calculado)",
        "caja_final_registrada": "Caja y bancos al final",
        "conciliacion": "Diferencia de conciliación",
    })
    for row in rows:
        category = row["key"].split(":", 1)[0]
        if category in ("op_wc", "inv", "fin"):
            account = data.account(row["account_code"])
            name = account.secondary_name or account.display_name
            row["comparative_label"] = f"Variación de {name}" if category == "op_wc" else name
        elif category in ("op_mov", "inv_mov", "fin_mov"):
            # El índice de un movimiento dentro del año no identifica otro movimiento histórico.
            row["key"] = f"{row['key']}:{flow['year']}"
    return rows


def free_cash_line(flow):
    detail = flow["fcl_detail"]
    return line("fcl", "Flujo de efectivo libre (FEL)", detail["valor"], kind="total",
                formula=detail["formula"], substitution=detail["substitution"])


def statement_views(result, data):
    flow = result.get("cashflow")
    base_balance = result.get("balance_base")
    income = income_lines(result["income"], data)
    base_income = result.get("income_base")
    if base_income and base_income["isr_detail"]["tasa"] != result["income"]["isr_detail"]["tasa"]:
        for row in income:
            if row["key"] == "isr":
                row["comparative_label"] = "(−) Impuesto sobre la renta"
    return {
        "income": income,
        "income_base": income_lines(base_income, data) if base_income else [],
        "balance": balance_lines(result["balance"], data),
        "balance_base": balance_lines(base_balance, data) if base_balance else [],
        "retained": retained_lines(result["balance"]),
        "cashflow": cashflow_lines(flow, data) if flow else [],
        "free_cash": free_cash_line(flow) if flow else None,
    }

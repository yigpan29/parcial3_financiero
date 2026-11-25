"""Armado de los reportes exportables (RF-13).

Convierte el resultado del motor en bloques tabulares neutrales que luego se
renderizan a XLSX y PDF. Cada reporte lleva periodo, formulas o resultados
pertinentes y la alerta de provisionalidad cuando corresponde.
"""

from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

MODULES = {
    "captura": "Captura de datos",
    "resultados": "Estado de resultados",
    "balance": "Balance general",
    "flujo": "Flujo de efectivo",
    "razones": "Razones financieras",
    "analisis": "Analisis horizontal y vertical",
    "indicadores": "Indicadores complementarios",
    "validacion": "Panel de validacion",
    "completo": "Reporte completo",
}

STATUS_LABELS = {
    "favorable": "Favorable",
    "aceptable": "Aceptable (hasta 10%)",
    "desfavorable": "Desfavorable (mas de 10%)",
    "no_calculable": "No calculable",
    "ok": "Correcto",
    "aviso": "Aviso",
    "error": "Error",
    "no_aplica": "No aplica",
}

TREND_LABELS = {"mejora": "Mejora", "deterioro": "Deterioro",
                "estable": "Estable", "no_calculable": "N/D"}


def column(key: str, label: str, kind: str = "text", align: str = "left") -> dict:
    return {"key": key, "label": label, "type": kind, "align": align}


def block(title: str, columns: List[dict], rows: List[dict],
          notes: Optional[List[str]] = None) -> dict:
    return {"title": title, "columns": columns, "rows": rows, "notes": notes or []}


def _label(row: dict) -> str:
    """Nombre original y, entre parentesis, el nombre que usa Altamira.

    En los exportables no hay tipografia secundaria: el nombre del caso se
    acompana entre parentesis para que la cuenta siga siendo reconocible.
    """
    label = ("    " * row.get("level", 0)) + row["label"]
    secondary = row.get("secondary_label")
    return f"{label} ({secondary})" if secondary else label


def _line_rows(lines) -> List[dict]:
    rows = []
    for line in lines:
        rows.append({
            "label": _label(line),
            "amount": line["amount"],
            "formula": line.get("formula") or "",
            "substitution": line.get("substitution") or "",
            "note": line.get("note") or "",
            "_kind": line["kind"],
        })
    return rows


def _comparative_rows(rows) -> List[dict]:
    out = []
    for row in rows:
        if row["kind"] == "grupo":
            out.append({"label": row["label"], "_kind": "grupo"})
            continue
        out.append({
            "label": _label(row),
            "base": row.get("amount_base"),
            "target": row.get("amount_target"),
            "variacion_absoluta": row.get("variacion_absoluta"),
            "variacion_relativa": row.get("variacion_relativa"),
            "vertical_base": row.get("vertical_base"),
            "vertical_target": row.get("vertical_target"),
            "nota": row.get("variacion_reason") or row.get("vertical_reason") or "",
            "_kind": row["kind"],
        })
    return out


def build_report(result: dict, module: str, balances: Optional[dict] = None) -> dict:
    meta = result["meta"]
    year = meta["year"]
    base_year = meta["base_year"]
    validation = result["validation"]
    blocks: List[dict] = []

    def add_income():
        if result.get("analysis"):
            blocks.append(block(
                f"Estado de resultados comparativo {base_year} - {year}",
                [column("label", "Concepto"), column("base", str(base_year), "money", "right"),
                 column("target", str(year), "money", "right"),
                 column("variacion_absoluta", "Variacion absoluta", "money", "right"),
                 column("variacion_relativa", "Variacion %", "percent", "right")],
                _comparative_rows(result["analysis"]["income_rows"]),
            ))
        blocks.append(block(
            f"Estado de resultados {year} con formulas",
            [column("label", "Concepto"), column("amount", "Importe", "money", "right"),
             column("formula", "Formula"), column("substitution", "Sustitucion"),
             column("note", "Nota")],
            _line_rows(result["income"]["lines"]),
            ["El ISR es calculado automaticamente y no es editable.",
             f"Tasa de ISR aplicada: {result['income']['isr_detail']['tasa']}"],
        ))

    def add_balance():
        if result.get("analysis"):
            blocks.append(block(
                f"Balance general comparativo {base_year} - {year}",
                [column("label", "Concepto"), column("base", str(base_year), "money", "right"),
                 column("target", str(year), "money", "right"),
                 column("variacion_absoluta", "Variacion absoluta", "money", "right"),
                 column("variacion_relativa", "Variacion %", "percent", "right")],
                _comparative_rows(result["analysis"]["balance_rows"]),
            ))
        blocks.append(block(
            f"Balance general {year} con formulas",
            [column("label", "Concepto"), column("amount", "Importe", "money", "right"),
             column("formula", "Formula"), column("substitution", "Sustitucion")],
            _line_rows(result["balance"]["lines"]),
        ))
        checks = result["balance"]["checks"]
        notes = [
            "Cuadre: " + ("conciliado" if checks["cuadre"]["conciliado"] else
                          f"diferencia {checks['cuadre']['diferencia']}"),
        ]
        if checks.get("retenidas"):
            retained = checks["retenidas"]
            notes.append(
                "Utilidades retenidas: esperado " + str(retained["esperado"])
                + ", registrado " + str(retained["registrado"])
                + ", diferencia " + str(retained["diferencia"]))
        blocks.append(block("Conciliaciones del balance",
                            [column("label", "Concepto")],
                            [], notes))

    def add_cashflow():
        if not result.get("cashflow"):
            blocks.append(block("Flujo de efectivo", [column("label", "Concepto")], [],
                                ["No hay periodo comparativo cargado para construir el flujo."]))
            return
        flow = result["cashflow"]
        blocks.append(block(
            f"Flujo de efectivo indirecto {year} (base {base_year})",
            [column("label", "Concepto"), column("amount", "Importe", "money", "right"),
             column("formula", "Formula"), column("substitution", "Sustitucion")],
            _line_rows(flow["lines"]),
            [f"FCL = {flow['fcl_detail']['formula']} = {flow['fcl_detail']['valor']}",
             "No se crean ajustes artificiales para cuadrar la conciliacion."],
        ))
        blocks.append(block(
            "Cambios en el capital de trabajo",
            [column("code", "Codigo"), column("name", "Cuenta"),
             column("variacion", "Variacion del saldo", "money", "right"),
             column("efecto", "Efecto en el flujo", "money", "right")],
            flow["working_capital"],
        ))

    def add_ratios():
        if not result.get("ratios"):
            blocks.append(block("Razones financieras", [column("label", "Concepto")], [],
                                ["Se requiere un periodo comparativo."]))
            return
        ratios = result["ratios"]
        rows = []
        for ratio in ratios["ratios"]:
            rows.append({
                "category": ratio["category"],
                "label": ratio["label"],
                "formula": ratio["formula"],
                "base": ratio["value_base"],
                "target": ratio["value"],
                "industry": ratio["industry"],
                "difference": ratio["difference"],
                "status": STATUS_LABELS.get(ratio["status"], ratio["status"]),
                "trend": TREND_LABELS.get(ratio["trend"], ratio["trend"]),
                "substitution": ratio["substitution"] if ratio["value"] is not None
                else (ratio["reason"] or "N/D"),
                "_unit": ratio["unit"],
            })
        # El tipo "unit" formatea cada fila segun su propia unidad (% , veces, dias).
        kind = "unit"
        blocks.append(block(
            f"Las 13 razones financieras {base_year} - {year}",
            [column("category", "Categoria"), column("label", "Razon"),
             column("formula", "Formula"), column("base", str(base_year), kind, "right"),
             column("target", str(year), kind, "right"),
             column("industry", "Industria", kind, "right"),
             column("difference", "Diferencia", kind, "right"),
             column("status", "Semaforo"), column("trend", "Tendencia"),
             column("substitution", "Sustitucion")],
            rows,
            ["Los porcentajes se presentan con dos decimales; internamente son fracciones.",
             "Ano comercial de 360 dias; cuentas por cobrar netas de estimacion."],
        ))
        blocks.append(block(
            "Analisis Du Pont",
            [column("serie", "Serie"), column("year", "Periodo"),
             column("margen", "Margen", "percent", "right"),
             column("rotacion_activos", "Rotacion de activos", "ratio", "right"),
             column("multiplicador", "Multiplicador patrimonial", "ratio", "right"),
             column("roa", "ROA", "percent", "right"),
             column("roe", "ROE", "percent", "right")],
            ratios["dupont"]["series"],
            [ratios["dupont"]["formula_roa"], ratios["dupont"]["formula_roe"]],
        ))
        blocks.append(block(
            "Comentarios automaticos por categoria",
            [column("category", "Categoria"), column("text", "Comentario")],
            ratios["comments"],
        ))

    def add_analysis():
        if not result.get("analysis"):
            return
        analysis = result["analysis"]
        for title, rows in (
            (f"Analisis horizontal y vertical - resultados {base_year} - {year}",
             analysis["income_rows"]),
            (f"Analisis horizontal y vertical - balance {base_year} - {year}",
             analysis["balance_rows"]),
        ):
            blocks.append(block(
                title,
                [column("label", "Concepto"),
                 column("base", str(base_year), "money", "right"),
                 column("target", str(year), "money", "right"),
                 column("variacion_absoluta", "Variacion absoluta", "money", "right"),
                 column("variacion_relativa", "Variacion %", "percent", "right"),
                 column("vertical_base", f"Vertical {base_year}", "percent", "right"),
                 column("vertical_target", f"Vertical {year}", "percent", "right"),
                 column("nota", "Nota")],
                _comparative_rows(rows),
                [analysis["legend"]["horizontal"], analysis["legend"]["vertical"],
                 analysis["legend"]["base_cero"], analysis["legend"]["base_negativa"]],
            ))

    def add_extras():
        if not result.get("extras"):
            return
        extras = result["extras"]

        shield = extras["escudo_fiscal"]
        blocks.append(block(
            "1. Escudo fiscal de depreciacion y amortizacion",
            [column("concepto", "Concepto"), column("valor", "Importe", "money", "right"),
             column("detalle", "Detalle")],
            [
                {"concepto": "Depreciacion del periodo", "valor": shield["depreciacion"],
                 "detalle": ""},
                {"concepto": "Amortizacion del periodo", "valor": shield["amortizacion"],
                 "detalle": ""},
                {"concepto": "Escudo fiscal", "valor": shield["valor"],
                 "detalle": shield["substitution"], "_kind": "total"},
                {"concepto": "UAI sin depreciacion ni amortizacion",
                 "valor": shield["escenario_sin_gastos"]["uai"], "detalle": ""},
                {"concepto": "ISR sin esos gastos",
                 "valor": shield["escenario_sin_gastos"]["isr"], "detalle": ""},
                {"concepto": "Utilidad neta sin esos gastos",
                 "valor": shield["escenario_sin_gastos"]["utilidad_neta"], "detalle": ""},
                {"concepto": "Flujo de operacion sin esos gastos",
                 "valor": shield["escenario_sin_gastos"]["flujo_operacion"],
                 "detalle": shield["escenario_sin_gastos"]["nota"]},
            ],
            [shield["formula"]],
        ))

        cost = extras["costo_despues_impuestos"]
        blocks.append(block(
            "2. Costo despues de impuestos",
            [column("concepto", "Concepto"), column("gasto", "Gasto", "money", "right"),
             column("ahorro_fiscal", "Ahorro fiscal", "money", "right"),
             column("costo_neto", "Costo neto", "money", "right"),
             column("substitution", "Sustitucion")],
            cost["items"] + [{
                "concepto": "Total", "gasto": cost["total"]["gasto"],
                "ahorro_fiscal": cost["total"]["ahorro_fiscal"],
                "costo_neto": cost["total"]["costo_neto"], "substitution": "",
                "_kind": "total",
            }],
            [cost["formula"]],
        ))

        book = extras["valor_libros_pu"]
        blocks.append(block(
            "3. Valor en libros, UPA, DPA y precio/utilidad",
            [column("concepto", "Concepto"), column("valor", "Valor", "money", "right"),
             column("detalle", "Formula o motivo")],
            [
                {"concepto": "Acciones en circulacion", "valor": book["acciones"], "detalle": ""},
                {"concepto": "Patrimonio comun", "valor": book["patrimonio_comun"], "detalle": ""},
                {"concepto": "Valor en libros por accion", "valor": book["valor_libros"],
                 "detalle": book["valor_libros_substitution"]},
                {"concepto": "UPA", "valor": book["upa"], "detalle": book["upa_formula"]},
                {"concepto": "DPA", "valor": book["dpa"], "detalle": book["dpa_substitution"]},
                {"concepto": "Precio de mercado", "valor": book["precio_mercado"],
                 "detalle": book["precio_mercado_nota"]},
                {"concepto": "Razon precio/utilidad", "valor": book["pu"],
                 "detalle": book["pu_reason"] or book["pu_formula"]},
            ],
        ))

        products = extras["ventas_por_producto"]
        blocks.append(block(
            "4. Ventas por producto",
            [column("producto", "Producto"), column("unidades", "Unidades", "number", "right"),
             column("precio_unitario", "Precio unitario", "money", "right"),
             column("importe", "Importe", "money", "right"),
             column("participacion", "Participacion", "percent", "right")],
            products["items"] + [
                {"producto": "Total de productos", "importe": products["total_productos"],
                 "_kind": "total"},
                {"producto": "Ventas brutas contables",
                 "importe": products["ventas_brutas_contables"]},
                {"producto": "Diferencia", "importe": products["diferencia"], "_kind": "total"},
            ],
            [products["formula"], products["nota"]],
        ))

        bridge = extras["utilidad_vs_flujo"]
        blocks.append(block(
            "5. Utilidad neta frente al flujo de operacion",
            [column("year", "Periodo"), column("utilidad_neta", "Utilidad neta", "money", "right"),
             column("flujo_operacion", "Flujo de operacion", "money", "right"),
             column("diferencia", "Diferencia", "money", "right"),
             column("reason", "Nota")],
            bridge["series"],
            [bridge["formula"], bridge["nota"]],
        ))
        blocks.append(block(
            "5.1 Puente de la utilidad al flujo",
            [column("concepto", "Concepto"), column("valor", "Importe", "money", "right")],
            bridge["puente"],
        ))
        blocks.append(block(
            "5.2 Principales ajustes de capital de trabajo",
            [column("code", "Codigo"), column("name", "Cuenta"),
             column("variacion", "Variacion", "money", "right"),
             column("efecto", "Efecto en el flujo", "money", "right")],
            bridge["principales_ajustes_capital_trabajo"],
        ))

        dupont = extras["dupont_descompuesto"]
        blocks.append(block(
            "6. Du Pont descompuesto por sustitucion secuencial",
            [column("paso", "Paso"), column("descripcion", "Descripcion"),
             column("valor", "ROE", "percent", "right")],
            dupont["pasos"],
            [dupont["formula"], dupont["orden"]],
        ))
        blocks.append(block(
            "6.1 Efectos en puntos porcentuales",
            [column("factor", "Factor"), column("detalle", "Calculo"),
             column("efecto", "Efecto", "percent", "right")],
            dupont["efectos"] + [
                {"factor": "Suma de efectos", "detalle": "R3 - R0",
                 "efecto": dupont["suma_efectos"], "_kind": "total"},
                {"factor": "Cambio del ROE", "detalle": "ROE objetivo - ROE base",
                 "efecto": dupont["cambio_roe"], "_kind": "total"},
            ],
        ))

        credit = extras["costo_politica_credito"]
        blocks.append(block(
            "7. Costo de la politica de credito",
            [column("concepto", "Concepto"), column("valor", "Valor", "money", "right"),
             column("detalle", "Detalle")],
            [
                {"concepto": "PPC real (dias)", "valor": credit["ppc_real"],
                 "detalle": credit["ppc_substitution"]},
                {"concepto": "PPC industria (dias)", "valor": credit["ppc_industria"],
                 "detalle": ""},
                {"concepto": "Ventas diarias a credito",
                 "valor": credit["ventas_diarias_credito"], "detalle": ""},
                {"concepto": "Costo de la politica de credito", "valor": credit["valor"],
                 "detalle": credit["substitution"] or credit["reason"] or "", "_kind": "total"},
                {"concepto": "Interpretacion", "valor": None,
                 "detalle": credit["interpretacion"] or ""},
            ],
            [credit["formula"]],
        ))

    def add_capture():
        if balances is None:
            return
        rows = []
        for row in balances["rows"]:
            rows.append({
                "code": row["code"],
                "name": (f"{row['display_name']} ({row['secondary_name']})"
                         if row.get("secondary_name") else row["display_name"]),
                "bucket": row.get("report_bucket_label") or row.get("report_bucket") or "",
                "debit": row["debit"],
                "credit": row["credit"],
                "estado": "Solo lectura (ISR calculado)" if row.get("readonly") else "Editable",
            })
        totals = balances["totals"]
        rows.append({"code": "", "name": "Totales", "bucket": "",
                     "debit": totals["debe"], "credit": totals["haber"], "estado": "",
                     "_kind": "total"})
        rows.append({"code": "", "name": "Diferencia", "bucket": "",
                     "debit": totals["diferencia"], "credit": None, "estado": "",
                     "_kind": "total"})
        blocks.append(block(
            f"Captura de datos {balances['period']['year']} "
            f"({balances['period']['input_type_label']})",
            [column("code", "Codigo"), column("name", "Cuenta"), column("bucket", "Rubro"),
             column("debit", "Debe", "money", "right"),
             column("credit", "Haber", "money", "right"), column("estado", "Estado")],
            rows,
            [f"Cuentas en el periodo: {totals['cuentas']}"],
        ))

    def add_validation():
        rows = []
        for check in validation["checks"]:
            rows.append({
                "label": check["label"],
                "status": STATUS_LABELS.get(check["status"], check["status"]),
                "message": check["message"],
                "formula": check["formula"],
            })
        blocks.append(block(
            "Panel de validacion",
            [column("label", "Concepto"), column("status", "Estado"),
             column("message", "Mensaje"), column("formula", "Formula")],
            rows,
            [validation["message"]],
        ))

    builders = {
        "captura": [add_capture, add_validation],
        "resultados": [add_income],
        "balance": [add_balance],
        "flujo": [add_cashflow],
        "razones": [add_ratios],
        "analisis": [add_analysis],
        "indicadores": [add_extras],
        "validacion": [add_validation],
        "completo": [add_capture, add_income, add_balance, add_cashflow, add_ratios,
                     add_analysis, add_extras, add_validation],
    }
    if module not in builders:
        raise KeyError(module)
    for builder in builders[module]:
        builder()

    warnings = [
        f"[{w['level']}] {w['message']}" for w in result.get("warnings", [])
    ]
    return {
        "module": module,
        "title": MODULES[module],
        "subtitle": (
            f"Industrias Plasticas Altamira, S.A. - periodo {year}"
            + (f" comparado con {base_year}" if base_year else "")
        ),
        "scenario": result.get("scenario", {}).get("name", ""),
        "provisional": validation["provisional"],
        "provisional_message": validation["message"],
        "calculated_at": result["meta"]["calculado_en"],
        "calc_version": result["meta"]["version_calculo"],
        "warnings": warnings,
        "blocks": blocks,
    }

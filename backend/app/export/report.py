"""Armado de los reportes exportables (RF-13).

Convierte el resultado del motor en bloques tabulares neutrales que luego se
renderizan a XLSX y PDF. Cada reporte lleva periodo, formulas o resultados
pertinentes y la alerta de provisionalidad cuando corresponde.
"""

from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from ..engine.ratios import readable_substitution

MODULES = {
    "captura": "Captura de datos",
    "resultados": "Estado de resultados",
    "balance": "Balance general",
    "flujo": "Flujo de efectivo",
    "razones": "Razones financieras",
    "analisis": "Análisis horizontal y vertical",
    "indicadores": "Indicadores complementarios",
    "validacion": "Panel de validación",
    "completo": "Reporte completo",
}

STATUS_LABELS = {
    "favorable": "Favorable",
    "aceptable": "Aceptable (hasta 10%)",
    "desfavorable": "Desfavorable (más de 10%)",
    "no_calculable": "No calculable",
    "ok": "Correcto",
    "aviso": "Aviso",
    "error": "Error",
    "no_aplica": "No aplica",
}

# Colores del semaforo en XLSX y PDF (verde, amarillo, rojo, gris).
STATUS_FILLS = {
    "favorable": "D1FAE5",
    "aceptable": "FEF3C7",
    "desfavorable": "FEE2E2",
    "no_calculable": "E5E7EB",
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


def _without_redundant_subtotals(lines, base_lines=None) -> List[dict]:
    """Quita los subtotales que solo repiten una cuenta ya listada (en ambos años).

    Misma regla que la pantalla del estado de resultados: es solo presentacion,
    los subtotales de dos o mas cuentas y los totales del estado se conservan.
    """
    def detail_codes(items):
        return {l.get("account_code") for l in items or [] if l["kind"] == "detalle"}

    codes, base_codes = detail_codes(lines), detail_codes(base_lines)
    base_by_key = {l["key"]: l for l in base_lines or []}
    redundant = set()
    for line in lines:
        sources = line.get("sources") or []
        if line["kind"] != "subtotal" or len(sources) != 1 or sources[0] not in codes:
            continue
        base = base_by_key.get(line["key"])
        if base is not None:
            base_sources = base.get("sources") or []
            if len(base_sources) > 1 or (base_sources and (
                    base_sources[0] != sources[0] or sources[0] not in base_codes)):
                continue
        redundant.add(line["key"])
    return [line for line in lines if line["key"] not in redundant]


def _line_rows(lines, *, exact: bool = False) -> List[dict]:
    rows = []
    for line in lines:
        rows.append({
            "label": _label(line),
            "amount": line["amount"],
            "formula": line.get("formula") or "",
            "substitution": readable_substitution(line.get("substitution") or "", exact=exact),
            "note": line.get("note") or "",
            "_kind": line["kind"],
            "_key": line["key"],
        })
    return rows


def _comparative_rows(rows) -> List[dict]:
    out = []
    for row in rows:
        if row["kind"] == "grupo":
            out.append({"label": row["label"], "_kind": "grupo"})
            continue
        label = _label(row)
        if not row.get("secondary_label") and row.get("catalog_label"):
            label = f"{label} ({row['catalog_label']})"
        vertical_na = row.get("vertical_aplica") is False

        def value(key, missing="N/D"):
            # Un dato faltante se exporta como texto N/D (o N/A), nunca como cero.
            amount = row.get(key)
            return missing if amount is None else amount

        tone_fill = TONE_FILLS.get(row.get("tono") or "")
        out.append({
            "label": label,
            "base": value("amount_base"),
            "target": value("amount_target"),
            "variacion_absoluta": value("variacion_absoluta"),
            "variacion_relativa": value("variacion_relativa"),
            "vertical_base": "N/A" if vertical_na else value("vertical_base"),
            "vertical_target": "N/A" if vertical_na else value("vertical_target"),
            "nota": (row.get("variacion_nota") or row.get("variacion_reason")
                     or row.get("vertical_reason") or ""),
            "_kind": row["kind"],
            "_key": row["key"],
            "_fills": ({"variacion_absoluta": tone_fill, "variacion_relativa": tone_fill}
                       if tone_fill else {}),
        })
    return out


# Color de la variacion en el analisis horizontal segun su efecto en la utilidad.
TONE_FILLS = {"favorable": "D1FAE5", "desfavorable": "FEE2E2"}


def build_report(result: dict, module: str, balances: Optional[dict] = None, *,
                 income_comparative: bool = True) -> dict:
    meta = result["meta"]
    year = meta["year"]
    base_year = meta["base_year"]
    validation = result["validation"]
    blocks: List[dict] = []

    def add_income():
        income = result["income"]
        if not income["available"]:
            blocks.append(block(f"Estado de resultados {year}", [column("label", "Concepto")], [],
                                [income["warnings"][0]["message"]]))
            return
        if income_comparative and result.get("analysis") and result.get("income_base"):
            comparative = _comparative_rows(result["analysis"]["income_rows"])
            for row in comparative:
                if row.get("_key") == "upa":
                    row["_types"] = dict.fromkeys(("base", "target", "variacion_absoluta"), "upa")
            blocks.append(block(
                f"Estado de resultados comparativo {base_year} - {year}",
                [column("label", "Concepto"), column("base", str(base_year), "income_money", "right"),
                 column("target", str(year), "income_money", "right"),
                 column("variacion_absoluta", "Variación absoluta", "income_money", "right"),
                 column("variacion_relativa", "Variación %", "percent", "right")],
                comparative,
            ))
        base_lines = (result.get("income_base") or {}).get("lines") if income_comparative else None
        detail = _line_rows(_without_redundant_subtotals(income["lines"], base_lines), exact=True)
        for row in detail:
            if row["_key"] == "upa":
                row["_types"] = {"amount": "upa"}
        blocks.append(block(
            f"Estado de resultados {year} con fórmulas",
            [column("label", "Concepto"), column("amount", "Importe", "income_money", "right"),
             column("formula", "Fórmula"), column("substitution", "Sustitución"),
             column("note", "Nota")],
            detail,
            ["El gasto de ISR se calcula automáticamente. La contrapartida se registra en Captura.",
             f"Tasa de ISR aplicada: {income['isr_detail']['tasa']}"],
        ))

    def add_balance():
        if result.get("analysis"):
            blocks.append(block(
                f"Balance general comparativo {base_year} - {year}",
                [column("label", "Concepto"), column("base", str(base_year), "money", "right"),
                 column("target", str(year), "money", "right"),
                 column("variacion_absoluta", "Variación absoluta", "money", "right"),
                 column("variacion_relativa", "Variación %", "percent", "right")],
                _comparative_rows(result["analysis"]["balance_rows"]),
            ))
        blocks.append(block(
            f"Balance general {year} con fórmulas",
            [column("label", "Concepto"), column("amount", "Importe", "money", "right"),
             column("formula", "Fórmula"), column("substitution", "Sustitución")],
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
                                ["No hay período comparativo cargado para construir el flujo."]))
            return
        flow = result["cashflow"]
        blocks.append(block(
            f"Flujo de efectivo indirecto {year} (base {base_year})",
            [column("label", "Concepto"), column("amount", "Importe", "money", "right"),
             column("formula", "Fórmula"), column("substitution", "Sustitución")],
            _line_rows(flow["lines"]),
            [f"FCL = {flow['fcl_detail']['formula']} = {flow['fcl_detail']['valor']}",
             "No se crean ajustes artificiales para cuadrar la conciliación."],
        ))
        blocks.append(block(
            "Cambios en el capital de trabajo",
            [column("code", "Código"), column("name", "Cuenta"),
             column("variacion", "Variación del saldo", "money", "right"),
             column("efecto", "Efecto en el flujo", "money", "right")],
            flow["working_capital"],
        ))

    def add_ratios():
        if not result.get("ratios"):
            blocks.append(block("Razones financieras", [column("label", "Concepto")], [],
                                ["Se requiere un periodo comparativo."]))
            return
        ratios = result["ratios"]

        def value_or_reason(value, reason):
            return value if value is not None else (reason or "N/D")

        rows = []
        for ratio in ratios["ratios"]:
            target_note = " (provisional)" if ratio.get("provisional") else ""
            base_note = " (provisional)" if ratio.get("provisional_base") else ""
            rows.append({
                "category": ratio["category"],
                "label": ratio["label"],
                "formula": ratio["formula"],
                "base": value_or_reason(ratio["value_base"], ratio.get("reason_base")),
                "status_base": STATUS_LABELS.get(ratio.get("status_base"),
                                                 ratio.get("status_base")) + base_note,
                "target": value_or_reason(ratio["value"], ratio.get("reason")),
                "status": STATUS_LABELS.get(ratio["status"], ratio["status"]) + target_note,
                "industry": ratio["industry"],
                "difference_base": ratio.get("difference_base"),
                "difference": ratio["difference"],
                "trend": TREND_LABELS.get(ratio["trend"], ratio["trend"]),
                "substitution": (ratio.get("substitution_display") or ratio["substitution"])
                if ratio["value"] is not None else (ratio["reason"] or "N/D"),
                "_unit": ratio["unit"],
                "_fills": {
                    "status_base": STATUS_FILLS.get(ratio.get("status_base")),
                    "status": STATUS_FILLS.get(ratio["status"]),
                },
            })
        # El tipo "unit" formatea cada fila segun su propia unidad (%, veces, días);
        # "unit_points" presenta las diferencias de porcentajes en puntos porcentuales.
        kind = "unit"
        notes = [
            ratios.get("criterio_semaforo") or "",
            "Diferencia = razón − promedio de la industria; en las razones expresadas en "
            "porcentaje se presenta en puntos porcentuales (pp).",
            "Los porcentajes se presentan con dos decimales; internamente son fracciones.",
            "Año comercial de 360 días; cuentas por cobrar netas de estimación.",
        ]
        notes += [alert["message"] for alert in ratios.get("alertas", [])]
        blocks.append(block(
            f"Las 13 razones financieras {base_year} - {year}",
            [column("category", "Categoría"), column("label", "Razón"),
             column("formula", "Fórmula"),
             column("base", str(base_year), kind, "right"),
             column("status_base", f"Semáforo {base_year}"),
             column("target", str(year), kind, "right"),
             column("status", f"Semáforo {year}"),
             column("industry", "Industria", kind, "right"),
             column("difference_base", f"Diferencia {base_year}", "unit_points", "right"),
             column("difference", f"Diferencia {year}", "unit_points", "right"),
             column("trend", "Tendencia"),
             column("substitution", f"Sustitución {year}")],
            rows,
            [note for note in notes if note],
        ))
        dupont = ratios["dupont"]
        dupont_rows = []
        for serie in dupont["series"]:
            reason = serie.get("reason")
            dupont_rows.append({
                **serie,
                "roe": value_or_reason(serie["roe"], reason),
                "multiplicador": value_or_reason(serie["multiplicador"], reason),
                "roe_directo": value_or_reason(serie.get("roe_directo"), reason),
                "_unit": "porcentaje",
                "concilia": ("Sí" if serie.get("concilia") else
                             ("No válida" + (f": {serie['motivo_conciliacion']}"
                                             if serie.get("motivo_conciliacion") else ""))
                             if serie.get("concilia") is False else "N/D"),
                "_fills": {"concilia": "D1FAE5" if serie.get("concilia") else
                           "FEE2E2" if serie.get("concilia") is False else None},
            })
        conciliation = dupont.get("conciliacion") or {}
        blocks.append(block(
            "Análisis Du Pont",
            [column("year", "Período"),
             column("margen", "Margen", "percent", "right"),
             column("rotacion_activos", "Rotación de activos", "ratio", "right"),
             column("multiplicador", "Multiplicador de capital", "ratio", "right"),
             column("roa", "ROA", "percent", "right"),
             column("roe", "ROE Du Pont", "percent", "right"),
             column("roe_directo", "ROE directo", "percent", "right"),
             column("diferencia_roe", "Diferencia", "unit_points", "right"),
             column("concilia", "Concilia")],
            dupont_rows,
            [dupont["formula_roa"], dupont["formula_roe"],
             ("Conciliación válida: " if conciliation.get("valida") else
              "CONCILIACIÓN NO VÁLIDA: ") + (conciliation.get("mensaje") or "")],
        ))
        blocks.append(block(
            "Comentarios de interpretación por categoría",
            [column("category", "Categoría"), column("text", "Comentario")],
            [{"category": c["category"],
              "text": "\n".join(f"- {p}" for p in c.get("puntos", [])) or c["text"]}
             for c in ratios["comments"]],
            ["Comentarios generados por reglas a partir de los datos de este escenario; "
             "cambian si cambian los saldos."],
        ))

    def add_analysis():
        if not result.get("analysis"):
            return
        analysis = result["analysis"]
        legend = analysis["legend"]
        notes = [legend[key] for key in ("horizontal", "vertical", "base_cero", "base_negativa",
                                         "contracuentas", "colores", "datos_faltantes", "upa")
                 if legend.get(key)]
        missing = (analysis.get("datos_disponibles") or {}).get("mensaje")
        if missing:
            notes.insert(0, missing)
        for title, rows in (
            (f"Análisis horizontal y vertical - resultados {base_year} - {year}",
             analysis["income_rows"]),
            (f"Análisis horizontal y vertical - balance {base_year} - {year}",
             analysis["balance_rows"]),
        ):
            blocks.append(block(
                title,
                [column("label", "Concepto"),
                 column("base", str(base_year), "money", "right"),
                 column("target", str(year), "money", "right"),
                 column("variacion_absoluta", "Variación absoluta", "money", "right"),
                 column("variacion_relativa", "Variación %", "percent", "right"),
                 column("vertical_base", f"Vertical {base_year}", "percent", "right"),
                 column("vertical_target", f"Vertical {year}", "percent", "right"),
                 column("nota", "Nota")],
                _comparative_rows(rows),
                notes,
            ))
        blocks.append(block(
            f"Variaciones absolutas más relevantes {base_year} - {year}",
            [column("label", "Partida (nombre del PDF)"), column("catalog_label", "Catálogo"),
             column("estado", "Estado"), column("value", "Variación absoluta", "money", "right"),
             column("efecto", "Efecto")],
            [{"label": item["label"], "catalog_label": item.get("catalog_label") or "",
              "estado": item.get("estado", ""), "value": item["value"],
              "efecto": {"favorable": "Favorece la utilidad",
                         "desfavorable": "Perjudica la utilidad"}.get(item.get("tono"),
                                                                     "Sin calificar (balance)"),
              "_fills": ({"value": TONE_FILLS[item["tono"]]}
                         if item.get("tono") in TONE_FILLS else {})}
             for item in analysis["charts"]["variaciones_relevantes"]],
            ["Datos del gráfico de variaciones: solo cuentas con datos en ambos años."],
        ))

    def add_extras():
        if not result.get("extras"):
            return
        extras = result["extras"]

        def nd(value, missing="N/D"):
            # Un dato faltante se exporta como texto, nunca como cero.
            return missing if value is None else value

        shield = extras["escudo_fiscal"]
        without = shield["escenario_sin_gastos"]
        current = shield["escenario_actual"]
        blocks.append(block(
            "1. Escudo fiscal de depreciación y amortización",
            [column("concepto", "Concepto"), column("actual", "Actual", "money", "right"),
             column("sin_gastos", "Sin esos gastos", "money", "right"),
             column("detalle", "Detalle")],
            [
                {"concepto": "Depreciación + amortización", "actual": shield["base"],
                 "sin_gastos": "—", "detalle": shield.get("substitution_display", "")},
                {"concepto": "Escudo fiscal teórico", "actual": shield.get("teorico", shield["valor"]),
                 "sin_gastos": "—", "detalle": shield["formula"], "_kind": "total"},
                {"concepto": "Ahorro fiscal efectivo del período",
                 "actual": shield.get("ahorro_efectivo"), "sin_gastos": "—",
                 "detalle": shield.get("ahorro_efectivo_display", ""), "_kind": "total"},
                {"concepto": "UAI", "actual": current["uai"], "sin_gastos": without["uai"],
                 "detalle": ""},
                {"concepto": "ISR", "actual": current["isr"], "sin_gastos": without["isr"],
                 "detalle": ""},
                {"concepto": "Utilidad neta", "actual": current["utilidad_neta"],
                 "sin_gastos": without["utilidad_neta"], "detalle": ""},
                {"concepto": "Flujo de operación", "actual": nd(current["flujo_operacion"]),
                 "sin_gastos": nd(without["flujo_operacion"]), "detalle": without["nota"]},
            ],
            [note for note in (shield.get("advertencia"),) if note],
        ))

        cost = extras["costo_despues_impuestos"]
        blocks.append(block(
            "2. Costo después de impuestos",
            [column("concepto", "Concepto"), column("gasto", "Gasto", "money", "right"),
             column("ahorro_fiscal", "Ahorro teórico", "money", "right"),
             column("costo_neto", "Costo neto teórico", "money", "right"),
             column("ahorro_efectivo", "Ahorro efectivo", "money", "right"),
             column("costo_neto_efectivo", "Costo neto efectivo", "money", "right"),
             column("substitution", "Sustitución")],
            [{**item, "substitution": item.get("substitution_display", item["substitution"])}
             for item in cost["items"]] + [{
                "concepto": "Total", "gasto": cost["total"]["gasto"],
                "ahorro_fiscal": cost["total"]["ahorro_fiscal"],
                "costo_neto": cost["total"]["costo_neto"],
                "ahorro_efectivo": cost["total"].get("ahorro_efectivo"),
                "costo_neto_efectivo": cost["total"].get("costo_neto_efectivo"),
                "substitution": "", "_kind": "total",
            }],
            [cost["formula"], "Efectivo: " + cost.get("formula_efectiva", "")]
            + [note for note in (cost.get("advertencia"),) if note],
        ))

        book = extras["valor_libros_pu"]
        comparison = book.get("comparativo") or []
        years = [str(row["year"]) for row in comparison]

        def book_row(concept, key, kind="money", reason_key=None, total=False):
            row = {"concepto": concept, "_kind": "total" if total else "detalle"}
            reasons = []
            for item in comparison:
                value = item.get(key)
                row[str(item["year"])] = nd(value)
                if reason_key and item.get(reason_key):
                    reasons.append(f"{item['year']}: {item[reason_key]}")
            row["detalle"] = "; ".join(reasons)
            return row

        blocks.append(block(
            f"3. Valor en libros, UPA, DPA y precio/utilidad {' - '.join(years)}",
            [column("concepto", "Concepto")]
            + [column(year, year, "money", "right") for year in years]
            + [column("detalle", "Fórmula o motivo")],
            [
                book_row("Patrimonio común", "patrimonio_comun"),
                book_row("Acciones en circulación", "acciones"),
                book_row("Valor en libros por acción", "valor_libros",
                         reason_key="valor_libros_reason", total=True),
                book_row("Utilidad por acción (UPA)", "upa", reason_key="upa_reason"),
                book_row("Dividendo por acción (DPA)", "dpa", reason_key="dpa_reason"),
                book_row("Pago de dividendos (DPA / UPA)", "pago_dividendos",
                         reason_key="pago_dividendos_reason"),
                book_row("Precio de mercado", "precio_mercado"),
                book_row("Razón precio/utilidad (P/U)", "pu", reason_key="pu_reason"),
            ],
            [book["valor_libros_formula"], book["upa_formula"], book["dpa_formula"],
             book["pu_formula"], book["precio_mercado_nota"]],
        ))

        products = extras["ventas_por_producto"]
        if products.get("sin_datos"):
            product_rows = [{"producto": products["mensaje"], "_kind": "detalle"}]
        else:
            product_rows = products["items"] + [
                {"producto": "Total de productos", "importe": products["total_productos"],
                 "_kind": "total"},
                {"producto": "Ventas brutas contables",
                 "importe": products["ventas_brutas_contables"]},
                {"producto": "Diferencia", "importe": products["diferencia"], "_kind": "total"},
            ]
        blocks.append(block(
            "4. Ventas por producto",
            [column("producto", "Producto"), column("unidades", "Unidades", "number", "right"),
             column("precio_unitario", "Precio unitario", "money", "right"),
             column("importe", "Importe", "money", "right"),
             column("participacion", "Participación", "percent", "right")],
            product_rows,
            [products["formula"], products["nota"]],
        ))

        bridge = extras["utilidad_vs_flujo"]
        series_rows = []
        for item in bridge["series"]:
            groups = "; ".join(
                f"{g['nombre']}: {g['efecto']:,.2f} ({g['sentido']})"
                for g in item.get("principales_grupos") or [])
            series_rows.append({
                "year": item["year"], "utilidad_neta": nd(item["utilidad_neta"]),
                "flujo_operacion": nd(item["flujo_operacion"]),
                "diferencia": nd(item["diferencia"]),
                "grupos": groups or (item.get("reason") or "N/D"),
            })
        blocks.append(block(
            "5. Utilidad neta frente al flujo de operación",
            [column("year", "Período"), column("utilidad_neta", "Utilidad neta", "money", "right"),
             column("flujo_operacion", "Flujo de operación", "money", "right"),
             column("diferencia", "Diferencia", "money", "right"),
             column("grupos", "Tres grupos de capital de trabajo que más la explican")],
            series_rows,
            [bridge["formula"], bridge["nota"]],
        ))
        blocks.append(block(
            "5.1 Puente de la utilidad al flujo",
            [column("concepto", "Concepto"), column("valor", "Importe", "money", "right")],
            bridge["puente"],
        ))
        detail_rows = []
        for year_key, rows in (bridge.get("desglose_por_cuenta") or {}).items():
            for row in rows:
                effect = row["efecto"]
                detail_rows.append({
                    "year": year_key, "code": row["code"],
                    "name": row["name"] + (f" ({row['secondary_name']})"
                                           if row.get("secondary_name") else ""),
                    "efecto": effect,
                    "sentido": ("libera efectivo" if effect > 0 else
                                "consume efectivo" if effect < 0 else "sin efecto"),
                })
        blocks.append(block(
            "5.2 Desglose por cuenta del capital de trabajo",
            [column("year", "Período"), column("code", "Código"), column("name", "Cuenta"),
             column("efecto", "Efecto en el flujo", "money", "right"),
             column("sentido", "Sentido")],
            detail_rows,
        ))

        dupont = extras["dupont_descompuesto"]
        blocks.append(block(
            "6. Du Pont descompuesto por sustitución secuencial",
            [column("paso", "Paso"), column("descripcion", "Descripción"),
             column("valor", "ROE", "percent", "right")],
            [{**step, "valor": nd(step["valor"])} for step in dupont["pasos"]] + [
                {"paso": "", "descripcion": "ROE directo del año base",
                 "valor": nd(dupont.get("roe_directo_base"))},
                {"paso": "", "descripcion": "ROE directo del año objetivo",
                 "valor": nd(dupont.get("roe_directo_objetivo"))},
            ],
            [dupont["formula"], dupont["orden"], dupont.get("nota_orden", "")],
        ))
        blocks.append(block(
            "6.1 Efectos en puntos porcentuales",
            [column("factor", "Factor"), column("detalle", "Cálculo"),
             column("efecto", "Efecto", "unit_points", "right")],
            [{**effect, "efecto": nd(effect["efecto"]), "_unit": "porcentaje"}
             for effect in dupont["efectos"]] + [
                {"factor": "Suma de efectos", "detalle": "R3 − R0",
                 "efecto": nd(dupont["suma_efectos"]), "_unit": "porcentaje", "_kind": "total"},
                {"factor": "Cambio del ROE Du Pont", "detalle": "ROE objetivo − ROE base",
                 "efecto": nd(dupont["cambio_roe"]), "_unit": "porcentaje", "_kind": "total"},
            ],
            ["Suma matemática: " + ("no calculable." if dupont.get("suma_cuadra") is None
                                    else "la suma de efectos iguala R3 − R0 por construcción."),
             ("" if dupont["conciliado"] else "NO VÁLIDA. ")
             + dupont.get("conciliacion_mensaje", ""),
             dupont["nota"]],
        ))

        credit = extras["costo_politica_credito"]
        blocks.append(block(
            "7. Costo de la política de crédito",
            [column("concepto", "Concepto"), column("valor", "Valor", "money", "right"),
             column("detalle", "Detalle")],
            [
                {"concepto": "PPC real (días)", "valor": nd(credit["ppc_real"]),
                 "detalle": credit.get("ppc_substitution_display") or credit["ppc_substitution"]},
                {"concepto": "PPC industria (días)", "valor": nd(credit["ppc_industria"]),
                 "detalle": ""},
                {"concepto": "Ventas diarias a crédito",
                 "valor": nd(credit["ventas_diarias_credito"]), "detalle": ""},
                {"concepto": "Costo de la política de crédito", "valor": nd(credit["valor"]),
                 "detalle": credit.get("substitution_display") or credit["reason"] or "",
                 "_kind": "total"},
                {"concepto": "Interpretación", "valor": None,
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
            [column("code", "Código"), column("name", "Cuenta"), column("bucket", "Rubro"),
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
            "Panel de validación",
            [column("label", "Concepto"), column("status", "Estado"),
             column("message", "Mensaje"), column("formula", "Fórmula")],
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
        if module != "resultados" or w.get("module") == "income"
    ]
    return {
        "module": module,
        "title": MODULES[module],
        "subtitle": (
            f"Industrias Plásticas Altamira, S.A. - período {year}"
            + (f" comparado con {base_year}" if base_year and income_comparative else "")
        ),
        "scenario": result.get("scenario", {}).get("name", ""),
        "provisional": validation["provisional"],
        "provisional_message": validation["message"],
        "calculated_at": result["meta"]["calculado_en"],
        "calc_version": result["meta"]["version_calculo"],
        "warnings": warnings,
        "blocks": blocks,
        # Los indicadores son muchos bloques cortos: en PDF se compactan en lugar de
        # ocupar una pagina cada uno. Los demas modulos conservan su formato.
        "compacto": module == "indicadores",
    }

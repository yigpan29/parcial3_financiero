"""Proyección del estado institucional a los formatos descargables."""
from ..engine.ratios import readable_substitution
from ..engine.statement_view import COMPANY, CURRENCY
from .fmt import fmt_money
from .report import MODULES, _label, _without_redundant_subtotals, block, column


def _formal_block(title, lines, year, base_year=None, base=(), notes=()):
    by_key = {row["key"]: row for row in base}
    merged = list(lines)
    next_index = len(merged)
    for row in reversed(base):
        index = next((i for i, current in enumerate(merged) if current["key"] == row["key"]), None)
        if index is not None:
            next_index = index
        elif row["kind"] == "detalle":
            merged.insert(next_index, {**row, "amount": None})
    columns = [column("label", "Concepto")]
    if base_year is not None:
        columns.append(column("base", str(base_year), "income_money", "right"))
    columns.append(column("amount", str(year) if base_year is not None else "USD", "income_money", "right"))
    rows = []
    for line in merged:
        kind = line["kind"]
        amount_type = {"acciones": "integer", "upa": "formal_upa"}.get(line["key"], "income_money")
        other_amount = by_key.get(line["key"], {}).get("amount")
        rows.append({
            "label": _label({**line, "label": line["comparative_label"], "secondary_label": None}
                            if base_year is not None and line.get("comparative_label") else line),
            "amount": line["amount"] if kind == "grupo" or line["amount"] is not None else "N/D",
            "base": other_amount if kind == "grupo" or other_amount is not None else "N/D",
            "_types": {"amount": amount_type, "base": amount_type},
            "_kind": kind,
        })
    return block(title, columns, rows, list(notes))


def _formal_trace(lines, year, base_year, base):
    rows = []
    for period, items in ((year, lines), (base_year, base)):
        for row in items:
            if row["kind"] == "grupo" or not any(row.get(key) for key in ("formula", "sources", "note")):
                continue
            exact = readable_substitution(row.get("substitution") or "", exact=True)
            if row["key"] == "upa" and row["amount"] is not None:
                exact = f"{exact} · Valor exacto {row['amount']}"
            rows.append({
                "year": str(period), "label": _label(row), "formula": row.get("formula") or "",
                "detail": " · ".join(filter(None, (exact, ", ".join(row.get("sources") or ()),
                                                   row.get("note")))),
            })
    return block("Fórmulas y cuentas fuente", [
        column("year", "Ejercicio"), column("label", "Concepto"),
        column("formula", "Fórmula"), column("detail", "Sustitución, fuentes y notas"),
    ], rows)


def build_formal_report(result, module, views, comparative):
    year = result["meta"]["year"]
    base_year = result["meta"]["base_year"] if comparative else None
    validation = result["validation"]
    title = "Estado de flujo de efectivo" if module == "flujo" else MODULES[module]
    key = {"resultados": "income", "balance": "balance", "flujo": "cashflow"}[module]
    lines = views[key]
    base = views.get(key + "_base", []) if base_year is not None else []
    notes = []
    if module == "resultados":
        lines = _without_redundant_subtotals(lines, base)
    elif module == "balance":
        check = result["balance"]["checks"]["cuadre"]
        notes.append(f"Cuadre del balance · diferencia {fmt_money(check['diferencia'])} USD.")
    elif not lines:
        notes.append(next(check["message"] for check in validation["checks"] if check["key"] == "caja"))
    elif base_year is not None and not base:
        notes.append(f"El ejercicio {base_year} carece de saldos iniciales para calcular su flujo.")
    blocks = [_formal_block(title, lines, year, base_year, base, notes)]
    trace_lines, trace_base = list(lines), list(base)

    if module == "balance":
        retained = views["retained"]
        check = result["balance"]["checks"]["retenidas"]
        note = (f"Conciliación · esperado {fmt_money(check['esperado'])} "
                f"· registrado {fmt_money(check['registrado'])} "
                f"· diferencia {fmt_money(check['diferencia'])} USD (base {check['base_year']})."
                if check else "Conciliación de utilidades retenidas no disponible.")
        blocks.append(_formal_block("Estado de utilidades retenidas", retained, year, notes=[note]))
        trace_lines.extend(retained)
    if module == "flujo" and views["free_cash"]:
        free = [views["free_cash"]]
        free_base = [views["free_cash_base"]] if views.get("free_cash_base") else []
        blocks.append(_formal_block("Flujo de efectivo libre", free, year, base_year, free_base, [
            "FEL = Flujo de operación − Compra de activos fijos − Dividendos pagados.",
        ]))
        trace_lines.extend(free)
        trace_base.extend(free_base)
    trace = _formal_trace(trace_lines, year, base_year, trace_base)
    if trace["rows"]:
        blocks.append(trace)

    period = (f"Al 31 de diciembre de {year}" if module == "balance"
              else f"Del 1 de enero al 31 de diciembre de {year}")
    if base_year is not None:
        period += f", comparativo con {base_year}"
    return {
        "title": title, "subtitle": period + ".", "company": COMPANY, "currency": CURRENCY,
        "method": "Método indirecto." if module == "flujo" else None,
        "approval_status": ("Estado del período: provisional" if validation["provisional"] else
                            "Estado del período: validado" if result["validated"] else
                            "Estado del período: borrador"),
        "scenario": result["scenario"]["name"], "provisional": validation["provisional"],
        "provisional_message": validation["message"], "calculated_at": result["meta"]["calculado_en"],
        "calc_version": result["meta"]["version_calculo"], "blocks": blocks,
        "warnings": [f"[{w['level']}] {w['message']}" for w in result.get("warnings", [])
                     if w.get("module") == key],
    }

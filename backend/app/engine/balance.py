"""RF-05 - Modulo 3: balance general.

Las contracuentas se restan dentro de su rubro (su importe de presentacion ya
es negativo). En una balanza antes del cierre el patrimonio de cierre se
calcula sin alterar la balanza: utilidades retenidas iniciales + utilidad neta
- dividendos decretados. En un periodo ya cerrado no se repite el cierre.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from .common import detail_lines, line
from .dataset import BUCKET_LABELS, Dataset
from .income import compute_income
from .money import D, ZERO, TOLERANCE


def dividends_declared(data: Dataset, year: int) -> tuple[Decimal, str]:
    """Dividendos decretados del periodo: cuenta si existe, parametro si no."""
    rows = data.by_bucket(year, "cierre_patrimonio")
    rows = [(a, v) for a, v in rows if a.has_tag("dividendos_declarados")]
    if rows:
        total = sum((v for _a, v in rows), ZERO)
        return total, "cuenta " + ", ".join(a.code for a, _v in rows)
    param = data.periods[year].dividends_declared_param
    if param is not None:
        return D(param), "parámetro del período"
    return ZERO, "sin dato"


def retained_final(data: Dataset, year: int) -> Decimal:
    """Utilidades retenidas al cierre del periodo indicado."""
    period = data.periods[year]
    initial = data.sum_tag(year, "retenidas")
    if not period.is_trial_balance:
        return initial
    net = compute_income(data, year)["totals"]["utilidad_neta"]
    dividends, _src = dividends_declared(data, year)
    return initial + net - dividends


def retained_opening(data: Dataset, year: int) -> Decimal:
    """Saldo que se arrastra tras trasladar a acumuladas el resultado separado."""
    retained = retained_final(data, year)
    if data.periods[year].is_closed:
        retained += data.sum_tag(year, "resultado_ejercicio")
    return retained


def compute_balance(data: Dataset, year: int, base_year: Optional[int] = None) -> dict:
    period = data.periods[year]
    warnings: list[dict] = []
    lines: list[dict] = []

    current = data.by_bucket(year, "activo_corriente")
    fixed = data.by_bucket(year, "activo_fijo")
    other = data.by_bucket(year, "otros_activos")
    cur_liab = data.by_bucket(year, "pasivo_corriente")
    lt_liab = data.by_bucket(year, "pasivo_largo")
    equity_rows = data.by_bucket(year, "patrimonio")

    total_current = sum((v for _a, v in current), ZERO)
    total_fixed = sum((v for _a, v in fixed), ZERO)
    total_other = sum((v for _a, v in other), ZERO)
    total_assets = total_current + total_fixed + total_other

    total_cur_liab = sum((v for _a, v in cur_liab), ZERO)
    total_lt_liab = sum((v for _a, v in lt_liab), ZERO)
    total_liab = total_cur_liab + total_lt_liab

    retained_rows = [(a, v) for a, v in equity_rows if a.has_tag("retenidas")]
    result_rows = [(a, v) for a, v in equity_rows if a.has_tag("resultado_ejercicio")]
    other_equity_rows = [(a, v) for a, v in equity_rows
                         if not a.has_tag("retenidas", "resultado_ejercicio")]
    retained_recorded = sum((v for _a, v in retained_rows), ZERO)
    posted_result = sum((v for _a, v in result_rows), ZERO)
    capital = sum((v for a, v in other_equity_rows if a.has_tag("capital_comun")), ZERO)
    additions = sum((v for a, v in other_equity_rows if a.has_tag("capital_adicional")), ZERO)
    reserves = sum((v for a, v in other_equity_rows if a.has_tag("reserva_legal")), ZERO)
    total_other_equity = sum((v for _a, v in other_equity_rows), ZERO)

    net_income: Optional[Decimal] = None
    dividends, dividends_source = dividends_declared(data, year)
    if period.input_type != "balance_cerrado":
        net_income = compute_income(data, year)["totals"]["utilidad_neta"]

    conflicts = []
    if period.is_trial_balance:
        retained_close = retained_final(data, year)
        total_equity = total_other_equity + retained_close
        conflicts = [a.code for a, v in result_rows if v]
        if conflicts:
            warnings.append({
                "code": "resultado_ya_registrado_precierre", "level": "error",
                "message": "El precierre contiene resultado ya contabilizado. Indique el tipo de período correcto o revise los saldos de cierre. El resultado se muestra una sola vez.",
                "detail": {"cuentas": conflicts, "importe_registrado": posted_result},
            })
    else:
        retained_close = retained_recorded
        total_equity = total_other_equity + retained_close + posted_result
        if net_income is not None and any(v for _, v in result_rows) and abs(net_income - posted_result) > TOLERANCE:
            conflicts = [a.code for a, v in result_rows if v]
            warnings.append({
                "code": "resultado_cierre_no_concilia", "level": "error",
                "message": "El resultado contabilizado por separado difiere del estado de resultados.",
                "detail": {"cuentas": conflicts, "registrado": posted_result, "calculado": net_income},
            })

    # ---------------- lineas ----------------
    def section(key, label, rows, subtotal, formula=""):
        lines.append(line("h_" + key, label, None, kind="grupo"))
        lines.extend(detail_lines(rows, prefix=key))
        lines.append(line(
            key, "Total " + label.lower(), subtotal, kind="subtotal",
            formula=formula or "suma de las cuentas del rubro",
            sources=[a.code for a, _v in rows],
        ))

    section("activo_corriente", BUCKET_LABELS["activo_corriente"], current, total_current)
    section("activo_fijo", BUCKET_LABELS["activo_fijo"], fixed, total_fixed,
            formula="activos fijos brutos - depreciacion acumulada")
    section("otros_activos", BUCKET_LABELS["otros_activos"], other, total_other,
            formula="intangibles - amortización acumulada + inversiones")
    lines.append(line(
        "activos_totales", "TOTAL ACTIVOS", total_assets, kind="total",
        formula="activos circulantes + activos fijos netos + otros activos",
        substitution=f"{total_current} + {total_fixed} + {total_other}",
    ))

    section("pasivo_corriente", BUCKET_LABELS["pasivo_corriente"], cur_liab, total_cur_liab)
    section("pasivo_largo", BUCKET_LABELS["pasivo_largo"], lt_liab, total_lt_liab)
    lines.append(line(
        "pasivos_totales", "Total pasivos", total_liab, kind="subtotal",
        formula="pasivos circulantes + pasivos a largo plazo",
        substitution=f"{total_cur_liab} + {total_lt_liab}",
    ))

    lines.append(line("h_patrimonio", BUCKET_LABELS["patrimonio"], None, kind="grupo"))
    lines.extend(detail_lines(other_equity_rows, prefix="patrimonio"))
    if period.is_trial_balance:
        lines.extend(detail_lines(retained_rows, prefix="retenidas_ini"))
        lines.append(line(
            "utilidad_neta_cierre", "(+) Utilidad neta del ejercicio", net_income,
            kind="subtotal", level=1, formula="resultado del estado de resultados",
        ))
        lines.append(line(
            "dividendos_cierre", "(-) Dividendos decretados", dividends,
            kind="subtotal", level=1, formula="origen: " + dividends_source,
        ))
        lines.append(line(
            "retenidas_cierre", "Utilidades retenidas al cierre", retained_close,
            kind="subtotal",
            formula="retenidas iniciales + utilidad neta - dividendos decretados",
            substitution=f"{retained_recorded} + {net_income or ZERO} - {dividends}",
        ))
    else:
        lines.extend(detail_lines(retained_rows, prefix="retenidas"))
        lines.extend(detail_lines(result_rows, prefix="resultado_registrado"))
    lines.append(line(
        "patrimonio", "Total capital contable", total_equity, kind="subtotal",
        formula="capital social + aportes + reservas + otros componentes + retenidas y resultado separado, si corresponde",
    ))
    lines.append(line(
        "pasivo_patrimonio", "TOTAL PASIVOS + CAPITAL", total_liab + total_equity, kind="total",
        formula="pasivos totales + capital contable",
        substitution=f"{total_liab} + {total_equity}",
    ))

    # ---------------- conciliaciones ----------------
    difference = total_assets - (total_liab + total_equity)
    balanced = abs(difference) <= TOLERANCE
    if not balanced:
        warnings.append({
            "code": "balance_descuadrado",
            "level": "error",
            "message": "Activos no coinciden con pasivos mas patrimonio. Resultados provisionales.",
            "detail": {"diferencia": difference},
        })

    retained_check = None
    previous_year = max((p for p in data.periods if p < year), default=None)
    previous = retained_opening(data, previous_year) if previous_year == year - 1 else None
    if previous is not None:
        if period.is_trial_balance:
            expected = previous
            actual = retained_recorded
            label = "retenidas iniciales vs. cierre del período anterior"
        elif net_income is not None:
            expected = previous + net_income - dividends - posted_result
            actual = retained_recorded
            label = "retenidas = saldo inicial + utilidad neta - dividendos"
            if posted_result:
                label += " - resultado mostrado por separado"
        else:
            expected = None
    else:
        expected = None
    if expected is not None:
        diff = actual - expected
        retained_check = {
            "label": label,
            "esperado": expected,
            "registrado": actual,
            "diferencia": diff,
            "conciliado": abs(diff) <= TOLERANCE,
            "base_year": previous_year,
        }
        if abs(diff) > TOLERANCE:
            warnings.append({
                "code": "retenidas_descuadradas",
                "level": "aviso",
                "message": "Las utilidades retenidas no concilian con el período anterior.",
                "detail": retained_check,
            })

    return {
        "year": year,
        "input_type": period.input_type,
        # Origen de los dividendos decretados: la cuenta de la balanza manda
        # sobre el parametro del periodo, que solo cubre su ausencia.
        "dividendos_origen": dividends_source,
        "lines": lines,
        "totals": {
            "activos_corrientes": total_current,
            "activos_fijos_netos": total_fixed,
            "otros_activos": total_other,
            "activos_totales": total_assets,
            "pasivos_corrientes": total_cur_liab,
            "pasivos_largo_plazo": total_lt_liab,
            "pasivos_totales": total_liab,
            "capital_social": capital,
            "aportes_adicionales": additions,
            "reservas": reserves,
            "otros_componentes_patrimoniales": total_other_equity - capital - additions - reserves,
            "resultado_registrado_separado": posted_result if not period.is_trial_balance else ZERO,
            "retenidas_iniciales": retained_recorded if period.is_trial_balance else previous,
            "retenidas_cierre": retained_close,
            "patrimonio": total_equity,
            "pasivo_patrimonio": total_liab + total_equity,
            "dividendos_decretados": dividends,
            "utilidad_neta": net_income,
        },
        "retained_opening_year": previous_year if previous is not None else None,
        "closing_conflicts": conflicts,
        "checks": {
            "cuadre": {
                "diferencia": difference,
                "conciliado": balanced,
                "formula": "activos totales - (pasivos + patrimonio)",
            },
            "retenidas": retained_check,
        },
        "warnings": warnings,
    }

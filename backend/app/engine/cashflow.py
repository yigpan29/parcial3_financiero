"""RF-06 - Modulo 4: flujo de efectivo por el metodo indirecto.

Operacion  = utilidad neta + ajustes no monetarios - aumentos de activos
             operativos + aumentos de pasivos operativos
Inversion  = cobros - pagos por activos fijos, intangibles, valores
             negociables e inversiones de largo plazo
Financiam. = cobros por deuda y capital - pagos de deuda - dividendos pagados
Conciliacion: efectivo inicial + operacion + inversion + financiamiento
             = efectivo final (solo Caja y bancos)
FCL = flujo de operacion - compras de activos fijos - dividendos pagados
"""

from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from .balance import dividends_declared
from .common import line
from .dataset import ASSET_BUCKETS, Dataset, sort_key
from .income import compute_income
from .money import ZERO, TOLERANCE

HANDLED = {
    "operacion", "inversion", "financiamiento",
    "conciliacion_caja", "sin_flujo", "cierre_sin_flujo",
}


def _accounts_for(data: Dataset, base_year: int, year: int, *cf_buckets: str) -> List:
    wanted = set(cf_buckets)
    out = []
    for code, account in data.accounts.items():
        if account.is_group or (account.cashflow_bucket or "") not in wanted:
            continue
        if data.has_balance(year, code) or data.has_balance(base_year, code):
            out.append(account)
    out.sort(key=lambda a: sort_key(a.code))
    return out


def _delta(data: Dataset, base_year: int, year: int, code: str) -> Decimal:
    return data.presentation(year, code) - data.presentation(base_year, code)


def _movements(data: Dataset, year: int, code: str, section: str) -> List:
    return [
        m for m in data.periods[year].movements
        if m.account_code == code and m.section == section
    ]


def compute_cashflow(data: Dataset, year: int, base_year: int) -> dict:
    target = data.periods[year]
    warnings: list[dict] = []
    income = compute_income(data, year)
    net_income = income["totals"]["utilidad_neta"]

    lines: list[dict] = []

    # ------------------------------------------------ operacion
    lines.append(line("h_op", "Flujo de efectivo de operación", None, kind="grupo"))
    lines.append(line(
        "op_utilidad_neta", "Utilidad neta", net_income, kind="detalle", level=1,
        formula="resultado del estado de resultados del período",
    ))

    non_cash = _accounts_for(data, base_year, year, "ajuste_no_monetario")
    total_non_cash = ZERO
    for account in non_cash:
        amount = data.presentation(year, account.code)
        total_non_cash += amount
        lines.append(line(
            "op_nm:" + account.code, "(+) " + account.display_name, amount,
            kind="detalle", level=1, account_code=account.code, sources=[account.code],
            secondary_label=account.secondary_name,
            formula="gasto no monetario del período",
        ))

    working_capital_rows = []
    operating = _accounts_for(data, base_year, year, "operacion")
    total_wc = ZERO
    for account in operating:
        delta = _delta(data, base_year, year, account.code)
        is_asset = (account.report_bucket or "") in ASSET_BUCKETS
        effect = -delta if is_asset else delta
        total_wc += effect
        # La etiqueta solo describe el movimiento; el importe no cambia. "Aumento" o
        # "disminucion" se refiere al saldo de la cuenta en valor absoluto, para que
        # una contracuenta (que se presenta en negativo) que crece diga "Aumento".
        new_size = abs(data.presentation(year, account.code))
        old_size = abs(data.presentation(base_year, account.code))
        sign = "(+)" if effect > 0 else "(-)"
        if delta == 0:
            label = "Sin variación de " + account.display_name
        elif new_size >= old_size:
            label = f"{sign} Aumento de " + account.display_name
        else:
            label = f"{sign} Disminución de " + account.display_name
        working_capital_rows.append((account, delta, effect))
        lines.append(line(
            "op_wc:" + account.code, label, effect, kind="detalle", level=1,
            account_code=account.code, sources=[account.code],
            secondary_label=account.secondary_name,
            formula=("activo operativo: -(saldo final - saldo inicial)" if is_asset
                     else "pasivo operativo: +(saldo final - saldo inicial)"),
            # La sustitucion lleva el mismo signo que la formula, para que el
            # texto mostrado iguale al importe de la linea.
            substitution=(
                ("-(" if is_asset else "")
                + f"{data.presentation(year, account.code)} - "
                + f"{data.presentation(base_year, account.code)}"
                + (")" if is_asset else "")),
        ))

    extra_operating = ZERO
    for movement in target.movements:
        if movement.section != "operacion" or movement.non_cash:
            continue
        extra_operating += movement.amount
        lines.append(line(
            "op_mov:" + movement.account_code + ":" + movement.movement_type,
            "Movimiento declarado: " + (movement.note or movement.movement_type),
            movement.amount, kind="detalle", level=1, sources=[movement.account_code],
            formula="movimiento complementario registrado por el usuario",
        ))

    operating_total = net_income + total_non_cash + total_wc + extra_operating
    lines.append(line(
        "flujo_operacion", "Flujo neto de operación", operating_total, kind="total",
        formula="utilidad neta + ajustes no monetarios +/- cambios en capital de trabajo",
        substitution=f"{net_income} + {total_non_cash} + {total_wc}"
        + (f" + {extra_operating}" if extra_operating else ""),
    ))

    # ------------------------------------------------ inversion
    lines.append(line("h_inv", "Flujo de efectivo de inversión", None, kind="grupo"))
    investing = _accounts_for(data, base_year, year, "inversion")
    investing_total = ZERO
    capex_fixed = ZERO
    declared_investments = False
    for account in investing:
        movements = _movements(data, year, account.code, "inversion")
        delta = _delta(data, base_year, year, account.code)
        if movements:
            declared_investments = True
            effect = sum((m.amount for m in movements if not m.non_cash), ZERO)
            formula = "movimientos declarados de la cuenta"
            substitution = " + ".join(str(m.amount) for m in movements if not m.non_cash)
        else:
            effect = -delta
            formula = "-(saldo bruto final - saldo bruto inicial)"
            substitution = f"-({data.presentation(year, account.code)} - {data.presentation(base_year, account.code)})"
        investing_total += effect
        if account.has_tag("activo_fijo_bruto"):
            if movements:
                capex_fixed += sum(
                    (-m.amount for m in movements
                     if not m.non_cash and m.movement_type == "compra"), ZERO
                )
            elif delta > 0:
                capex_fixed += delta
        if effect == 0:
            label = "Sin variación de " + account.display_name
        else:
            label = ("(-) Compra de " if effect < 0 else "(+) Recuperación de ") + account.display_name
        lines.append(line(
            "inv:" + account.code, label, effect, kind="detalle", level=1,
            account_code=account.code, sources=[account.code],
            secondary_label=account.secondary_name,
            formula=formula, substitution=substitution,
        ))
    lines.append(line(
        "flujo_inversion", "Flujo neto de inversión", investing_total, kind="total",
        formula="cobros - pagos por activos de largo plazo e inversiones",
    ))
    if not declared_investments and not target.no_asset_disposals:
        warnings.append({
            "code": "inversion_sin_movimientos",
            "level": "aviso",
            "message": (
                "No se declararon movimientos de activos de largo plazo: las compras se "
                "infieren del cambio de saldo bruto. Registre movimientos si hubo ventas o bajas."
            ),
            "detail": {},
        })

    # ------------------------------------------------ financiamiento
    lines.append(line("h_fin", "Flujo de efectivo de financiamiento", None, kind="grupo"))
    financing = [
        a for a in _accounts_for(data, base_year, year, "financiamiento")
        if not a.has_tag("dividendos_por_pagar", "dividendos_declarados")
    ]
    financing_total = ZERO
    for account in financing:
        movements = _movements(data, year, account.code, "financiamiento")
        if movements:
            effect = sum((m.amount for m in movements if not m.non_cash), ZERO)
            formula = "movimientos declarados de la cuenta"
        else:
            effect = _delta(data, base_year, year, account.code)
            formula = "+(saldo final - saldo inicial) del pasivo o del capital"
        financing_total += effect
        if effect == 0:
            label = "Sin variación de " + account.display_name
        else:
            label = ("(+) Aumento de " if effect > 0 else "(-) Pago de ") + account.display_name
        lines.append(line(
            "fin:" + account.code, label, effect, kind="detalle", level=1,
            account_code=account.code, sources=[account.code], formula=formula,
            secondary_label=account.secondary_name,
            substitution=f"{data.presentation(year, account.code)} - {data.presentation(base_year, account.code)}",
        ))

    declared, dividends_source = dividends_declared(data, year)
    payable_initial = data.sum_tag(base_year, "dividendos_por_pagar")
    payable_final = data.sum_tag(year, "dividendos_por_pagar")
    dividends_paid = declared + payable_initial - payable_final
    financing_total -= dividends_paid
    lines.append(line(
        "fin_dividendos", "(-) Dividendos pagados", -dividends_paid, kind="detalle", level=1,
        formula="-(dividendos decretados + dividendos por pagar iniciales - finales)",
        substitution=f"-({declared} + {payable_initial} - {payable_final})",
        note="Origen de los dividendos decretados: " + dividends_source,
    ))
    lines.append(line(
        "flujo_financiamiento", "Flujo neto de financiamiento", financing_total, kind="total",
        formula="cobros por deuda y capital - pagos de deuda - dividendos pagados",
    ))

    # ------------------------------------------------ conciliacion
    change = operating_total + investing_total + financing_total
    cash_initial = data.sum_tag(base_year, "caja")
    cash_final = data.sum_tag(year, "caja")
    expected_final = cash_initial + change
    difference = expected_final - cash_final

    lines.append(line("h_con", "Conciliación del efectivo", None, kind="grupo"))
    lines.append(line(
        "cambio_caja", "Aumento (disminución) neta de efectivo", change, kind="subtotal",
        formula="operación + inversión + financiamiento",
        substitution=f"{operating_total} + {investing_total} + {financing_total}",
    ))
    lines.append(line(
        "caja_inicial", f"Efectivo al inicio ({base_year})", cash_initial, kind="detalle",
        formula="saldo de Caja y bancos del período anterior",
    ))
    lines.append(line(
        "caja_final_calculada", "Efectivo al final (calculado)", expected_final, kind="subtotal",
        formula="efectivo inicial + cambio neto",
    ))
    lines.append(line(
        "caja_final_registrada", f"Efectivo al final registrado ({year})", cash_final,
        kind="total", formula="saldo de Caja y bancos del período",
    ))
    lines.append(line(
        "conciliacion", "Diferencia de conciliación", difference, kind="total",
        formula="efectivo final calculado - efectivo final registrado",
        note="Debe ser cero. No se crean ajustes artificiales para cuadrar.",
    ))

    reconciled = abs(difference) <= TOLERANCE
    if not reconciled:
        warnings.append({
            "code": "flujo_no_concilia",
            "level": "error",
            "message": (
                "El flujo de efectivo no concilia con el saldo de Caja y bancos. "
                "Revise movimientos faltantes o cuentas sin clasificacion de flujo."
            ),
            "detail": {"diferencia": difference},
        })

    # Cuentas de balance con cambio que no participan en ninguna seccion.
    unclassified = []
    for code, account in sorted(data.accounts.items(), key=lambda kv: sort_key(kv[0])):
        if account.is_group:
            continue
        bucket = account.report_bucket or ""
        if bucket not in ASSET_BUCKETS + ("pasivo_corriente", "pasivo_largo", "patrimonio"):
            continue
        if (account.cashflow_bucket or "") in HANDLED:
            continue
        if not (data.has_balance(year, code) or data.has_balance(base_year, code)):
            continue
        delta = _delta(data, base_year, year, code)
        if abs(delta) > TOLERANCE:
            unclassified.append({"code": code, "name": account.display_name,
                                 "secondary_name": account.secondary_name, "delta": delta})
    if unclassified:
        warnings.append({
            "code": "cuentas_sin_clasificacion_flujo",
            "level": "error",
            "message": "Hay cuentas de balance con variacion y sin clasificacion de flujo de efectivo.",
            "detail": {"cuentas": unclassified},
        })

    # Coherencia de las acumuladas con el gasto del periodo.
    accumulated_checks = []
    for tag, expense_tag, label in (
        ("depreciacion_acumulada", "depreciacion", "Depreciación"),
        ("amortizacion_acumulada", "amortizacion", "Amortización"),
    ):
        acc_delta = -( _sum_tag_delta(data, base_year, year, tag) )
        expense = data.sum_tag(year, expense_tag)
        if acc_delta == ZERO and expense == ZERO:
            continue
        diff = acc_delta - expense
        accumulated_checks.append({
            "concepto": label,
            "variacion_acumulada": acc_delta,
            "gasto_del_periodo": expense,
            "diferencia": diff,
            "conciliado": abs(diff) <= TOLERANCE,
        })
        if abs(diff) > TOLERANCE:
            warnings.append({
                "code": "acumulada_vs_gasto",
                "level": "aviso",
                "message": (
                    f"La variacion de la {label.lower()} acumulada no coincide con el gasto "
                    "del período: podría haber bajas de activos sin registrar."
                ),
                "detail": accumulated_checks[-1],
            })

    free_cash_flow = operating_total - capex_fixed - dividends_paid

    missing_rows = _missing_comparatives(data, base_year, year)
    if missing_rows:
        warnings.append({
            "code": "cuentas_sin_comparativo",
            "level": "aviso",
            "message": (
                "Hay cuentas presentes en un solo período. Se tratan como ausencia "
                "confirmada igual a cero para el comparativo."
            ),
            "detail": {"cuentas": missing_rows},
        })

    return {
        "year": year,
        "base_year": base_year,
        "lines": lines,
        "totals": {
            "flujo_operacion": operating_total,
            "flujo_inversion": investing_total,
            "flujo_financiamiento": financing_total,
            "cambio_caja": change,
            "caja_inicial": cash_initial,
            "caja_final_calculada": expected_final,
            "caja_final_registrada": cash_final,
            "diferencia_conciliacion": difference,
            "dividendos_pagados": dividends_paid,
            "compras_activos_fijos": capex_fixed,
            "fcl": free_cash_flow,
            "utilidad_neta": net_income,
            "ajustes_no_monetarios": total_non_cash,
            "cambio_capital_trabajo": total_wc,
        },
        "fcl_detail": {
            "formula": "flujo de operación - compras de activos fijos - dividendos pagados",
            "substitution": f"{operating_total} - {capex_fixed} - {dividends_paid}",
            "valor": free_cash_flow,
        },
        "working_capital": [
            {
                "code": account.code,
                "name": account.display_name,
                "secondary_name": account.secondary_name,
                "variacion": delta,
                "efecto": effect,
            }
            for account, delta, effect in working_capital_rows
        ],
        "checks": {
            "conciliacion": {
                "diferencia": difference,
                "conciliado": reconciled,
                "formula": "efectivo inicial + operación + inversión + financiamiento - efectivo final",
            },
            "acumuladas": accumulated_checks,
        },
        "warnings": warnings,
    }


def _sum_tag_delta(data: Dataset, base_year: int, year: int, tag: str) -> Decimal:
    return data.sum_tag(year, tag) - data.sum_tag(base_year, tag)


def _missing_comparatives(data: Dataset, base_year: int, year: int) -> list:
    out = []
    base = data.periods[base_year]
    target = data.periods[year]
    for code in sorted(set(base.balances) | set(target.balances), key=sort_key):
        account = data.accounts.get(code)
        if account is None or account.is_group:
            continue
        if (account.report_bucket or "") not in ASSET_BUCKETS + (
            "pasivo_corriente", "pasivo_largo", "patrimonio",
        ):
            continue
        in_base = code in base.balances
        in_target = code in target.balances
        if in_base != in_target:
            out.append({
                "code": code,
                "name": account.display_name,
                "secondary_name": account.secondary_name,
                "presente_en": year if in_target else base_year,
            })
    return out

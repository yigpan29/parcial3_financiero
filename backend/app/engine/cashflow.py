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
from .dataset import ASSET_BUCKETS, NOMINAL_BUCKETS, Dataset, sort_key
from .income import compute_income
from .money import ZERO, TOLERANCE

HANDLED = {
    "operacion", "inversion", "financiamiento",
    "conciliacion_caja", "sin_flujo", "cierre_sin_flujo",
}

SIGNED_MOVEMENTS = {"compra": -1, "venta": 1, "prestamo": 1,
                    "pago_deuda": -1, "aporte": 1, "dividendo": -1}
DISPOSAL_ADJUSTMENTS = {"eliminar_ganancia", "eliminar_perdida", "resultado_baja"}


def movement_problem(section, kind, amount, non_cash):
    if kind == "valor_en_libros_baja":
        if section != "inversion" or not non_cash or amount < ZERO:
            return "El valor en libros de la baja debe ser un importe no negativo y sin efectivo en Inversión."
    elif kind == "reclasificacion" and not non_cash:
        return "Una reclasificación se registra sin efectivo."
    elif not non_cash and kind in SIGNED_MOVEMENTS and amount * SIGNED_MOVEMENTS[kind] < ZERO:
        return "El signo del importe no corresponde al tipo de movimiento."
    return None


def statement_cashflow(data: Dataset, year: int) -> Optional[dict]:
    """La apertura del flujo es el cierre inmediato, con independencia del comparativo visual."""
    if year - 1 not in data.periods or data.periods[year].input_type == "balance_cerrado":
        return None
    return compute_cashflow(data, year, year - 1)


def _accounts_for(data: Dataset, base_year: int, year: int, *cf_buckets: str) -> List:
    # La representacion puede cambiar entre periodos: saldo general en uno y
    # detalle en el otro. Cada extremo excluye sus propias duplicidades.
    codes = {a.code for period_year in (base_year, year)
             for a in data.by_cashflow(period_year, *cf_buckets) if not a.is_group}
    out = [data.accounts[code] for code in codes]
    out.sort(key=lambda a: sort_key(a.code))
    return out


def _delta(data: Dataset, base_year: int, year: int, code: str) -> Decimal:
    return data.effective_presentation(year, code) - data.effective_presentation(base_year, code)


def _balance_family(data: Dataset, base_year: int, year: int, account) -> str:
    """Unidad economica cuando algun extremo usa un saldo general inclusivo."""
    family = account.code
    parent_code = account.parent_code
    while parent_code:
        parent = data.account(parent_code)
        if parent is None:
            break
        if (parent.allows_balance and parent.balance_scope == "incluye_subcuentas"
                and (data.has_balance(base_year, parent.code) or data.has_balance(year, parent.code))):
            family = parent.code
        parent_code = parent.parent_code
    return family


def _flow_families(data: Dataset, base_year: int, year: int, section: str,
                   ignore_tags=()) -> list:
    """Asocia saldos comparables y declaraciones de una misma familia.

    La declaracion sustituye la inferencia de la familia completa, incluso si
    fue registrada en el detalle excluido del balance o sin un saldo propio.
    Los movimientos son eventos: no se deduplican por alcance ni por importe.
    """
    accounts = {a.code: a for a in _accounts_for(data, base_year, year, section)
                if not a.has_tag(*ignore_tags)}
    movements = []
    for movement in data.periods[year].movements:
        account = data.account(movement.account_code)
        if (movement.section == section and account is not None
                and account.allows_balance and not account.has_tag(*ignore_tags)):
            accounts[account.code] = account
            movements.append(movement)
    groups = {}
    for account in sorted(accounts.values(), key=lambda a: sort_key(a.code)):
        family = _balance_family(data, base_year, year, account)
        if family not in groups:
            groups[family] = (data.account(family), [], [])
        groups[family][1].append(account)
    for movement in movements:
        family = _balance_family(data, base_year, year, data.account(movement.account_code))
        groups[family][2].append(movement)
    return [groups[code] for code in sorted(groups, key=sort_key)]


def _warn_movement_overlap(data: Dataset, families: list, section: str, warnings: list):
    for family, _, movements in families:
        codes = {m.account_code for m in movements}
        overlaps = False
        for code in codes:
            parent = data.account(code).parent_code
            while parent:
                if parent in codes:
                    overlaps = True
                    break
                account = data.account(parent)
                parent = account.parent_code if account else None
        if overlaps:
            warnings.append({
                "code": "movimientos_general_y_detalle", "level": "aviso",
                "message": (
                    "Hay movimientos declarados en una cuenta general y su detalle. "
                    "Se conservan todos: revise si alguno representa el mismo evento."
                ),
                "detail": {"familia": family.code, "seccion": section,
                           "cuentas": sorted(codes, key=sort_key)},
            })


def _declared_details(lines, section, account, movements):
    cash = [m for m in movements if not m.non_cash]
    if len(cash) < 2:
        return
    labels = {"compra": "Compra", "venta": "Cobro por venta", "prestamo": "Préstamo recibido",
              "pago_deuda": "Pago de principal", "aporte": "Aporte de capital"}
    for index, movement in enumerate(cash):
        label = labels.get(movement.movement_type, "Movimiento declarado")
        lines.append(line(
            f"{section}_mov:{account.code}:{index}", f"{label} · {account.display_name}",
            movement.amount, level=2, sources=[movement.account_code],
            formula="importe registrado del movimiento", note=movement.note,
        ))


def compute_cashflow(data: Dataset, year: int, base_year: int) -> dict:
    target = data.periods[year]
    warnings: list[dict] = []
    income = compute_income(data, year)
    net_income = income["totals"]["utilidad_neta"]
    for movement in target.movements:
        problem = movement_problem(movement.section, movement.movement_type, movement.amount, movement.non_cash)
        if problem:
            warnings.append({"code": "movimiento_invalido", "level": "error", "message": problem,
                             "detail": {"cuenta": movement.account_code}})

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
        amount = data.effective_presentation(year, account.code)
        total_non_cash += amount
        lines.append(line(
            "op_nm:" + account.code, "(+) " + account.display_name, amount,
            kind="detalle", level=1, account_code=account.code, sources=[account.code],
            secondary_label=account.secondary_name,
            formula="gasto no monetario del período",
        ))

    working_capital_rows = []
    operating = _accounts_for(data, base_year, year, "operacion")
    operating_families = _flow_families(data, base_year, year, "operacion")
    _warn_movement_overlap(data, operating_families, "operacion", warnings)
    operating_codes = {account.code for account in operating}
    replaced = set()
    non_cash_effects = {}
    operating_movements = []
    for family, members, movements in operating_families:
        eligible = family.cashflow_bucket == "operacion" or any(a.code in operating_codes for a in members)
        relevant = []
        for movement in movements:
            account = data.account(movement.account_code)
            if account.report_bucket in NOMINAL_BUCKETS:
                if movement.movement_type in DISPOSAL_ADJUSTMENTS or movement.movement_type == "ajuste":
                    operating_movements.append(movement)
                else:
                    warnings.append({
                        "code": "movimiento_nominal_duplicado", "level": "error",
                        "message": "El ingreso o gasto ya está en el resultado. Registre el saldo a cobrar o pagar o un ajuste explícito.",
                        "detail": {"cuenta": account.code},
                    })
            elif not (movement.movement_type == "provision" and account.has_tag("contra_cxc")):
                relevant.append(movement)
        cash = [m for m in relevant if not m.non_cash]
        unmeasured = any(m.non_cash and not m.amount for m in relevant)
        if eligible and (cash or unmeasured):
            replaced.update(a.code for a in members)
        elif eligible:
            for movement in relevant:
                # Importe equivalente en el flujo, con el mismo signo que la inferencia.
                code = movement.account_code if movement.account_code in operating_codes else family.code
                non_cash_effects[code] = non_cash_effects.get(code, ZERO) + movement.amount
        operating_movements.extend(cash)
    total_wc = ZERO
    for account in operating:
        delta = _delta(data, base_year, year, account.code)
        is_asset = (account.report_bucket or "") in ASSET_BUCKETS
        effect = -delta if is_asset else delta
        non_cash_effect = non_cash_effects.get(account.code, ZERO)
        if account.code in replaced:
            effect = ZERO
        else:
            effect -= non_cash_effect
        total_wc += effect
        # La etiqueta solo describe el movimiento; el importe no cambia. "Aumento" o
        # "disminucion" se refiere al saldo de la cuenta en valor absoluto, para que
        # una contracuenta (que se presenta en negativo) que crece diga "Aumento".
        new_size = abs(data.effective_presentation(year, account.code))
        old_size = abs(data.effective_presentation(base_year, account.code))
        sign = "(+)" if effect > 0 else "(-)"
        if delta == 0:
            label = "Sin variación de " + account.display_name
        elif new_size >= old_size:
            label = f"{sign} Aumento de " + account.display_name
        else:
            label = f"{sign} Disminución de " + account.display_name
        working_capital_rows.append((account, delta, effect))
        substitution = (
            ("-(" if is_asset else "")
            + f"{data.effective_presentation(year, account.code)} - "
            + f"{data.effective_presentation(base_year, account.code)}"
            + (")" if is_asset else ""))
        formula = ("activo operativo: -(saldo final - saldo inicial)" if is_asset
                   else "pasivo operativo: +(saldo final - saldo inicial)")
        if account.code in replaced:
            label = "Variación sustituida de " + account.display_name
            formula, substitution = "variación sustituida por movimientos declarados", "0"
        elif non_cash_effect:
            label = "Variación monetaria de " + account.display_name
            formula += " − efecto declarado sin efectivo"
            substitution += f" - ({non_cash_effect})"
        lines.append(line(
            "op_wc:" + account.code, label, effect, kind="detalle", level=1,
            account_code=account.code, sources=[account.code],
            secondary_label=account.secondary_name,
            formula=formula, substitution=substitution,
        ))

    manual_disposal = [m for m in operating_movements if m.movement_type in DISPOSAL_ADJUSTMENTS]
    has_book_values = any(m.movement_type == "valor_en_libros_baja" for m in target.movements)
    extra_operating = ZERO
    for index, movement in enumerate(operating_movements):
        if has_book_values and movement.movement_type in DISPOSAL_ADJUSTMENTS:
            continue
        extra_operating += movement.amount
        lines.append(line(
            f"op_mov:{movement.account_code}:{index}",
            "Movimiento declarado: " + (movement.note or movement.movement_type),
            movement.amount, kind="detalle", level=1, sources=[movement.account_code],
            formula="movimiento complementario registrado por el usuario",
        ))

    investing = _flow_families(data, base_year, year, "inversion")
    manual_match = not has_book_values and len(manual_disposal) == 1 and sum(
        any(m.movement_type in ("venta", "baja") for m in declared)
        for _, _, declared in investing) == 1
    disposal_adjustment = ZERO
    for account, members, movements in investing:
        disposals = [m for m in movements if m.movement_type in ("venta", "baja")]
        book_values = [m for m in movements if m.movement_type == "valor_en_libros_baja"]
        if book_values and disposals:
            proceeds = sum((m.amount for m in disposals), ZERO)
            book_value = sum((m.amount for m in book_values), ZERO)
            adjustment = book_value - proceeds
            disposal_adjustment += adjustment
            lines.append(line(
                "op_baja:" + account.code, "Reversión del resultado en baja de " + account.display_name,
                adjustment, level=1, sources=[a.code for a in members],
                formula="valor en libros de la baja − contraprestación de la venta",
                substitution=f"{book_value} - {proceeds}",
            ))
        elif ((book_values or (disposals and (account.has_tag("activo_fijo_bruto", "intangibles_brutos")
                or any(a.has_tag("activo_fijo_bruto", "intangibles_brutos") for a in members))))
                and not manual_match):
            warnings.append({
                "code": "baja_sin_resultado", "level": "error",
                "message": f"Complete el cobro o baja y su valor en libros en {account.display_name} para retirar el resultado del flujo operativo.",
                "detail": {"cuenta": account.code},
            })
    if manual_disposal and has_book_values:
        warnings.append({"code": "resultado_baja_duplicado", "level": "error",
                         "message": "Revise los ajustes manuales y el valor en libros de las bajas para evitar una doble reversión."})

    other_operating = extra_operating + disposal_adjustment
    operating_total = net_income + total_non_cash + total_wc + other_operating
    lines.append(line(
        "flujo_operacion", "Flujo neto de operación", operating_total, kind="total",
        formula=("utilidad neta + ajustes no monetarios +/- cambios en capital de trabajo"
                 + (" + ajustes de movimientos y bajas" if other_operating else "")),
        substitution=f"{net_income} + {total_non_cash} + {total_wc}"
        + (f" + {other_operating}" if other_operating else ""),
    ))

    # ------------------------------------------------ inversion
    lines.append(line("h_inv", "Flujo de efectivo de inversión", None, kind="grupo"))
    _warn_movement_overlap(data, investing, "inversion", warnings)
    investing_total = ZERO
    capex_fixed = ZERO
    inferred_investment = {}
    inferred_financing = {}
    inferred_fixed = []
    for account, members, movements in investing:
        initial = sum((data.effective_presentation(base_year, a.code) for a in members), ZERO)
        final = sum((data.effective_presentation(year, a.code) for a in members), ZERO)
        delta = final - initial
        if movements:
            effect = sum((m.amount for m in movements if not m.non_cash), ZERO)
            formula = "movimientos declarados de la familia; sustituyen su variacion de saldo"
            substitution = " + ".join(str(m.amount) for m in movements if not m.non_cash) or "0 (sin efectivo)"
        else:
            effect = -delta
            formula = "-(saldo bruto final - saldo bruto inicial)"
            substitution = f"-({final} - {initial})"
            if effect:
                inferred_investment[account.code] = effect
            if effect and any(a.has_tag("activo_fijo_bruto", "intangibles_brutos") for a in members):
                inferred_fixed.append(account.code)
                if effect > ZERO:
                    warnings.append({
                        "code": "baja_inferida", "level": "error",
                        "message": f"El saldo disminuyó en {account.display_name}. Declare la baja o venta y su valor en libros.",
                        "detail": {"cuenta": account.code},
                    })
        investing_total += effect
        if movements:
            capex_fixed += sum(
                (-m.amount for m in movements if not m.non_cash and m.movement_type == "compra"
                 and (account.has_tag("activo_fijo_bruto")
                      or data.account(m.account_code).has_tag("activo_fijo_bruto"))), ZERO
            )
        else:
            # Un cambio de representacion no es una adquisicion. Las bajas de
            # otras familias tampoco reducen las compras inferidas de esta.
            fixed_delta = sum((_delta(data, base_year, year, a.code)
                               for a in members if a.has_tag("activo_fijo_bruto")), ZERO)
            capex_fixed += max(fixed_delta, ZERO)
        if movements:
            label = "Flujo declarado de " + account.display_name
        elif effect == 0:
            label = "Sin variación de " + account.display_name
        else:
            label = ("(-) Compra de " if effect < 0 else "(+) Recuperación de ") + account.display_name
        lines.append(line(
            "inv:" + account.code, label, effect,
            kind="subtotal" if sum(not m.non_cash for m in movements) > 1 else "detalle", level=1,
            account_code=account.code, sources=[a.code for a in members],
            secondary_label=account.secondary_name,
            formula=formula, substitution=substitution,
        ))
        _declared_details(lines, "inv", account, movements)
    lines.append(line(
        "flujo_inversion", "Flujo neto de inversión", investing_total, kind="total",
        formula="cobros - pagos por activos de largo plazo e inversiones",
    ))
    if inferred_fixed and not target.no_asset_disposals:
        warnings.append({
            "code": "inversion_sin_movimientos",
            "level": "aviso",
            "message": (
                "No se declararon movimientos de activos de largo plazo: las compras se "
                "infieren del cambio de saldo bruto. Registre movimientos si hubo ventas o bajas."
            ),
            "detail": {"cuentas": inferred_fixed},
        })

    # ------------------------------------------------ financiamiento
    lines.append(line("h_fin", "Flujo de efectivo de financiamiento", None, kind="grupo"))
    financing = _flow_families(data, base_year, year, "financiamiento",
                               ("dividendos_por_pagar", "dividendos_declarados"))
    _warn_movement_overlap(data, financing, "financiamiento", warnings)
    financing_total = ZERO
    for account, members, movements in financing:
        initial = sum((data.effective_presentation(base_year, a.code) for a in members), ZERO)
        final = sum((data.effective_presentation(year, a.code) for a in members), ZERO)
        if movements:
            effect = sum((m.amount for m in movements if not m.non_cash), ZERO)
            formula = "movimientos declarados de la familia; sustituyen su variacion de saldo"
            substitution = " + ".join(str(m.amount) for m in movements if not m.non_cash) or "0 (sin efectivo)"
        else:
            effect = final - initial
            formula = "+(saldo final - saldo inicial) del pasivo o del capital"
            substitution = f"{final} - {initial}"
            if effect:
                inferred_financing[account.code] = effect
        financing_total += effect
        if movements:
            label = "Flujo declarado de " + account.display_name
        elif effect == 0:
            label = "Sin variación de " + account.display_name
        else:
            label = ("(+) Aumento de " if effect > 0 else "(-) Pago de ") + account.display_name
        lines.append(line(
            "fin:" + account.code, label, effect,
            kind="subtotal" if sum(not m.non_cash for m in movements) > 1 else "detalle", level=1,
            account_code=account.code, sources=[a.code for a in members], formula=formula,
            secondary_label=account.secondary_name,
            substitution=substitution,
        ))
        _declared_details(lines, "fin", account, movements)

    fixed_inferences = {code: inferred_investment[code] for code in inferred_fixed}
    for account in _accounts_for(data, base_year, year, "sin_flujo"):
        if account.has_tag("reserva_legal"):
            amount = _delta(data, base_year, year, account.code)
            if amount:
                inferred_financing[account.code] = amount
    possible_non_cash = set()
    for code, amount in inferred_financing.items():
        opposite = {other for other, delta in inferred_financing.items() if delta == -amount}
        opposite.update(other for other, delta in fixed_inferences.items() if delta == -amount)
        if opposite:
            possible_non_cash.update(opposite | {code})
    if possible_non_cash:
        warnings.append({
            "code": "posible_operacion_sin_efectivo", "level": "error",
            "message": ("Hay variaciones compensadas que podrían ser reclasificaciones u operaciones sin efectivo. "
                        "Declare los movimientos de cada cuenta para confirmar sus flujos."),
            "detail": {"cuentas": sorted(possible_non_cash, key=sort_key)},
        })

    declared, dividends_source = dividends_declared(data, year)
    payable_initial = data.sum_tag(base_year, "dividendos_por_pagar")
    payable_final = data.sum_tag(year, "dividendos_por_pagar")
    inferred_dividends = declared + payable_initial - payable_final
    entered_dividends = [m for m in target.movements if m.section == "financiamiento"
                         and m.movement_type == "dividendo"
                         and (account := data.account(m.account_code)) is not None
                         and account.has_tag("dividendos_por_pagar", "dividendos_declarados")]
    dividends_paid = (-sum((m.amount for m in entered_dividends if not m.non_cash), ZERO)
                      if entered_dividends else inferred_dividends)
    if dividends_paid < ZERO or (entered_dividends and abs(dividends_paid - inferred_dividends) > TOLERANCE):
        warnings.append({"code": "dividendos_no_concilian", "level": "error",
                         "message": "Revise los dividendos declarados, pagados y los saldos de dividendos por pagar.",
                         "detail": {"pagados": dividends_paid, "inferidos": inferred_dividends}})
    financing_total -= dividends_paid
    lines.append(line(
        "fin_dividendos", "(-) Dividendos pagados", -dividends_paid, kind="detalle", level=1,
        formula=("pagos de dividendos declarados" if entered_dividends
                 else "-(dividendos decretados + dividendos por pagar iniciales - finales)"),
        substitution=(" + ".join(str(m.amount) for m in entered_dividends if not m.non_cash) or "0"
                      if entered_dividends else f"-({declared} + {payable_initial} - {payable_final})"),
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
            relevant_inferred = [code for code in inferred_fixed if data.account(code).has_tag(
                "activo_fijo_bruto" if tag == "depreciacion_acumulada" else "intangibles_brutos")]
            warnings.append({
                "code": "acumulada_vs_gasto",
                "level": "error" if relevant_inferred else "aviso",
                "message": (
                    f"La variacion de la {label.lower()} acumulada no coincide con el gasto "
                    "del período: podría haber bajas de activos sin registrar."
                ),
                "detail": {**accumulated_checks[-1], "cuentas_con_flujo_inferido": relevant_inferred},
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
            "ajustes_no_monetarios": total_non_cash + other_operating,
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

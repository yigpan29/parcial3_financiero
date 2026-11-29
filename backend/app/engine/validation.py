"""RF-12 - Validacion global y validaciones de captura (RF-03).

El panel no oculta resultados: marca los provisionales. Los descuadres se
guardan con alerta, pero impiden marcar el periodo como validado.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import List, Optional, Sequence

from .balance import compute_balance
from .cashflow import statement_cashflow
from .dataset import Account, Dataset, sort_key
from .extras import compute_extras
from .income import compute_income
from .money import D, ZERO, TOLERANCE

OK = "ok"
WARN = "aviso"
ERROR = "error"
NA = "no_aplica"


def _check(key, label, status, message, detail=None, formula="") -> dict:
    return {
        "key": key,
        "label": label,
        "status": status,
        "message": message,
        "detail": detail or {},
        "formula": formula,
    }


def trial_balance_check(data: Dataset, year: int, *, tax_expense: Optional[Decimal] = None) -> dict:
    period = data.periods[year]
    # Los saldos ya incluidos en el de su cuenta general no se suman otra vez.
    excluded = data.duplicated_codes(year)
    rows = [b for code, b in period.balances.items() if code not in excluded]
    debit = sum((D(b.debit) for b in rows), ZERO)
    credit = sum((D(b.credit) for b in rows), ZERO)
    detail = {"debe": debit, "haber": credit, "diferencia": debit - credit,
              "cuentas": len(rows)}
    if excluded:
        detail["excluidas_por_duplicidad"] = sorted(excluded, key=sort_key)
    if not period.is_trial_balance:
        return _check(
            "balanza", "Balanza: Debe = Haber", NA,
            "El período no proviene de una balanza; se valida Activos = Pasivos + Capital.",
            detail, "suma Debe - suma Haber",
        )
    # Sustituir la referencia histórica por un único gasto calculado. Las demás
    # cuentas, incluida la contrapartida, se toman de los saldos capturados.
    tax_rows = [
        balance for code, balance in period.balances.items()
        if code not in excluded and (account := data.account(code)) is not None
        and account.allows_balance and account.report_bucket == "isr"
    ]
    reference_debit = sum((D(b.debit) for b in tax_rows), ZERO)
    reference_credit = sum((D(b.credit) for b in tax_rows), ZERO)
    if tax_expense is None:
        tax_expense = compute_income(data, year)["totals"]["isr"]
    effective_debit = debit - reference_debit + tax_expense
    effective_credit = credit - reference_credit
    difference = effective_debit - effective_credit
    detail.update(debe=effective_debit, haber=effective_credit, diferencia=difference,
                  debe_capturado=debit, haber_capturado=credit,
                  isr_referencia_debe=reference_debit, isr_referencia_haber=reference_credit,
                  isr_efectivo_debe=tax_expense)
    formula = "Debe sin referencia ISR + gasto ISR calculado - Haber sin referencia ISR"
    if abs(difference) <= TOLERANCE:
        return _check("balanza", "Balanza: Debe = Haber", OK,
                      "La balanza cuadra.", detail, formula)
    message = "La balanza esta descuadrada. Los reportes son provisionales."
    if tax_expense > ZERO:
        message += " Revise la contrapartida del ISR y los demás saldos capturados."
    return _check("balanza", "Balanza: Debe = Haber", ERROR,
                  message, detail, formula)


def overlap_check(data: Dataset, year: int) -> dict:
    """Doble contabilizacion entre una cuenta general y sus subcuentas (seccion 2).

    Una cuenta general puede admitir saldos directos y conservar sus
    subcuentas: tener subcuentas no la vuelve invalida. Lo que no se admite es
    sumar dos veces el mismo importe. Cuando el saldo general ya incluye a las
    subcuentas, estas quedan fuera de la agregacion. Cuando no se puede
    determinar, se avisa y se pide aclaracion; nunca se elimina ni se modifica
    un importe en silencio.
    """
    rows = data.overlaps(year)
    if not rows:
        return _check(
            "duplicidad", "Saldos generales sin duplicar sus subcuentas", OK,
            "Ninguna cuenta general tiene subcuentas con saldo en el período.", {},
            "saldo de la cuenta general vs. saldos de sus subcuentas",
        )

    excluded = [r for r in rows if r["scope"] == "incluye_subcuentas"]
    undetermined = [r for r in rows if r["scope"] == "indeterminado"]
    detail = {"cuentas": rows}
    if undetermined:
        return _check(
            "duplicidad", "Saldos generales sin duplicar sus subcuentas", WARN,
            ("No se puede determinar si el saldo general ya incluye los importes de "
             "sus subcuentas. Indique el alcance del saldo de "
             + ", ".join(r["code"] for r in undetermined)
             + " para evitar una doble contabilizacion. No se modifico ningun importe."),
            detail, "saldo de la cuenta general vs. saldos de sus subcuentas",
        )
    if excluded:
        return _check(
            "duplicidad", "Saldos generales sin duplicar sus subcuentas", WARN,
            ("El saldo general de " + ", ".join(r["code"] for r in excluded)
             + " ya incluye sus subcuentas: no se vuelven a sumar en los reportes."),
            detail, "saldo de la cuenta general vs. saldos de sus subcuentas",
        )
    return _check(
        "duplicidad", "Saldos generales sin duplicar sus subcuentas", OK,
        ("Hay cuentas generales con saldo propio y subcuentas con saldo; el saldo "
         "general no incluye a las subcuentas, de modo que cada importe se suma "
         "una sola vez."),
        detail, "saldo de la cuenta general vs. saldos de sus subcuentas",
    )


def compute_validation(data: Dataset, year: int, base_year: Optional[int] = None) -> dict:
    period = data.periods[year]
    checks: List[dict] = []

    income = compute_income(data, year)
    checks.append(trial_balance_check(data, year, tax_expense=income["totals"]["isr"]))

    balance = compute_balance(data, year, base_year)
    cuadre = balance["checks"]["cuadre"]
    checks.append(_check(
        "balance", "Balance: Activos = Pasivos + Capital",
        OK if cuadre["conciliado"] else ERROR,
        "El balance cuadra." if cuadre["conciliado"]
        else "Activos no coinciden con pasivos mas capital.",
        {"diferencia": cuadre["diferencia"],
         "activos_totales": balance["totals"]["activos_totales"],
         "pasivo_patrimonio": balance["totals"]["pasivo_patrimonio"]},
        cuadre["formula"],
    ))

    retained = balance["checks"]["retenidas"]
    if balance["closing_conflicts"]:
        checks.append(_check("cierre_patrimonio", "Consistencia del cierre patrimonial", ERROR,
                             "Revise el resultado contabilizado y el tipo de período.",
                             {"cuentas": balance["closing_conflicts"]}))
    if retained is None:
        checks.append(_check(
            "retenidas", "Conciliación de utilidades retenidas", NA,
            "Se necesita un cierre inmediato anterior y datos suficientes del ejercicio.", {},
            "saldo inicial + utilidad neta - dividendos decretados",
        ))
    else:
        checks.append(_check(
            "retenidas", "Conciliación de utilidades retenidas",
            OK if retained["conciliado"] else WARN,
            "Las retenidas concilian con el período anterior." if retained["conciliado"]
            else "Las retenidas no concilian con el período anterior.",
            retained, "saldo inicial + utilidad neta - dividendos decretados",
        ))

    isr = income["isr_detail"]
    if not income["available"]:
        checks.append(_check("isr", "ISR del período", NA,
                             "No hay estado de resultados para calcular el ISR."))
    elif isr["referencia"] is None:
        checks.append(_check(
            "isr", "ISR calculado al " + str((D(isr["tasa"]) * 100).normalize()) + "%", OK,
            "ISR calculado automáticamente. No hay referencia histórica cargada.",
            isr, "UAI x tasa",
        ))
    else:
        matches = abs(D(isr["diferencia"])) <= TOLERANCE
        checks.append(_check(
            "isr", "ISR calculado al " + str((D(isr["tasa"]) * 100).normalize()) + "%",
            OK if matches else WARN,
            "El ISR calculado coincide con la referencia original." if matches
            else "El ISR calculado difiere de la referencia original; se usa el calculado.",
            isr, "UAI x tasa",
        ))

    cashflow = statement_cashflow(data, year)
    if cashflow is None:
        earlier = any(previous < year for previous in data.periods)
        checks.append(_check(
            "caja", "Conciliación de efectivo (flujo indirecto)", ERROR if earlier else NA,
            ("El balance cerrado no suministra el estado de resultados requerido para el método indirecto."
             if period.input_type == "balance_cerrado"
             else "Se necesita el cierre del ejercicio inmediatamente anterior para calcular el flujo."), {},
            "efectivo inicial + operación + inversión + financiamiento - efectivo final",
        ))
    else:
        conciliation = cashflow["checks"]["conciliacion"]
        checks.append(_check(
            "caja", "Conciliación de efectivo (flujo indirecto)",
            OK if conciliation["conciliado"] else ERROR,
            "El flujo concilia con el saldo de Caja y bancos." if conciliation["conciliado"]
            else "El flujo de efectivo no concilia con Caja y bancos.",
            {"diferencia": conciliation["diferencia"],
             "caja_final_registrada": cashflow["totals"]["caja_final_registrada"],
             "caja_final_calculada": cashflow["totals"]["caja_final_calculada"]},
            conciliation["formula"],
        ))
        flow_errors = [warning for warning in cashflow["warnings"]
                       if warning["level"] == "error" and warning["code"] != "flujo_no_concilia"]
        if flow_errors:
            checks.append(_check("soporte_flujo", "Soporte de los movimientos de efectivo", ERROR,
                                 "Revise las operaciones que no se pueden confirmar a partir de los saldos.",
                                 {"advertencias": flow_errors}))

    extras = compute_extras(data, year, base_year) if base_year is not None else None
    if extras is None:
        checks.append(_check("ventas", "Ventas por producto vs. ventas brutas", NA,
                             "Se calcula junto con los indicadores complementarios.", {}))
    else:
        product = extras["ventas_por_producto"]
        has_products = bool(product["items"])
        checks.append(_check(
            "ventas", "Ventas por producto vs. ventas brutas",
            OK if (has_products and product["conciliado"]) else (NA if not has_products else WARN),
            "Las ventas por producto coinciden con las ventas brutas contables."
            if (has_products and product["conciliado"]) else (
                "No hay unidades y precios capturados para el período." if not has_products
                else "Las ventas por producto difieren de las ventas brutas contables."
            ),
            {"total_productos": product["total_productos"],
             "ventas_brutas_contables": product["ventas_brutas_contables"],
             "diferencia": product["diferencia"]},
            "suma(unidades x precio) - ventas brutas contables",
        ))

    # ---- cuentas generales y especificas: posible doble contabilizacion ----
    checks.append(overlap_check(data, year))

    # ---- mapeo incompleto con saldo ----
    incomplete = []
    for code in sorted(period.balances, key=sort_key):
        account = data.accounts.get(code)
        if account is None or not account.allows_balance:
            continue
        if account.mapping_confirmed and account.report_bucket:
            continue
        incomplete.append({"code": code, "name": account.display_name,
                           "secondary_name": account.secondary_name,
                           "rubro": account.report_bucket,
                           "cashflow": account.cashflow_bucket,
                           "requiere_revision": account.needs_review,
                           "nota": account.note})
    checks.append(_check(
        "mapeo", "Cuentas con saldo y mapeo confirmado",
        OK if not incomplete else ERROR,
        "Todas las cuentas con saldo tienen rubro y etiquetas confirmados."
        if not incomplete else
        "Hay cuentas con saldo cuyo rubro o tratamiento financiero no esta confirmado.",
        {"cuentas": incomplete},
        "rubro y etiqueta confirmados por cuenta",
    ))

    # ---- saldos contrarios a la naturaleza ----
    contrary = []
    for code in sorted(period.balances, key=sort_key):
        account = data.accounts.get(code)
        balance_row = period.balances[code]
        if account is None or not account.allows_balance:
            continue
        net = D(balance_row.debit) - D(balance_row.credit)
        if net == 0:
            continue
        expected_debit = account.nature == "deudora"
        if (net > 0) != expected_debit:
            contrary.append({
                "code": code, "name": account.display_name,
                "naturaleza": account.nature, "saldo_neto": net,
            })
    checks.append(_check(
        "naturaleza", "Saldos acordes a la naturaleza de la cuenta",
        OK if not contrary else WARN,
        "Ningun saldo contradice la naturaleza habitual." if not contrary
        else "Hay saldos contrarios a la naturaleza habitual de la cuenta.",
        {"cuentas": contrary},
        "signo del saldo neto vs. naturaleza registrada",
    ))

    # ---- saldos sobre cuentas que solo agrupan ----
    on_groups = [
        {"code": code, "name": data.accounts[code].display_name}
        for code in sorted(period.balances, key=sort_key)
        if code in data.accounts and not data.accounts[code].allows_balance
    ]
    if on_groups:
        checks.append(_check(
            "agrupadores", "Saldos sobre cuentas agrupadoras", ERROR,
            "Hay saldos registrados en cuentas que solo agrupan y no admiten importes.",
            {"cuentas": on_groups}, "una cuenta de tipo grupo no recibe saldos",
        ))

    has_error = any(c["status"] == ERROR for c in checks)
    has_warning = any(c["status"] == WARN for c in checks)
    return {
        "year": year,
        "base_year": base_year,
        "checks": checks,
        "provisional": has_error,
        "status": ERROR if has_error else (WARN if has_warning else OK),
        "message": (
            "Resultados provisionales: hay conciliaciones fallidas. Se pueden guardar y "
            "consultar, pero el período no puede marcarse como validado ni emitir "
            "reportes definitivos."
            if has_error else
            "Hay avisos que conviene revisar." if has_warning else
            "Todas las conciliaciones están correctas."
        ),
    }


# --------------------------------------------------------------------------
# Validacion de captura (una fila de saldo)
# --------------------------------------------------------------------------

def parse_amount(raw) -> Decimal:
    """Convierte la entrada del usuario a Decimal.

    Acepta separadores de miles, parentesis para negativos y signo de moneda;
    rechaza cualquier otro texto.
    """
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        return ZERO
    text = str(raw).strip().replace("$", "").replace(" ", "")
    negative = text.startswith("(") and text.endswith(")")
    if negative:
        text = text[1:-1]
    text = text.replace(",", "")
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        raise ValueError("El valor debe ser numerico")
    if not value.is_finite():
        raise ValueError("El valor debe ser un numero finito")
    return -value if negative else value


def validate_balance_row(
    account: Optional[Account],
    debit,
    credit,
    *,
    input_type: str,
    code: str = "",
    descendants_with_balance: Sequence[str] = (),
    ancestors_with_balance: Sequence[str] = (),
) -> tuple:
    """Devuelve (errores, avisos, debe, haber) para una fila de captura.

    Una cuenta general admite saldo directo aunque tenga subcuentas: tener
    subcuentas no la vuelve invalida. Solo se avisa cuando la cuenta general y
    sus subcuentas podrian estar contabilizando el mismo importe dos veces.
    """
    errors: List[dict] = []
    warnings: List[dict] = []

    if account is None:
        return ([{"field": "code", "message": f"La cuenta {code} no existe en el catálogo."}],
                warnings, ZERO, ZERO)
    if not account.allows_balance:
        return ([{"field": "code",
                  "message": (f"{account.code} solo agrupa otras cuentas y no admite saldos. "
                              "Registre el importe en una de sus subcuentas.")}],
                warnings, ZERO, ZERO)
    if not account.active:
        warnings.append({"field": "code",
                         "message": f"La cuenta {account.code} esta inactiva."})

    try:
        debit_value = parse_amount(debit)
    except ValueError as exc:
        errors.append({"field": "debit", "message": str(exc)})
        debit_value = ZERO
    try:
        credit_value = parse_amount(credit)
    except ValueError as exc:
        errors.append({"field": "credit", "message": str(exc)})
        credit_value = ZERO

    if debit_value < 0:
        errors.append({"field": "debit",
                       "message": "El Debe no admite importes negativos; use la columna Haber."})
    if credit_value < 0:
        errors.append({"field": "credit",
                       "message": "El Haber no admite importes negativos; use la columna Debe."})
    if input_type == "balanza_precierre" and debit_value > 0 and credit_value > 0:
        errors.append({
            "field": "debit",
            "message": ("Un saldo neto de balanza no puede tener Debe y Haber positivos "
                        "a la vez; registre el saldo del lado que corresponde."),
        })

    if not errors:
        net = debit_value - credit_value
        if net != 0:
            expected_debit = account.nature == "deudora"
            if (net > 0) != expected_debit:
                warnings.append({
                    "field": "debit" if net > 0 else "credit",
                    "message": (f"Saldo contrario a la naturaleza {account.nature} de "
                                f"{account.code}. Se permite solo como excepcion justificada."),
                })
        if not account.mapping_confirmed and (debit_value or credit_value):
            warnings.append({
                "field": "code",
                "message": ("La cuenta tiene rubro o tratamiento financiero sin confirmar: "
                            "no podrá validarse el período hasta completarlo."
                            + (f" {account.note}" if account.note else "")),
            })

        # Cuenta general con saldo propio y subcuentas que tambien tienen saldo.
        if (debit_value or credit_value) and descendants_with_balance:
            scope = account.balance_scope or "indeterminado"
            if scope == "incluye_subcuentas":
                warnings.append({
                    "field": "code",
                    "message": (f"El saldo de {account.code} ya incluye sus subcuentas "
                                f"({', '.join(descendants_with_balance)}): no se vuelven a "
                                "sumar en los reportes."),
                })
            elif scope == "indeterminado":
                warnings.append({
                    "field": "code",
                    "message": (f"{account.code} tiene saldo propio y subcuentas con saldo "
                                f"({', '.join(descendants_with_balance)}). Indique si el "
                                "saldo general ya incluye esos importes para evitar una "
                                "doble contabilizacion; no se modifico ningun importe."),
                })
        if (debit_value or credit_value) and ancestors_with_balance:
            warnings.append({
                "field": "code",
                "message": (f"La cuenta general {', '.join(ancestors_with_balance)} tambien "
                            "tiene saldo en el período. Revise que el importe no quede "
                            "contabilizado dos veces."),
            })

    return errors, warnings, debit_value, credit_value

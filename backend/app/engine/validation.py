"""RF-12 - Validacion global y validaciones de captura (RF-03).

El panel no oculta resultados: marca los provisionales. Los descuadres se
guardan con alerta, pero impiden marcar el periodo como validado.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import List, Optional

from .balance import compute_balance, dividends_declared, retained_final
from .cashflow import compute_cashflow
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


def trial_balance_check(data: Dataset, year: int) -> dict:
    period = data.periods[year]
    debit = sum((D(b.debit) for b in period.balances.values()), ZERO)
    credit = sum((D(b.credit) for b in period.balances.values()), ZERO)
    difference = debit - credit
    detail = {"debe": debit, "haber": credit, "diferencia": difference,
              "cuentas": len(period.balances)}
    if not period.is_trial_balance:
        return _check(
            "balanza", "Balanza: Debe = Haber", NA,
            "El periodo no proviene de una balanza; se valida Activos = Pasivos + Capital.",
            detail, "suma Debe - suma Haber",
        )
    if abs(difference) <= TOLERANCE:
        return _check("balanza", "Balanza: Debe = Haber", OK,
                      "La balanza cuadra.", detail, "suma Debe - suma Haber")
    return _check("balanza", "Balanza: Debe = Haber", ERROR,
                  "La balanza esta descuadrada. Los reportes son provisionales.",
                  detail, "suma Debe - suma Haber")


def compute_validation(data: Dataset, year: int, base_year: Optional[int] = None) -> dict:
    period = data.periods[year]
    checks: List[dict] = []

    checks.append(trial_balance_check(data, year))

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
    if retained is None:
        checks.append(_check(
            "retenidas", "Conciliacion de utilidades retenidas", NA,
            "No hay periodo anterior cargado para conciliar.", {},
            "saldo inicial + utilidad neta - dividendos decretados",
        ))
    else:
        checks.append(_check(
            "retenidas", "Conciliacion de utilidades retenidas",
            OK if retained["conciliado"] else WARN,
            "Las retenidas concilian con el periodo anterior." if retained["conciliado"]
            else "Las retenidas no concilian con el periodo anterior.",
            retained, "saldo inicial + utilidad neta - dividendos decretados",
        ))

    income = compute_income(data, year)
    isr = income["isr_detail"]
    if isr["referencia"] is None:
        checks.append(_check(
            "isr", "ISR calculado al " + str((D(isr["tasa"]) * 100).normalize()) + "%", OK,
            "ISR calculado automaticamente. No hay referencia historica cargada.",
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

    if base_year is None:
        checks.append(_check(
            "caja", "Conciliacion de efectivo (flujo indirecto)", NA,
            "Se requiere el periodo anterior para construir el flujo de efectivo.", {},
            "efectivo inicial + operacion + inversion + financiamiento - efectivo final",
        ))
        cashflow = None
    else:
        cashflow = compute_cashflow(data, year, base_year)
        conciliation = cashflow["checks"]["conciliacion"]
        checks.append(_check(
            "caja", "Conciliacion de efectivo (flujo indirecto)",
            OK if conciliation["conciliado"] else ERROR,
            "El flujo concilia con el saldo de Caja y bancos." if conciliation["conciliado"]
            else "El flujo de efectivo no concilia con Caja y bancos.",
            {"diferencia": conciliation["diferencia"],
             "caja_final_registrada": cashflow["totals"]["caja_final_registrada"],
             "caja_final_calculada": cashflow["totals"]["caja_final_calculada"]},
            conciliation["formula"],
        ))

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
                "No hay unidades y precios capturados para el periodo." if not has_products
                else "Las ventas por producto difieren de las ventas brutas contables."
            ),
            {"total_productos": product["total_productos"],
             "ventas_brutas_contables": product["ventas_brutas_contables"],
             "diferencia": product["diferencia"]},
            "suma(unidades x precio) - ventas brutas contables",
        ))

    # ---- mapeo incompleto con saldo ----
    incomplete = []
    for code in sorted(period.balances, key=sort_key):
        account = data.accounts.get(code)
        if account is None or account.is_group:
            continue
        if account.mapping_confirmed and account.report_bucket:
            continue
        incomplete.append({"code": code, "name": account.display_name,
                           "rubro": account.report_bucket,
                           "cashflow": account.cashflow_bucket})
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
        if account is None or account.is_group:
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
            "consultar, pero el periodo no puede marcarse como validado ni emitir "
            "reportes definitivos."
            if has_error else
            "Hay avisos que conviene revisar." if has_warning else
            "Todas las conciliaciones estan correctas."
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
    if isinstance(raw, Decimal):
        return raw
    text = str(raw).strip().replace("$", "").replace(" ", "")
    negative = text.startswith("(") and text.endswith(")")
    if negative:
        text = text[1:-1]
    text = text.replace(",", "")
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        raise ValueError("El valor debe ser numerico")
    return -value if negative else value


def validate_balance_row(
    account: Optional[Account],
    debit,
    credit,
    *,
    input_type: str,
    code: str = "",
) -> tuple:
    """Devuelve (errores, avisos, debe, haber) para una fila de captura."""
    errors: List[dict] = []
    warnings: List[dict] = []

    if account is None:
        return ([{"field": "code", "message": f"La cuenta {code} no existe en el catalogo."}],
                warnings, ZERO, ZERO)
    if account.is_group:
        return ([{"field": "code",
                  "message": f"{account.code} es un encabezado de grupo y no admite saldos."}],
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
                            "no podra validarse el periodo hasta completarlo."),
            })

    return errors, warnings, debit_value, credit_value

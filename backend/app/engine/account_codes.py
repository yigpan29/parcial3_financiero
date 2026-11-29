"""Codigos historicos de uno a cuatro niveles y altas de cuatro segmentos."""

import re
from typing import Iterable

CODE_RE = re.compile(r"^[1-6](\.[0-9]{1,2}){0,3}$")
CANONICAL_RE = re.compile(r"^[1-6]\.[1-9][0-9]?(\.[0-9]{2}){0,2}$")


def canonical_code(raw: str) -> str:
    code = (raw or "").strip().rstrip(".")
    if CODE_RE.fullmatch(code):
        return ".".join(str(int(part)) if index < 2 else f"{int(part):02d}"
                        for index, part in enumerate(code.split(".")))
    return code


def validate_code(code: str) -> list[dict]:
    if not code:
        return [{"field": "code", "message": "El codigo es obligatorio."}]
    if not CODE_RE.fullmatch(code):
        return [{"field": "code", "message": (
            "Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos "
            "separados por punto, por ejemplo 1.1.05.04.")}]
    return []


def validate_new_account_code(code: str) -> list[dict]:
    errors = validate_code(code)
    if errors:
        return errors
    parts = code.split(".")
    if len(parts) != 4:
        return [{"field": "code", "message": (
            "Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes "
            "de menos niveles se seleccionan del catalogo.")}]
    if any(int(part) < 1 or int(part) > 99 for part in parts[1:]):
        return [{"field": "code", "message": (
            "Los segmentos segundo, tercero y cuarto deben estar entre 1 y 99; "
            "00 no identifica una cuenta.")}]
    return []


def validate_new_group_code(code: str) -> list[dict]:
    """Los padres nuevos son agrupadores de dos o tres niveles, sin saldo."""
    errors = validate_code(code)
    if errors:
        return errors
    parts = code.split(".")
    if len(parts) not in (2, 3):
        return [{"field": "code", "message": (
            "Un grupo nuevo requiere dos segmentos; una cuenta principal agrupadora, tres. "
            "Las raices 1 a 6 ya existen y las subcuentas con saldo requieren cuatro.")}]
    if any(not 1 <= int(part) <= 99 for part in parts[1:]):
        return [{"field": "code", "message": "Los segmentos del grupo deben estar entre 1 y 99."}]
    return []


def next_child_codes(prefix: str, children: Iterable[str]) -> tuple[str | None, list[str]]:
    """No reutiliza huecos automaticamente ni propone segmentos mayores a 99."""
    if validate_code(prefix) or len(prefix.split(".")) >= 4:
        return None, []
    used = {int(code.rsplit(".", 1)[-1]) for code in children}
    highest = max(used, default=0)
    width = 2 if "." in prefix else 1
    def child(number):
        return f"{prefix}.{number:0{width}d}"
    free = [child(number) for number in range(1, min(highest, 99) + 1) if number not in used]
    return (child(highest + 1) if highest < 99 else None), free

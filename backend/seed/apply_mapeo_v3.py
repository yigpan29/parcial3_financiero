"""Aplica el mapeo de catalogo v3 sobre los seeds versionados.

Fuente de referencia: ``backend/seed/mapeo_catalogo_actualizado_v3.json``,
versionado junto a los demas seeds. El archivo define la codificacion definitiva del catalogo, los
nombres del caso Altamira y la seccion ``migracion_altamira`` con la
correspondencia entre la codificacion anterior y la nueva.

Uso:
    python backend/seed/apply_mapeo_v3.py [ruta_del_mapeo.json]

El script es la unica forma de reescribir los seeds del catalogo: no se editan
a mano, de modo que la codificacion siempre proviene del mapeo.

Reescribe:
  * ``catalog_original.json``   cuentas del Excel original (154 codigos)
  * ``catalog_altamira.json``   cuentas nuevas del caso (35 codigos)
  * ``balances_2023.json``, ``statements_2024.json``, ``trial_balance_2025.json``
    con los codigos migrados por identidad contable (``case_number``)
  * ``migracion_altamira.json`` rondas de recodificacion que ejecuta la
    migracion de PostgreSQL (``app/recode.py``), cada una aplicable una vez

Reglas aplicadas (seccion 1 a 4 del encargo):
  * los codigos del JSON se respetan exactamente, sin reemplazos globales;
  * el nombre principal es el del Excel original (``nombre_original``) y el
    nombre del caso Altamira queda como segunda linea (``alias``);
  * se conservan todas las cuentas del Excel y se agregan las nuevas;
  * las cuentas se ordenan numerica y jerarquicamente por cada segmento;
  * los importes de Altamira no se alteran: solo cambia el codigo que los
    referencia, verificado por el numero de cuenta del caso.

El script es idempotente: partir de los seeds ya migrados produce el mismo
resultado, porque la migracion de importes se resuelve por ``case_number``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

SEED_DIR = Path(__file__).resolve().parent
# El mapeo de referencia se versiona junto a los seeds: viaja en la imagen de
# Docker y es la unica fuente de la codificacion del catalogo.
DEFAULT_MAPEO = SEED_DIR / "mapeo_catalogo_actualizado_v3.json"

BALANCE_FILES = ("balances_2023.json", "statements_2024.json", "trial_balance_2025.json")

# Vocabulario del motor financiero (anexo B.2 del PRD). El JSON usa nombres
# abreviados que se normalizan sin cambiar ninguna formula.
CASHFLOW_ALIASES = {
    "conciliacion": "conciliacion_caja",
    "sin_flujo_directo": "sin_flujo",
}

NATURE_ALIASES = {"deudora": "deudora", "deudor": "deudora",
                  "acreedora": "acreedora", "acreedor": "acreedora"}

# Naturaleza natural de cada raiz: define tambien que cuenta es contracuenta.
DEBIT_ROOTS = ("1", "5", "6")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def sort_key(code: str):
    """Orden numerico y jerarquico por cada segmento del codigo."""
    return [(0, int(part)) if part.isdigit() else (1, part) for part in code.split(".")]


def natural_nature(code: str) -> str:
    return "deudora" if code.split(".")[0] in DEBIT_ROOTS else "acreedora"


def resolve_names(entry: dict) -> tuple:
    """(nombre principal, nombre del caso Altamira o None).

    El nombre principal es el del Excel original cuando existe. El nombre del
    caso se muestra como segunda linea solo si difiere del principal; ambos
    identifican la misma cuenta y nunca generan un registro aparte.
    """
    primary = entry.get("nombre_original") or entry["nombre"]
    secondary = entry.get("nombre_altamira") or entry.get("alias_altamira")
    if secondary == primary:
        secondary = None
    return primary, secondary


def build_catalog(mapeo: dict, previous_original: dict) -> tuple:
    """Devuelve (filas_excel_original, filas_extension_altamira)."""
    entries = sorted(mapeo["cuentas"], key=lambda c: sort_key(c["codigo"]))
    by_code = {c["codigo"]: c for c in entries}
    children: Dict[str, List[str]] = {}
    for entry in entries:
        parent = entry.get("padre")
        if parent:
            children.setdefault(parent, []).append(entry["codigo"])

    mixed_nodes = set(mapeo.get("codigos_mixtos") or ())
    old_by_code = {row["code"]: row for row in previous_original["accounts"]}

    original_rows: List[dict] = []
    extension_rows: List[dict] = []

    for entry in entries:
        code = entry["codigo"]
        is_group = entry["tipo"] == "grupo"
        has_children = bool(children.get(code))
        allows_children = bool(
            is_group or entry.get("permite_subcuentas") or has_children or code in mixed_nodes)

        name, secondary = resolve_names(entry)
        nature = NATURE_ALIASES.get(entry.get("naturaleza") or "") or natural_nature(code)
        is_contra = nature != natural_nature(code)

        tags = list(entry.get("etiquetas") or ())
        cashflow = CASHFLOW_ALIASES.get(entry.get("cashflow_bucket") or "",
                                        entry.get("cashflow_bucket"))
        # Las utilidades retenidas se clasifican como movimiento de cierre sin
        # flujo, igual que en la tabla de etiquetas del anexo B.2.
        if cashflow == "sin_flujo" and "retenidas" in tags:
            cashflow = "cierre_sin_flujo"

        # Un agrupador puro no necesita mapeo financiero: no recibe saldos.
        confirmed = bool(entry.get("mapeo_confirmado")) or is_group

        balance_scope = None
        if not is_group and allows_children:
            # Nodo mixto: el saldo propio no es el subtotal de las subcuentas
            # (nota del JSON), por lo que ambos se suman una sola vez.
            balance_scope = "propio"

        previous = old_by_code.get(code, {})
        row = {
            "code": code,
            "name": name,
            "parent_code": entry.get("padre"),
            "is_group": is_group,
            "allows_children": allows_children,
            "balance_scope": balance_scope,
            "origin": "excel_original" if code in old_by_code else "extension_altamira",
            "source_code": previous.get("source_code"),
            "source_sheet": previous.get("source_sheet"),
            "source_row": previous.get("source_row"),
            "alias": secondary,
            "case_number": entry.get("numero_altamira"),
            "previous_code": entry.get("codigo_altamira_anterior"),
            "nature": nature,
            "is_contra": is_contra,
            "active": True,
            "report_bucket": entry.get("rubro"),
            "tags": tags,
            "mapping_confirmed": confirmed,
            "needs_review": bool(entry.get("requiere_revision")),
            "note": entry.get("nota"),
            "cashflow_bucket": cashflow,
        }
        (original_rows if row["origin"] == "excel_original" else extension_rows).append(row)

    # Verificaciones de integridad del catalogo generado.
    codes = [row["code"] for row in original_rows + extension_rows]
    duplicated = sorted({c for c in codes if codes.count(c) > 1})
    if duplicated:
        raise SystemExit(f"Codigos duplicados en el mapeo: {duplicated}")
    known = set(codes)
    for row in original_rows + extension_rows:
        parent = row["parent_code"]
        if parent and parent not in known:
            raise SystemExit(f"La cuenta {row['code']} referencia un padre inexistente {parent}")
        if parent:
            parent_row = next(r for r in original_rows + extension_rows if r["code"] == parent)
            if not parent_row["allows_children"]:
                raise SystemExit(
                    f"{parent} no admite subcuentas y {row['code']} lo declara como padre")
    cases = [row["case_number"] for row in original_rows + extension_rows
             if row["case_number"] is not None]
    if sorted(cases) != list(range(1, 51)):
        raise SystemExit(f"Se esperaban las 50 cuentas de Altamira y hay {len(cases)}")
    _ = by_code
    return original_rows, extension_rows


def migrate_balances(mapeo: dict, rows_by_case: Dict[int, str]) -> Dict[str, dict]:
    """Reescribe los codigos de los seeds de saldos por identidad de cuenta.

    No se hace reemplazo global de codigos: cada fila se reubica por su
    ``case_number``, que identifica la cuenta del caso Altamira. Los importes
    se copian sin modificacion.
    """
    out = {}
    for name in BALANCE_FILES:
        block = read_json(SEED_DIR / name)
        migrated = []
        for row in block["rows"]:
            case = row.get("case_number")
            if case is None:
                raise SystemExit(
                    f"{name}: la fila {row['code']} no declara case_number y no puede migrarse")
            new_code = rows_by_case.get(case)
            if new_code is None:
                raise SystemExit(f"{name}: la cuenta {case} del caso no existe en el mapeo")
            new_row = dict(row)
            new_row["code"] = new_code
            if row["code"] != new_code:
                new_row["previous_code"] = row.get("previous_code") or row["code"]
            # Una cuenta que termina en su codigo de origen no "viene" de otro.
            if new_row.get("previous_code") == new_code:
                new_row.pop("previous_code", None)
            migrated.append(new_row)
        migrated.sort(key=lambda r: sort_key(r["code"]))
        block["rows"] = migrated
        out[name] = block
    _ = mapeo
    return out


RONDA_BASE = "002_recodificacion_altamira"


def _operations(entries, new_rows: dict, excel_codes: set) -> List[dict]:
    """Convierte una lista de movimientos en operaciones de recodificacion.

      merge   el codigo nuevo ya existe en la base (cuenta o grupo del Excel):
              absorbe la identidad del caso, recibe los saldos y la fila
              anterior se elimina
      split   el codigo anterior sobrevive con otro significado: se crea la
              cuenta nueva y se le trasladan los saldos
      rename  el codigo anterior queda libre: se renumera la misma fila
    """
    operations: List[dict] = []
    for entry in sorted(entries, key=lambda e: e["numero_pdf"]):
        case = entry["numero_pdf"]
        old_code = entry["codigo_anterior"]
        new_code = entry["codigo_nuevo"]
        if old_code == new_code:
            continue
        if new_code not in new_rows:
            raise SystemExit(f"El codigo nuevo {new_code} de la cuenta {case} no esta en el mapeo")
        if old_code in excel_codes:
            # El codigo anterior sigue siendo una cuenta del Excel original con
            # otro significado: sobrevive y solo se trasladan los importes.
            op = "split"
        elif new_code in excel_codes:
            op = "merge"
        else:
            op = "rename"
        operations.append({
            "op": op,
            "case_number": case,
            "from": old_code,
            "to": new_code,
            "name": entry["nombre"],
        })
    order = {"merge": 0, "split": 1, "rename": 2}
    operations.sort(key=lambda o: (order[o["op"]], sort_key(o["from"])))
    return operations


def build_migration_plan(mapeo: dict, original_rows, extension_rows) -> dict:
    """Plan de recodificacion para PostgreSQL, en rondas aplicables una vez.

    Cada operacion se resuelve por identidad contable, nunca por reemplazo
    global: varios codigos anteriores se reutilizan con otro significado. Las
    rondas se aplican en orden y cada una queda registrada en
    ``schema_migrations``, de modo que una base ya migrada solo ejecuta las que
    le falten y una base nueva no ejecuta ninguna.
    """
    new_rows = {row["code"]: row for row in original_rows + extension_rows}
    excel_codes = {row["code"] for row in original_rows}
    migration = mapeo["migracion_altamira"]

    base = _operations(migration, new_rows, excel_codes)

    # Grupos de la extension anterior que el mapeo ya no contempla con la misma
    # identidad. Se eliminan solo si quedan sin subcuentas ni saldos.
    obsolete: Dict[str, dict] = {}
    plan_path = SEED_DIR / "migracion_altamira.json"
    if plan_path.exists():
        for ronda in read_json(plan_path).get("rondas", []):
            for op in ronda.get("operaciones", []):
                if op.get("op") == "drop_group":
                    obsolete[op["code"]] = op
    for row in read_json(SEED_DIR / "catalog_altamira.json")["accounts"]:
        if not row["is_group"]:
            continue
        target = new_rows.get(row["code"])
        if target is not None and (target["is_group"] or target["name"] == row["name"]):
            continue
        obsolete[row["code"]] = {"op": "drop_group", "code": row["code"], "name": row["name"]}
    base += [obsolete[code] for code in sorted(obsolete, key=sort_key)]

    rondas = [{
        "version": RONDA_BASE,
        "descripcion": ("Codificacion del anexo B del PRD a la del mapeo v3, por "
                        "identidad de cuenta del caso Altamira."),
        "operaciones": base,
    }]

    # Rondas posteriores: parten de los codigos ya vigentes, no del anexo B.
    extra = mapeo.get("recodificacion_cuentas_especificas")
    if extra:
        rondas.append({
            "version": extra["version"],
            "descripcion": extra["descripcion"],
            "operaciones": _operations(extra["operaciones"], new_rows, excel_codes),
        })

    return {
        "source": "mapeo_catalogo_actualizado_v3.json",
        "note": ("Migracion por identidad de cuenta del caso Altamira. No se hacen "
                 "reemplazos globales de codigos: 1.2.12, 1.1.10, 2.1.09, 2.1.10, "
                 "1.2.13, 6.1.09 a 6.1.13 y 6.2.06 se reutilizan con otro significado. Las rondas se "
                 "aplican en orden y una sola vez."),
        "reglas": list(mapeo.get("reglas_integracion") or ()),
        "codigos_mixtos": list(mapeo.get("codigos_mixtos") or ()),
        "migracion_altamira": migration,
        "rondas": rondas,
    }


def main(argv: List[str]) -> int:
    mapeo_path = Path(argv[1]) if len(argv) > 1 else DEFAULT_MAPEO
    mapeo = read_json(mapeo_path)
    previous_original = read_json(SEED_DIR / "catalog_original.json")

    original_rows, extension_rows = build_catalog(mapeo, previous_original)
    rows_by_case = {
        row["case_number"]: row["code"]
        for row in original_rows + extension_rows if row["case_number"] is not None
    }
    plan = build_migration_plan(mapeo, original_rows, extension_rows)
    balances = migrate_balances(mapeo, rows_by_case)

    write_json(SEED_DIR / "catalog_original.json", {
        "source": ("Anexo A del PRD v3.0 (Excel original) con la codificacion del "
                   "mapeo v3 y los nombres del caso Altamira como alias"),
        "accounts": original_rows,
    })
    write_json(SEED_DIR / "catalog_altamira.json", {
        "source": ("Anexo B del PRD v3.0 actualizado con la codificacion del mapeo v3: "
                   "cuentas que el Excel original no contiene"),
        "case_aliases": [
            {"code": row["code"], "alias": row["alias"], "case_number": row["case_number"]}
            for row in sorted(original_rows + extension_rows, key=lambda r: sort_key(r["code"]))
            if row["alias"] and row["case_number"] is not None
        ],
        "accounts": extension_rows,
        "excluded_custom_accounts": list(mapeo.get("excluded_custom_accounts") or ()),
    })
    write_json(SEED_DIR / "migracion_altamira.json", plan)
    for name, block in balances.items():
        write_json(SEED_DIR / name, block)

    print(f"catalogo: {len(original_rows)} cuentas del Excel original, "
          f"{len(extension_rows)} cuentas nuevas, "
          f"{len(original_rows) + len(extension_rows)} en total")
    for ronda in plan["rondas"]:
        renamed = [o for o in ronda["operaciones"] if o["op"] != "drop_group"]
        dropped = len(ronda["operaciones"]) - len(renamed)
        print(f"ronda {ronda['version']}: {len(renamed)} cuentas del caso cambian de "
              f"codigo ({sum(1 for o in renamed if o['op'] == 'merge')} merge, "
              f"{sum(1 for o in renamed if o['op'] == 'rename')} rename, "
              f"{sum(1 for o in renamed if o['op'] == 'split')} split"
              + (f", {dropped} grupos retirados" if dropped else "") + ")")
    for name, block in balances.items():
        moved = sum(1 for row in block["rows"] if row.get("previous_code"))
        print(f"  {name}: {len(block['rows'])} filas, {moved} con codigo nuevo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

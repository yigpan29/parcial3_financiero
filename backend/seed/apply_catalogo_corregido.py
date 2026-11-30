"""Aplica el catalogo corregido (v2.0) sobre los seeds versionados.

Fuente de clasificacion: ``backend/seed/catalogo_cuentas_corregido.json``.
Ese archivo es, desde esta version, la fuente unica de la clasificacion del
catalogo: codigo, nombre, jerarquia, naturaleza, rubro, tratamiento de flujo,
etiquetas y estado de revision de las 192 cuentas.

Fuente de identidad del caso: ``backend/seed/mapeo_catalogo_actualizado_v3.json``.
El catalogo corregido no declara el numero de cuenta del caso Altamira
(``numero_altamira``) ni su codigo anterior, de modo que esos dos campos --y
solo esos-- se siguen tomando del mapeo v3. La identidad contable es lo que
permite trasladar importes sin reemplazos globales de codigos.

Uso:
    python backend/seed/apply_catalogo_corregido.py [ruta_del_catalogo.json]

Reescribe:
  * ``catalog_original.json``   cuentas del Excel original (154 codigos)
  * ``catalog_altamira.json``   cuentas nuevas del caso (38 codigos)
  * ``balances_2023.json``, ``statements_2024.json``, ``trial_balance_2025.json``
    con los codigos migrados por identidad contable (``case_number``)
  * ``migracion_altamira.json`` agregando una ronda de recodificacion por los
    codigos que el catalogo corregido mueve (``migraciones_codigo``)

Reglas aplicadas:
  * los codigos del catalogo corregido se respetan exactamente;
  * las rondas de recodificacion ya publicadas no se regeneran: son historia
    aplicada en las bases existentes y solo se agregan rondas nuevas al final;
  * los importes no se modifican: solo cambia el codigo que los referencia,
    verificado por el numero de cuenta del caso;
  * una cuenta ``general`` admite saldo directo y conserva sus subcuentas.

El script es idempotente: volver a ejecutarlo sobre los seeds ya corregidos
produce el mismo resultado.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

SEED_DIR = Path(__file__).resolve().parent

DEFAULT_CATALOGO = SEED_DIR / "catalogo_cuentas_corregido.json"
MAPEO = SEED_DIR / "mapeo_catalogo_actualizado_v3.json"
PLAN = SEED_DIR / "migracion_altamira.json"
CATALOG_ORIGINAL = SEED_DIR / "catalog_original.json"
CATALOG_ALTAMIRA = SEED_DIR / "catalog_altamira.json"

BALANCE_FILES = ("balances_2023.json", "statements_2024.json", "trial_balance_2025.json")

# Ronda de recodificacion que introducen las correcciones de clasificacion.
# Se agrega al plan acumulativo; la realineacion de campos usa su propia version.
RONDA_CORRECCIONES = "006_correccion_clasificacion_catalogo"
RONDA_DESCRIPCION = (
    "Correcciones de clasificacion del catalogo (catalogo corregido v2.0). "
    "Mueve los codigos que cambiaron de familia conservando la cuenta, sus "
    "saldos y sus movimientos: solo cambia el codigo que los referencia."
)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def sort_key(code: str):
    """Orden numerico y jerarquico por cada segmento del codigo."""
    return [(0, int(part)) if part.isdigit() else (1, part) for part in code.split(".")]


def _note(entry: dict) -> str | None:
    """Nota descriptiva de la cuenta.

    El catalogo corregido separa la observacion del Excel original de las
    reglas de tratamiento. La nota que ve el usuario es la observacion cuando
    existe y, en las cuentas condicionales, la regla que explica por que su
    clasificacion queda pendiente de revision.
    """
    parts: List[str] = []
    if entry.get("observacion_original"):
        parts.append(entry["observacion_original"].strip())
    if entry.get("requiere_revision"):
        parts.extend(regla.strip() for regla in entry.get("reglas_especiales") or ())
    return " ".join(parts) or None


def _criterio(entry: dict) -> List[str] | None:
    """Criterio contable de la cuenta, sin mostrarlo en la interfaz.

    Reune las reglas especiales y la observacion que se retiro de la nota
    visible. Sirve para sustentar la clasificacion cuando alguien la revisa;
    el sistema no la presenta en ninguna pantalla ni reporte.
    """
    partes = [regla.strip() for regla in entry.get("reglas_especiales") or () if regla.strip()]
    retirada = (entry.get("observacion_retirada") or "").strip()
    if retirada:
        partes.append(retirada)
    return partes or None


def _alias(entry: dict) -> str | None:
    """Nombre del caso Altamira como segunda linea de la misma cuenta."""
    secondary = entry.get("nombre_altamira")
    if not secondary or secondary == entry["nombre"]:
        return None
    return secondary


def build_catalog(catalogo: dict) -> Tuple[List[dict], List[dict]]:
    """Devuelve (filas_excel_original, filas_extension_altamira)."""
    entries = sorted(catalogo["cuentas"], key=lambda c: sort_key(c["codigo"]))
    children: Dict[str, List[str]] = {}
    for entry in entries:
        parent = entry.get("codigo_padre")
        if parent:
            children.setdefault(parent, []).append(entry["codigo"])

    # Identidad del caso Altamira y procedencia en el Excel: el catalogo
    # corregido no los declara, se conservan de los seeds vigentes.
    mapeo = {c["codigo"]: c for c in read_json(MAPEO)["cuentas"]}
    previous = {row["code"]: row
                for row in read_json(CATALOG_ORIGINAL)["accounts"]
                + read_json(CATALOG_ALTAMIRA)["accounts"]}
    # Codigo anterior -> codigo nuevo de esta correccion, para no perder la
    # procedencia de la cuenta que cambia de familia.
    moved = {new: old for old, new in (catalogo.get("migraciones_codigo") or {}).items()}

    original_rows: List[dict] = []
    extension_rows: List[dict] = []

    for entry in entries:
        code = entry["codigo"]
        source_code = moved.get(code, code)
        identity = mapeo.get(source_code, {})
        # Despues de la primera ejecucion la procedencia ya esta en destino.
        before = previous.get(code) or previous.get(source_code, {})

        is_group = entry["tipo"] == "grupo"
        allows_children = bool(
            is_group or entry["tipo"] == "general" or children.get(code))
        if not entry.get("acepta_monto", not is_group) and not is_group:
            raise SystemExit(f"{code}: una cuenta no agrupadora debe aceptar monto")

        row = {
            "code": code,
            "name": entry["nombre"],
            "parent_code": entry.get("codigo_padre"),
            "is_group": is_group,
            "allows_children": allows_children,
            "balance_scope": entry.get("alcance_saldo"),
            "origin": entry["origen"],
            "source_code": before.get("source_code"),
            "source_sheet": before.get("source_sheet"),
            "source_row": before.get("source_row"),
            "alias": _alias(entry),
            "case_number": identity.get("numero_altamira"),
            # Codificacion anterior: la del caso Altamira cuando la cuenta es
            # del caso y, si la correccion la movio de familia, el codigo que
            # ocupaba antes.
            "previous_code": identity.get("codigo_altamira_anterior") or moved.get(code),
            "nature": entry["naturaleza"],
            "is_contra": bool(entry.get("contracuenta")),
            "active": bool(entry.get("activa", True)),
            "report_bucket": entry.get("rubro"),
            "tags": sorted(entry.get("etiquetas") or ()),
            # Un agrupador puro no necesita mapeo financiero: no recibe saldos.
            "mapping_confirmed": bool(entry.get("mapeo_confirmado")) or is_group,
            "needs_review": bool(entry.get("requiere_revision")),
            "note": _note(entry),
            # Criterio contable conservado como documentacion. Ni seedload ni
            # seedstore leen esta clave, asi que no llega a la base ni a la
            # interfaz: el catalogo la transporta solo para poder consultarla.
            "criterio_documentado": _criterio(entry),
            "cashflow_bucket": entry.get("flujo"),
        }
        (original_rows if row["origin"] == "excel_original" else extension_rows).append(row)

    _validate(original_rows + extension_rows, is_group_balance=True)
    return original_rows, extension_rows


def _validate(rows: List[dict], *, is_group_balance: bool) -> None:
    """Verificaciones de integridad del catalogo generado."""
    codes = [row["code"] for row in rows]
    duplicated = sorted({c for c in codes if codes.count(c) > 1})
    if duplicated:
        raise SystemExit(f"Codigos duplicados en el catalogo: {duplicated}")
    by_code = {row["code"]: row for row in rows}
    for row in rows:
        parent = row["parent_code"]
        if not parent:
            continue
        if parent not in by_code:
            raise SystemExit(f"La cuenta {row['code']} referencia un padre inexistente {parent}")
        if row['code'].rsplit('.', 1)[0] != parent:
            raise SystemExit(f"{row['code']}: el codigo no corresponde al padre {parent}")
        if not by_code[parent]["allows_children"]:
            raise SystemExit(
                f"{parent} no admite subcuentas y {row['code']} lo declara como padre")
    if is_group_balance:
        for row in rows:
            if row["is_group"] and row["report_bucket"]:
                raise SystemExit(f"El agrupador {row['code']} no debe declarar rubro")
    cases = sorted(row["case_number"] for row in rows if row["case_number"] is not None)
    if cases != list(range(1, 51)):
        raise SystemExit(
            f"Se esperaban las 50 cuentas del caso Altamira y hay {len(cases)}")


def migrate_balances(rows_by_case: Dict[int, str]) -> Dict[str, dict]:
    """Reescribe los codigos de los seeds de saldos por identidad de cuenta.

    Cada fila se reubica por su ``case_number``, que identifica la cuenta del
    caso Altamira. Los importes se copian sin modificacion.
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
                raise SystemExit(f"{name}: la cuenta {case} del caso no existe en el catalogo")
            new_row = dict(row)
            new_row["code"] = new_code
            if row["code"] != new_code:
                new_row["previous_code"] = row.get("previous_code") or row["code"]
            if new_row.get("previous_code") == new_code:
                new_row.pop("previous_code", None)
            migrated.append(new_row)
        migrated.sort(key=lambda r: sort_key(r["code"]))
        block["rows"] = migrated
        out[name] = block
    return out


def build_migration_plan(catalogo: dict, rows: List[dict]) -> dict:
    """Agrega al plan vigente la ronda de las correcciones de clasificacion.

    Las rondas anteriores no se regeneran: ya estan aplicadas en las bases
    existentes y quedan registradas en ``schema_migrations``, de modo que el
    plan es historia acumulativa a la que solo se agregan rondas nuevas.
    """
    plan = read_json(PLAN)
    by_code = {row["code"]: row for row in rows}

    operaciones = []
    for old_code, new_code in sorted((catalogo.get("migraciones_codigo") or {}).items(),
                                     key=lambda item: sort_key(item[0])):
        if old_code == new_code:
            continue
        target = by_code.get(new_code)
        if target is None:
            raise SystemExit(f"El codigo nuevo {new_code} no esta en el catalogo corregido")
        if old_code in by_code:
            raise SystemExit(
                f"El codigo anterior {old_code} sigue en el catalogo: una correccion de "
                "clasificacion no puede reutilizarlo con otro significado")
        motivo = next(
            (cambio.get("motivo") for cambio in target_entry_changes(catalogo, new_code)
             if cambio.get("campo") == "codigo"), None)
        operaciones.append({
            "op": "rename",
            "case_number": target["case_number"],
            "from": old_code,
            "to": new_code,
            "name": target["name"],
            "origin": target["origin"],
            "source_name": target["name"],
            "motivo": motivo,
        })

    existing = next((r for r in plan.get("rondas", []) if r["version"] == RONDA_CORRECCIONES), None)
    if existing is not None and existing["operaciones"] != operaciones:
        raise SystemExit("La ronda de correcciones ya esta publicada: use una version nueva para otros cambios")
    rondas = [r for r in plan.get("rondas", []) if r["version"] != RONDA_CORRECCIONES]
    if operaciones:
        rondas.append({
            "version": RONDA_CORRECCIONES,
            "descripcion": RONDA_DESCRIPCION,
            "operaciones": operaciones,
        })
    plan["rondas"] = rondas
    plan["fuente_clasificacion"] = DEFAULT_CATALOGO.name
    return plan


def target_entry_changes(catalogo: dict, code: str) -> List[dict]:
    for entry in catalogo["cuentas"]:
        if entry["codigo"] == code:
            return entry.get("cambios") or []
    return []


def main(argv: List[str]) -> int:
    catalogo_path = Path(argv[1]) if len(argv) > 1 else DEFAULT_CATALOGO
    catalogo = read_json(catalogo_path)

    original_rows, extension_rows = build_catalog(catalogo)
    rows = original_rows + extension_rows
    rows_by_case = {row["case_number"]: row["code"]
                    for row in rows if row["case_number"] is not None}
    plan = build_migration_plan(catalogo, rows)
    balances = migrate_balances(rows_by_case)

    write_json(CATALOG_ORIGINAL, {
        "source": ("Anexo A del PRD v3.0 (Excel original) con la clasificacion del "
                   "catalogo corregido v2.0 y los nombres del caso Altamira como alias"),
        "accounts": original_rows,
    })
    write_json(CATALOG_ALTAMIRA, {
        "source": ("Anexo B del PRD v3.0 con la clasificacion del catalogo corregido "
                   "v2.0: cuentas que el Excel original no contiene"),
        "case_aliases": [
            {"code": row["code"], "alias": row["alias"], "case_number": row["case_number"]}
            for row in sorted(rows, key=lambda r: sort_key(r["code"]))
            if row["alias"] and row["case_number"] is not None
        ],
        "accounts": extension_rows,
        "excluded_custom_accounts": list(
            read_json(CATALOG_ALTAMIRA).get("excluded_custom_accounts") or ()),
    })
    write_json(PLAN, plan)
    for name, block in balances.items():
        write_json(SEED_DIR / name, block)

    pendientes = [row["code"] for row in rows if row["needs_review"]]
    print(f"catalogo: {len(original_rows)} cuentas del Excel original, "
          f"{len(extension_rows)} cuentas nuevas, {len(rows)} en total")
    print(f"  {sum(1 for r in rows if r['is_group'])} agrupadores, "
          f"{sum(1 for r in rows if not r['is_group'] and r['allows_children'])} generales, "
          f"{sum(1 for r in rows if not r['allows_children'])} especificas")
    print(f"  {len(pendientes)} cuentas marcadas para revision: {', '.join(pendientes)}")
    for ronda in plan["rondas"]:
        print(f"ronda {ronda['version']}: {len(ronda['operaciones'])} operaciones")
    for name, block in balances.items():
        moved = sum(1 for row in block["rows"] if row.get("previous_code"))
        print(f"  {name}: {len(block['rows'])} filas, {moved} con codigo nuevo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

"""Recodificacion del catalogo en PostgreSQL (mapeo v3).

Traslada las cuentas del caso Altamira a su codificacion nueva conservando los
importes capturados y las ediciones del usuario. El plan viene en rondas
(``seed/migracion_altamira.json``): cada una parte de los codigos vigentes al
terminar la anterior, se ejecuta una sola vez en la misma transaccion del
arranque y queda registrada en ``schema_migrations``; reiniciar Docker no las
repite ni duplica registros. Una base ya migrada solo ejecuta las rondas que le
falten.

Reglas (secciones 5 y 6 del encargo):

  * la migracion se hace por identidad contable, nunca por reemplazo global de
    codigos: 1.1.10, 1.2.12, 1.2.13, 2.1.09, 2.1.10, 6.1.09 a 6.1.13 y
    6.2.06 se reutilizan con
    otro significado, de modo que renombrar por texto corrompería los saldos;
  * la identidad de cada cuenta del caso es su numero de cuenta
    (``case_number``); antes de mover nada se comprueba que la fila de origen
    sea realmente esa cuenta;
  * los importes no se modifican: solo cambia la cuenta a la que apuntan;
  * las cuentas creadas por el usuario (``origin = 'personalizada'``) se
    conservan con todos sus saldos, movimientos, etiquetas e historial;
  * todas las operaciones quedan en ``audit_log``.

Operaciones del plan (``seed/migracion_altamira.json``):

  merge       el codigo nuevo ya existe en la base como cuenta o grupo del
              Excel original: absorbe la identidad del caso, recibe los saldos
              y la fila anterior se elimina
  split       el codigo anterior sobrevive con otro significado: se crea la
              cuenta nueva, se le trasladan los saldos y la cuenta anterior
              deja de representar a la cuenta del caso
  rename      el codigo anterior queda libre: se renumera la misma fila
  rename_group renumera el mismo grupo identificado por nombre, origen y tipo,
              sin numero de cuenta del caso; conserva su id y sus subcuentas
  drop_group  grupo de la extension anterior que el mapeo ya no contempla; se
              elimina solo si quedo sin subcuentas y sin saldos
"""

from __future__ import annotations

from typing import Dict, List, Optional

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from . import models
from .seedload import migration_plan, seed_accounts, seed_payload

# Version de la primera ronda. Las demas vienen del plan
# (seed/migracion_altamira.json) y se aplican en orden, cada una una sola vez.
VERSION = "002_recodificacion_altamira"
# La realineacion del catalogo con el mapeo es parte de la migracion y se
# aplica una sola vez por version. Despues de aplicarla, reiniciar no
# sobrescribe las ediciones del catalogo hechas por el usuario: para volver al
# mapeo original esta el restablecimiento explicito del caso. Cambiar la
# codificacion del catalogo exige subir esta version.
REALIGN_VERSION = "007_catalogo_corregido_v2"

# Prefijo temporal que libera los codigos anteriores antes de reasignarlos. Sin
# el, un renombrado podria chocar con el codigo que otra cuenta aun ocupa.
TEMP = "~mig~"

# El formato del codigo se verifica con un CHECK que el prefijo temporal no
# cumple. Se retira y se vuelve a crear dentro de la misma transaccion: si algo
# falla, el rollback restituye la restriccion junto con los datos.
CODE_FORMAT_CONSTRAINT = r"""
ALTER TABLE accounts ADD CONSTRAINT accounts_code_format
    CHECK (code ~ '^[1-6](\.[0-9]{1,2})*$')
"""


class RecodeError(RuntimeError):
    pass


def already_applied(session: Session, version: str = VERSION) -> bool:
    row = session.execute(
        text("SELECT 1 FROM schema_migrations WHERE version = :v"), {"v": version}).first()
    return row is not None


def _mark_applied(session: Session, version: str = VERSION) -> None:
    session.execute(
        text("INSERT INTO schema_migrations (version) VALUES (:v) "
             "ON CONFLICT (version) DO NOTHING"), {"v": version})


def _by_code(session: Session) -> Dict[str, models.Account]:
    return {a.code: a for a in session.scalars(select(models.Account))}


def _move_history(session: Session, source: models.Account, target: models.Account) -> dict:
    """Traslada saldos y movimientos de una cuenta a otra sin alterar importes."""
    moved = {"saldos": 0, "movimientos": 0, "saldos_fusionados": 0}

    target_balances = {
        b.period_id: b for b in session.scalars(
            select(models.Balance).where(models.Balance.account_id == target.id))
    }
    for balance in session.scalars(
            select(models.Balance).where(models.Balance.account_id == source.id)):
        existing = target_balances.get(balance.period_id)
        if existing is None:
            balance.account_id = target.id
            target_balances[balance.period_id] = balance
            moved["saldos"] += 1
        else:
            # El destino ya tiene un saldo del mismo periodo: no se suman dos
            # importes distintos en silencio.
            if existing.debit or existing.credit:
                raise RecodeError(
                    f"{target.code} ya tiene saldo en el periodo {balance.period_id} y "
                    f"{source.code} tambien: la fusion se detiene para no alterar importes")
            existing.debit = balance.debit
            existing.credit = balance.credit
            session.delete(balance)
            moved["saldos_fusionados"] += 1

    for movement in session.scalars(
            select(models.CashflowMovement).where(
                models.CashflowMovement.account_id == source.id)):
        movement.account_id = target.id
        moved["movimientos"] += 1

    session.flush()
    return moved


def _has_history(session: Session, account: models.Account) -> bool:
    used = session.scalars(
        select(models.Balance.id).where(models.Balance.account_id == account.id).limit(1)).first()
    if used:
        return True
    return bool(session.scalars(
        select(models.CashflowMovement.id)
        .where(models.CashflowMovement.account_id == account.id).limit(1)).first())


def _empty_round(version: str, accion: str, mensaje: str) -> dict:
    return {"accion": accion, "version": version, "mensaje": mensaje,
            "merge": [], "split": [], "rename": [], "drop_group": [], "omitidas": [],
            "saldos_trasladados": 0, "movimientos_trasladados": 0}


def recode(session: Session, *, force: bool = False) -> dict:
    """Aplica las rondas de recodificacion que falten, en orden.

    Cada ronda parte de los codigos vigentes al terminar la anterior y queda
    registrada en ``schema_migrations``: una base ya migrada solo ejecuta las
    rondas nuevas y una base vacia no ejecuta ninguna, porque la carga inicial
    ya usa la codificacion final.
    """
    rondas = migration_plan()["rondas"]
    informes = []
    for ronda in rondas:
        informes.append(_apply_round(session, ronda, force=force))
    aplicadas = [r for r in informes if r["accion"] == "aplicada"]
    return {
        "accion": ("aplicada" if aplicadas
                   else ("no_aplica" if any(r["accion"] == "no_aplica" for r in informes)
                         else "sin_cambios")),
        "rondas": informes,
        "merge": [op for r in aplicadas for op in r["merge"]],
        "rename": [op for r in aplicadas for op in r["rename"]],
        "split": [op for r in aplicadas for op in r["split"]],
        "drop_group": [code for r in aplicadas for code in r["drop_group"]],
        "omitidas": [op for r in aplicadas for op in r["omitidas"]],
        "saldos_trasladados": sum(r.get("saldos_trasladados", 0) for r in aplicadas),
        "movimientos_trasladados": sum(
            r.get("movimientos_trasladados", 0) for r in aplicadas),
    }


def _apply_round(session: Session, ronda: dict, *, force: bool = False) -> dict:
    """Aplica una ronda del plan. Idempotente: si ya se aplico, no hace nada."""
    version = ronda["version"]
    if already_applied(session, version) and not force:
        return _empty_round(version, "sin_cambios",
                            "Esta ronda de la recodificacion ya estaba aplicada.")

    operations = ronda["operaciones"]
    seed_rows = {row.code: row for row in seed_accounts()}

    by_code = _by_code(session)
    if not by_code:
        # Base vacia: la carga inicial ya inserta el catalogo recodificado.
        _mark_applied(session, version)
        return _empty_round(
            version, "no_aplica",
            "Catalogo vacio: la carga inicial usa ya la codificacion nueva.")

    # Sin numero de caso, null no acredita identidad. Las correcciones de
    # cuentas del Excel deben declarar nombre y procedencia antes de moverlas.
    for op in operations:
        if op["op"] != "rename" or op.get("case_number") is not None:
            continue
        source = by_code.get(op["from"])
        if source is None or source.origin == "personalizada":
            continue
        if (not op.get("source_name") or not op.get("origin") or source.is_group
                or source.case_number is not None or source.name != op["source_name"]
                or source.origin != op["origin"]):
            raise RecodeError(f"La identidad de {op['from']} no coincide con la correccion del catalogo")

    report = {
        "accion": "aplicada",
        "version": version,
        "descripcion": ronda.get("descripcion", ""),
        "merge": [], "split": [], "rename": [], "drop_group": [],
        "omitidas": [],
        "saldos_trasladados": 0,
        "movimientos_trasladados": 0,
    }

    # Los grupos no tienen case_number: un null no prueba su identidad.
    # Comprobarla antes de cambiar datos o retirar restricciones. Si el grupo
    # ya esta en destino, el origen puede pertenecer legitimamente a otra
    # cuenta (por ejemplo Valores negociables en 1.1.12).
    def matches_group(account: Optional[models.Account], op: dict) -> bool:
        return (account is not None and account.is_group
                and account.origin == op["origin"] and account.name == op["name"]
                and account.case_number is None)

    def validate_group_descendants(group: models.Account, op: dict) -> None:
        # Proyectar solo renumeraciones que realmente pasaran las guardas de
        # identidad. Nunca inferir un cambio de codigo para una personalizada.
        future_codes = {group.id: op["to"]}
        for candidate in operations:
            if candidate["op"] != "rename":
                continue
            account = by_code.get(candidate["from"])
            if (account is not None and account.origin != "personalizada"
                    and account.case_number == candidate["case_number"]):
                future_codes[account.id] = candidate["to"]

        by_id = {account.id: account for account in by_code.values()}
        descendants = {account.id: account for account in by_code.values()
                       if account.code.startswith(group.code + ".")}
        pending = [group.id]
        visited = {group.id}
        while pending:
            parent_id = pending.pop()
            for account in by_code.values():
                if account.parent_id == parent_id and account.id not in visited:
                    visited.add(account.id)
                    descendants[account.id] = account
                    pending.append(account.id)

        for account in sorted(descendants.values(), key=lambda account: account.code):
            code = future_codes.get(account.id, account.code)
            parent = by_id.get(account.parent_id)
            parent_code = future_codes.get(parent.id, parent.code) if parent else None
            if (not code.startswith(op["to"] + ".")
                    or parent_code != code.rsplit(".", 1)[0]):
                raise RecodeError(
                    f"No se puede renumerar el grupo {op['from']} a {op['to']}: "
                    f"la subcuenta {account.code} no tiene un traslado validado "
                    "que conserve la jerarquia; revise su codificacion sin "
                    "renumerar cuentas personalizadas automaticamente")

    already_renamed_groups = set()
    for op in operations:
        if op["op"] != "rename_group":
            continue
        source = by_code.get(op["from"])
        if matches_group(source, op):
            validate_group_descendants(source, op)
            continue
        if matches_group(by_code.get(op["to"]), op):
            already_renamed_groups.add(op["from"])
        elif source is not None:
            raise RecodeError(
                f"No se puede renumerar el grupo {op['from']} a {op['to']}: "
                f"la identidad no coincide con {op['name']} del origen {op['origin']} "
                "sin numero de cuenta del caso")

    # ---------------- fase 1: liberar los codigos anteriores ----------------
    session.execute(
        text("ALTER TABLE accounts DROP CONSTRAINT IF EXISTS accounts_code_format"))
    staged: Dict[str, models.Account] = {}
    staged_drop_groups: Dict[str, models.Account] = {}
    for op in operations:
        if op["op"] == "split":
            continue
        if op["op"] == "rename_group" and op["from"] in already_renamed_groups:
            report["omitidas"].append({**op, "motivo": "el grupo ya esta en el codigo de destino"})
            continue
        source_code = op["code"] if op["op"] == "drop_group" else op["from"]
        account = by_code.get(source_code)
        if account is None:
            report["omitidas"].append({**op, "motivo": "la cuenta de origen ya no existe"})
            continue
        if account.origin == "personalizada":
            report["omitidas"].append({**op, "motivo": "cuenta creada por el usuario"})
            continue
        if op["op"] == "drop_group" and (
                not account.is_group or account.name != op["name"]):
            report["omitidas"].append({
                **op, "motivo": "el codigo ya corresponde a otra cuenta"})
            continue
        if op["op"] not in ("drop_group", "rename_group") and account.case_number != op["case_number"]:
            # Identidad contable distinta: no se toca.
            report["omitidas"].append({
                **op,
                "motivo": (f"{source_code} tiene el numero de cuenta "
                           f"{account.case_number} y el plan esperaba {op['case_number']}"),
            })
            continue
        account.code = TEMP + source_code
        if op["op"] == "drop_group":
            staged_drop_groups[source_code] = account
        else:
            staged[source_code] = account
    session.flush()

    # ---------------- fase 2: aplicar las operaciones ----------------
    by_code = _by_code(session)

    def resolve(code: str) -> Optional[models.Account]:
        return by_code.get(code)

    for op in operations:
        kind = op["op"]
        if kind == "drop_group":
            # Los grupos obsoletos se retiran al final, cuando sus subcuentas ya
            # cuelgan de la jerarquia nueva.
            continue

        if kind == "merge":
            source = staged.get(op["from"])
            if source is None:
                continue
            target = resolve(op["to"])
            if target is None:
                raise RecodeError(
                    f"El destino {op['to']} de la cuenta {op['case_number']} no existe")
            moved = _move_history(session, source, target)
            target.case_number = source.case_number
            target.previous_code = op["from"]
            models.record_audit(
                session, "accounts", target.id, "recodificar", field="code",
                old_value=op["from"], new_value=op["to"],
                context=(f"cuenta {op['case_number']} del caso Altamira: se fusiona en "
                         f"{op['to']} y se elimina {op['from']}"))
            session.delete(source)
            report["merge"].append({**op, **moved})
            report["saldos_trasladados"] += moved["saldos"] + moved["saldos_fusionados"]
            report["movimientos_trasladados"] += moved["movimientos"]
            continue

        if kind == "split":
            source = resolve(op["from"])
            if source is None or source.case_number != op["case_number"]:
                report["omitidas"].append({**op, "motivo": "el origen ya no es esa cuenta"})
                continue
            target = resolve(op["to"])
            if target is None:
                row = seed_rows.get(op["to"])
                if row is None:
                    raise RecodeError(f"El codigo {op['to']} no esta en el catalogo del seed")
                parent = resolve(row.parent_code) if row.parent_code else None
                if row.parent_code and parent is None:
                    raise RecodeError(
                        f"El padre {row.parent_code} de {op['to']} no existe en la base")
                target = models.Account(
                    code=op["to"], name=row.name, alias=row.alias,
                    parent_id=parent.id if parent else None, is_group=row.is_group,
                    allows_children=row.allows_children, balance_scope=row.balance_scope,
                    nature=row.nature, is_contra=row.is_contra,
                    report_bucket=row.report_bucket, cashflow_bucket=row.cashflow_bucket,
                    active=True, mapping_confirmed=row.mapping_confirmed,
                    needs_review=row.needs_review, note=row.note,
                    origin="extension_altamira", case_number=row.case_number,
                    previous_code=op["from"])
                session.add(target)
                session.flush()
                for tag in sorted(set(row.tags)):
                    session.add(models.AccountTag(account_id=target.id, tag=tag))
                by_code[op["to"]] = target
            moved = _move_history(session, source, target)
            # La cuenta anterior sigue existiendo con su propio significado.
            source.case_number = None
            source.alias = None
            models.record_audit(
                session, "accounts", target.id, "recodificar", field="code",
                old_value=op["from"], new_value=op["to"],
                context=(f"cuenta {op['case_number']} del caso Altamira: se separa de "
                         f"{op['from']}, que conserva su propio significado"))
            report["split"].append({**op, **moved})
            report["saldos_trasladados"] += moved["saldos"] + moved["saldos_fusionados"]
            report["movimientos_trasladados"] += moved["movimientos"]
            continue

        if kind in ("rename", "rename_group"):
            source = staged.get(op["from"])
            if source is None:
                continue
            clash = resolve(op["to"])
            if clash is not None:
                raise RecodeError(
                    f"No se puede renumerar {op['from']} a {op['to']}: el codigo esta ocupado "
                    f"por {clash.name}")
            source.code = op["to"]
            source.previous_code = op["from"]
            by_code[op["to"]] = source
            models.record_audit(
                session, "accounts", source.id, "recodificar", field="code",
                old_value=op["from"], new_value=op["to"],
                context=(f"grupo {op['name']} del origen {op['origin']}: se conserva su identidad"
                         if kind == "rename_group" else
                         f"cuenta {op['case_number']} del caso Altamira"))
            report["rename"].append(op)
            continue

        raise RecodeError(f"Operacion desconocida en el plan: {kind}")

    session.flush()

    # ---------------- fase 3: cuentas nuevas y jerarquia ----------------
    # Se crean los grupos y cuentas que el mapeo agrega y cada cuenta pasa a
    # colgar del padre que indica su codificacion. Es necesario antes de
    # retirar los grupos obsoletos, que de otro modo seguirian con subcuentas.
    from .seedstore import _apply_seed_fields  # import local: evita un ciclo

    seed_catalog = _seed_rows()
    by_code = _by_code(session)
    # Una ronda anterior no debe crear por anticipado el destino de una
    # correccion pendiente: lo ocupara la misma fila al renumerarla despues.
    deferred = {op["to"] for future in migration_plan()["rondas"]
                for op in future["operaciones"] if op["op"] == "rename"
                and op.get("case_number") is None and op["from"] in by_code}
    for code, row in seed_catalog.items():
        if code in by_code or code in deferred:
            continue
        account = models.Account(code=code)
        _apply_seed_fields(account, row)
        session.add(account)
        by_code[code] = account
        models.record_audit(session, "accounts", None, "crear",
                            new_value=f"{code} {row['name']}",
                            context="cuenta nueva del mapeo de catalogo v3")
        report.setdefault("creadas", []).append(code)
    session.flush()

    by_code = _by_code(session)
    for code, row in seed_catalog.items():
        account = by_code.get(code)
        if account is None or account.origin == "personalizada":
            continue
        parent_code = row.get("parent_code")
        parent = by_code.get(parent_code) if parent_code else None
        if parent_code and parent is None:
            raise RecodeError(f"El padre {parent_code} de {code} no existe en la base")
        account.parent_id = parent.id if parent else None
    session.flush()

    # ---------------- fase 4: grupos obsoletos ----------------
    for op in operations:
        if op["op"] != "drop_group":
            continue
        # Un codigo reutilizado puede haber sido staged por un rename de
        # otra identidad. Solo retirar grupos cuyo drop_group fue validado.
        account = staged_drop_groups.get(op["code"])
        if account is None:
            continue
        children = session.scalars(
            select(models.Account.id)
            .where(models.Account.parent_id == account.id).limit(1)).first()
        if children or _has_history(session, account):
            # Nunca se borra algo con historial ni con subcuentas: se conserva
            # desactivado. Requiere que su codigo siga libre.
            if op["code"] in by_code and by_code[op["code"]] is not account:
                raise RecodeError(
                    f"El grupo {op['code']} conserva subcuentas o saldos y su codigo ya "
                    f"lo ocupa otra cuenta: revise el plan de recodificacion")
            account.code = op["code"]
            account.active = False
            report["omitidas"].append({
                **op, "motivo": "conserva subcuentas o saldos: se desactiva en su lugar"})
            continue
        models.record_audit(session, "accounts", account.id, "eliminar",
                            old_value=f"{op['code']} {op['name']}",
                            context="grupo de la extension anterior ausente en el mapeo v3")
        session.delete(account)
        report["drop_group"].append(op["code"])

    # Ninguna cuenta debe quedar con el prefijo temporal.
    session.flush()
    pending = [a.code for a in session.scalars(select(models.Account))
               if a.code.startswith(TEMP)]
    if pending:
        raise RecodeError("Quedaron cuentas sin recodificar: " + ", ".join(pending))
    # La restriccion de formato se restablece y valida los codigos resultantes.
    session.execute(text(CODE_FORMAT_CONSTRAINT))

    _mark_applied(session, version)
    return report


def _align_seed_codes(session: Session, rows: Dict[str, dict]) -> None:
    """Alinea identidades existentes con el seed conservando ids e importes."""
    accounts = list(session.scalars(select(models.Account)))
    by_case = {a.case_number: a for a in accounts
               if a.case_number is not None and a.origin != "personalizada"}
    by_code = {a.code: a for a in accounts}
    changes = []
    for code, row in rows.items():
        account = by_case.get(row.get("case_number"))
        if account is None and row["is_group"] and row["origin"] == "extension_altamira":
            matches = [a for a in accounts if a.is_group and a.name == row["name"]
                       and a.origin == row["origin"]]
            if len(matches) > 1:
                raise RecodeError(f"Hay varios grupos con el nombre {row['name']}")
            account = matches[0] if matches else None
        if account is not None and account.code != code:
            changes.append((account, code))

    moving = {a.id for a, _code in changes}
    for account, code in changes:
        occupied = by_code.get(code)
        if occupied is not None and occupied.id not in moving:
            raise RecodeError(
                f"No se puede mover {account.name} a {code}: el codigo esta ocupado")
    if not changes:
        return

    postgres = session.get_bind().dialect.name == "postgresql"
    if postgres:
        session.execute(text("ALTER TABLE accounts DROP CONSTRAINT IF EXISTS accounts_code_format"))
    for account, code in changes:
        models.record_audit(session, "accounts", account.id, "recodificar", field="code",
                            old_value=account.code, new_value=code,
                            context="codificacion confirmada en los seeds del catalogo")
        account.code = TEMP + str(account.id)
    session.flush()
    for account, code in changes:
        account.code = code
    session.flush()
    if postgres:
        session.execute(text(CODE_FORMAT_CONSTRAINT))


def realign_catalog(session: Session, *, force: bool = False) -> dict:
    """Realinea el catalogo del seed con el mapeo v3, una sola vez.

    Actualiza nombres, tipo de cuenta, jerarquia y mapeo financiero de las
    cuentas que provienen de los seeds. Los cambios de codigo conservan los ids
    y saldos existentes. Las cuentas personalizadas y sus datos relacionados
    siempre se conservan. El campo heredado ``excluded_custom_accounts`` de
    seeds anteriores se ignora: un nombre nunca identifica una orden de borrado.

    Se aplica una unica vez y queda registrada en ``schema_migrations``. A
    partir de entonces, reiniciar el entorno no sobrescribe las ediciones del
    catalogo que haya hecho el usuario; para volver al mapeo del seed esta el
    restablecimiento explicito del caso base.
    """
    if already_applied(session, REALIGN_VERSION) and not force:
        # Las notas descriptivas pertenecen a los seeds. Actualizarlas no
        # requiere realinear de nuevo los campos editables del catalogo.
        rows = _seed_rows()
        for account in session.scalars(select(models.Account)):
            row = rows.get(account.code)
            if row is None or account.origin == "personalizada":
                continue
            note = row.get("note")
            if account.note != note:
                models.record_audit(session, "accounts", account.id, "editar", field="note",
                                    old_value=account.note, new_value=note,
                                    context="nota descriptiva actualizada desde el seed")
                account.note = note
        session.flush()
        return {"accion": "sin_cambios", "version": REALIGN_VERSION,
                "actualizadas": 0, "creadas": 0,
                "total": session.scalar(
                    select(func.count()).select_from(models.Account)) or 0}

    from .seedstore import _apply_seed_fields  # import local: evita un ciclo

    seed_payload_rows = _seed_rows()
    _align_seed_codes(session, seed_payload_rows)
    by_code = _by_code(session)
    updated: List[str] = []
    created: List[str] = []

    for code, row in seed_payload_rows.items():
        account = by_code.get(code)
        if account is None:
            account = models.Account(code=code)
            session.add(account)
            by_code[code] = account
            created.append(code)
        elif account.origin == "personalizada":
            continue
        _apply_seed_fields(account, row)
        if code not in created:
            updated.append(code)
    session.flush()

    # Jerarquia y etiquetas segun el catalogo del mapeo.
    by_code = _by_code(session)
    for code, row in seed_payload_rows.items():
        account = by_code[code]
        if account.origin == "personalizada":
            continue
        parent_code = row.get("parent_code")
        parent = by_code.get(parent_code) if parent_code else None
        if parent_code and parent is None:
            raise RecodeError(f"El padre {parent_code} de {code} no existe")
        account.parent_id = parent.id if parent else None
        wanted = set(row.get("tags") or ())
        if {t.tag for t in account.tags} != wanted:
            account.tags.clear()
            session.flush()
            for tag in sorted(wanted):
                session.add(models.AccountTag(account_id=account.id, tag=tag))
    session.flush()
    _mark_applied(session, REALIGN_VERSION)
    return {"accion": "aplicada", "version": REALIGN_VERSION,
            "actualizadas": len(updated), "creadas": len(created),
            "total": session.scalar(select(func.count()).select_from(models.Account)) or 0}


def _seed_rows() -> Dict[str, dict]:
    payload = seed_payload()
    rows = payload["catalog_original"]["accounts"] + payload["catalog_altamira"]["accounts"]
    return {row["code"]: row for row in rows}

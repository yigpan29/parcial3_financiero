"""Servicio init: aplica migraciones versionadas y carga los seeds.

Se ejecuta automaticamente al levantar el entorno con Docker Compose; el
servicio api espera a que termine con exito. Falla con mensaje claro si algun
dato de carga es invalido.
"""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import Session

from .db import engine, wait_for_database
from .recode import RecodeError, realign_catalog, recode
from .seedstore import SeedError, catalog_problems, seed_database

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"

BOOTSTRAP = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version    TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""


def apply_migrations() -> list:
    applied = []
    with engine().begin() as connection:
        connection.execute(text(BOOTSTRAP))
    with engine().connect() as connection:
        done = {row[0] for row in connection.execute(text("SELECT version FROM schema_migrations"))}

    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        version = path.stem
        if version in done:
            continue
        sql = path.read_text(encoding="utf-8")
        with engine().begin() as connection:
            connection.execute(text(BOOTSTRAP))
            connection.exec_driver_sql(sql)
            connection.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:v)"), {"v": version})
        applied.append(version)
    return applied


def main() -> int:
    print("[init] esperando a PostgreSQL ...", flush=True)
    wait_for_database()
    print("[init] conexion establecida", flush=True)

    applied = apply_migrations()
    if applied:
        print("[init] migraciones aplicadas: " + ", ".join(applied), flush=True)
    else:
        print("[init] migraciones: sin cambios", flush=True)

    with Session(bind=engine()) as session:
        try:
            # 1. Recodificacion del catalogo por identidad de cuenta. Una sola
            #    vez, en la misma transaccion: no duplica ni sobrescribe datos.
            recoded = recode(session)
            # 2. Realineacion del catalogo del seed (nombres, tipo de cuenta,
            #    jerarquia y mapeo financiero). Conserva los saldos por id y
            #    todas las cuentas personalizadas, sin exclusiones por nombre.
            realigned = realign_catalog(session)
            # 3. Carga inicial idempotente del caso base.
            report = seed_database(session)
            problems = catalog_problems(session)
            if problems:
                raise SeedError("Catalogo invalido: " + "; ".join(problems))
            session.commit()
        except (SeedError, RecodeError) as exc:
            session.rollback()
            print(f"[init] ERROR de carga: {exc}", file=sys.stderr, flush=True)
            return 2
        except Exception as exc:  # noqa: BLE001
            session.rollback()
            print(f"[init] ERROR inesperado: {exc}", file=sys.stderr, flush=True)
            return 3

    print(f"[init] recodificacion: {recoded['accion']}", flush=True)
    for ronda in recoded["rondas"]:
        print(f"[init]   ronda {ronda['version']}: {ronda['accion']}", flush=True)
        if ronda["accion"] != "aplicada":
            continue
        print(f"[init]     {len(ronda['merge'])} fusiones, {len(ronda['rename'])} "
              f"renumeraciones, {len(ronda['split'])} separaciones, "
              f"{len(ronda['drop_group'])} grupos retirados", flush=True)
        print(f"[init]     {ronda['saldos_trasladados']} saldos y "
              f"{ronda['movimientos_trasladados']} movimientos reasignados sin "
              "cambiar importes", flush=True)
        for skipped in ronda["omitidas"]:
            print(f"[init]     omitida {skipped.get('from') or skipped.get('code')}: "
                  f"{skipped['motivo']}", flush=True)
    print(f"[init] catalogo realineado ({realigned['accion']}): "
          f"{realigned['creadas']} cuentas nuevas, {realigned['actualizadas']} actualizadas, "
          f"{realigned['total']} en total", flush=True)
    print(f"[init] {report['accion']}: {report['mensaje']}", flush=True)
    catalog = report["catalogo"]
    print(f"[init] catalogo: {catalog['creadas']} cuentas creadas de "
          f"{catalog['total_seed']} en los seeds", flush=True)
    detalle = report.get("detalle") or {}
    for period in detalle.get("periodos", []):
        print("[init] periodo {year} ({input_type}): {cuentas} cuentas, "
              "debe {debe}, haber {haber}, diferencia {diferencia}".format(**period), flush=True)
    print("[init] listo", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

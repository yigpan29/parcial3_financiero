"""Publica los criterios contables conservados del catalogo.

Los criterios sustentan la clasificacion de las cuentas condicionales. El
sistema no los muestra en ninguna pantalla ni reporte: viajan en el catalogo
bajo ``criterio_documentado``, una clave que ni ``seedload`` ni ``seedstore``
leen, y este script los publica como documentacion consultable.

No toca la base de datos ni los saldos.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED_DIR = ROOT / "backend/seed"
CATALOGOS = ("catalog_original.json", "catalog_altamira.json")
DESTINO = ROOT / "docs/CRITERIOS_CUENTAS.md"

ROOT_LABELS = {
    "1": "Activos", "2": "Pasivos", "3": "Capital",
    "4": "Ingresos", "5": "Costos", "6": "Gastos",
}


def sort_key(code: str) -> tuple:
    return tuple(int(part) for part in code.split("."))


def main() -> int:
    filas = []
    for nombre in CATALOGOS:
        payload = json.loads((SEED_DIR / nombre).read_text(encoding="utf-8"))
        for row in payload["accounts"]:
            if row.get("criterio_documentado"):
                filas.append(row)
    filas.sort(key=lambda r: sort_key(r["code"]))

    lineas = [
        "# Criterios contables de las cuentas condicionales",
        "",
        "Estas cuentas admiten mas de un tratamiento segun el hecho economico que",
        "registren. El criterio explica por que quedaron con el rubro y el flujo que",
        "tienen, de modo que la clasificacion pueda sustentarse al revisarla.",
        "",
        "El sistema **no muestra** estos textos: no son notas de la cuenta ni",
        "advertencias en pantalla. Viajan en el catalogo bajo `criterio_documentado`,",
        "una clave que el cargador de seeds ignora, y se publican aqui con",
        "`scripts/build_account_criteria_doc.py`. Ninguna de estas cuentas esta",
        "marcada como pendiente de revision.",
        "",
        f"Cuentas con criterio conservado: **{len(filas)}**.",
        "",
    ]

    actual = None
    for row in filas:
        raiz = row["code"].split(".")[0]
        if raiz != actual:
            actual = raiz
            lineas += ["", f"## {raiz} · {ROOT_LABELS.get(raiz, raiz)}", ""]
        nombre = row["name"]
        alias = row.get("alias")
        titulo = f"### {row['code']} · {nombre}"
        lineas.append(titulo)
        lineas.append("")
        if alias and alias != nombre:
            lineas.append(f"Nombre del caso: {alias}.")
            lineas.append("")
        clasif = [
            f"rubro `{row.get('report_bucket') or '—'}`",
            f"flujo `{row.get('cashflow_bucket') or '—'}`",
            f"naturaleza {row.get('nature') or '—'}",
        ]
        if row.get("is_contra"):
            clasif.append("contracuenta")
        if row.get("tags"):
            clasif.append("etiquetas " + ", ".join(f"`{t}`" for t in row["tags"]))
        lineas.append("Clasificacion vigente: " + "; ".join(clasif) + ".")
        lineas.append("")
        for criterio in row["criterio_documentado"]:
            lineas.append(f"- {criterio}")
        lineas.append("")

    DESTINO.write_text("\n".join(lineas).rstrip() + "\n", encoding="utf-8")
    print(f"{len(filas)} criterios publicados en {DESTINO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

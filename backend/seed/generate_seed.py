"""Genera los archivos seed JSON a partir de los anexos A-E del PRD.

Uso:
    python backend/seed/generate_seed.py PRD_Sistema_Financiero_Altamira_v3.0.md

Los archivos generados se versionan en el repositorio y son la unica fuente de
datos de carga del sistema: en ejecucion no se requiere el Excel original ni el
PDF del parcial. El script no almacena resultados calculados como entradas; los
subtotales del Anexo E se guardan por separado como fixtures de verificacion.
"""

from __future__ import annotations

import csv
import io
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

SEED_DIR = Path(__file__).resolve().parent
FENCE = "`" * 3

# --------------------------------------------------------------------------
# Reglas de clasificacion (seccion 4, anexo A y anexo B.2 del PRD)
# --------------------------------------------------------------------------

ROOTS = {
    "1": ("ACTIVOS", "deudora", "balance"),
    "2": ("PASIVOS", "acreedora", "balance"),
    "3": ("Capital (Patrimonio)", "acreedora", "balance"),
    "4": ("Ingresos", "acreedora", "resultados"),
    "5": ("Costos", "deudora", "resultados"),
    "6": ("Gastos", "deudora", "resultados"),
}

# Excepciones de naturaleza registradas en el PRD (RF-02 y anexo B.2).
# prefijo -> (naturaleza, es_contracuenta)
NATURE_EXCEPTIONS = [
    ("1.2.11", ("acreedora", True)),   # depreciacion y amortizacion acumuladas
    ("1.1.11", ("acreedora", True)),   # estimacion para cuentas incobrables
    ("4.4.02", ("deudora", True)),     # devoluciones y descuentos sobre ventas
    ("3.4.02", ("deudora", True)),     # dividendos decretados
    ("3.4.01.02", ("deudora", True)),  # perdidas acumuladas
    ("3.1.05.02", ("deudora", True)),  # perdida del ejercicio
]

# Rubro por defecto segun jerarquia, para las cuentas del catalogo original que
# el caso Altamira no utiliza. Se marcan con mapping_confirmed=False: el sistema
# exige confirmacion de rubro/etiqueta antes de validar un saldo sobre ellas.
BUCKET_RULES = [
    ("1.1", "activo_corriente"),
    ("1.2.09", "otros_activos"),   # proyectos de software en desarrollo
    ("1.2.10", "otros_activos"),   # licencias de software de largo plazo
    ("1.2.11.04", "otros_activos"),
    ("1.2.12", "otros_activos"),
    ("1.2.13", "otros_activos"),
    ("1.2", "activo_fijo"),
    ("1.3", "otros_activos"),
    ("2.1", "pasivo_corriente"),
    ("2.2", "pasivo_largo"),
    ("3", "patrimonio"),
    ("4.3", "ingreso_no_operativo"),
    ("4", "ingreso_operativo"),
    ("5", "costo_ventas"),
    ("6.3", "gasto_no_operativo"),
    ("6.4.04", "isr"),
    ("6.7", "gasto_no_operativo"),
    ("6", "gasto_operativo"),
]

# Etiquetas deducibles con certeza para el catalogo original.
TAG_RULES = [
    ("1.1.01", "caja"),
    ("1.1.02", "caja"),
    ("1.2.11", "depreciacion_acumulada"),
    ("6.3.01", "intereses"),
    ("6.3.03", "arrendamientos"),
]

# Anexo B.2: etiqueta -> clasificacion de flujo de efectivo.
CASHFLOW_BY_TAG = {
    "caja": "conciliacion_caja",
    "valores_negociables": "inversion",
    "inversion_largo": "inversion",
    "activo_fijo_bruto": "inversion",
    "intangibles_brutos": "inversion",
    "deuda": "financiamiento",
    "capital_comun": "financiamiento",
    "capital_adicional": "financiamiento",
    "dividendos_por_pagar": "financiamiento",
    "dividendos_declarados": "financiamiento",
    "cxc": "operacion",
    "contra_cxc": "operacion",
    "inventario": "operacion",
    "anticipos": "operacion",
    "proveedores": "operacion",
    "acumulados": "operacion",
    "isr_por_pagar": "operacion",
    "depreciacion": "ajuste_no_monetario",
    "amortizacion": "ajuste_no_monetario",
    "depreciacion_acumulada": "sin_flujo",
    "amortizacion_acumulada": "sin_flujo",
    "retenidas": "cierre_sin_flujo",
}

NOMINAL_BUCKETS = {
    "ingreso_operativo",
    "contra_ingreso",
    "costo_ventas",
    "gasto_operativo",
    "gasto_no_operativo",
    "ingreso_no_operativo",
    "isr",
}

ASSET_BUCKETS = {"activo_corriente", "activo_fijo", "otros_activos"}
LIAB_EQUITY_BUCKETS = {"pasivo_corriente", "pasivo_largo", "patrimonio"}


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------

def canonical(code: str) -> str:
    """Normaliza un codigo: sin espacios exteriores ni punto final.

    Conserva los ceros iniciales de cada segmento (los codigos son texto).
    """
    code = code.strip()
    while code.endswith("."):
        code = code[:-1]
    return code


def parent_of(code: str):
    return code.rsplit(".", 1)[0] if "." in code else None


def nature_for(code: str):
    for prefix, result in NATURE_EXCEPTIONS:
        if code == prefix or code.startswith(prefix + "."):
            return result
    root = code.split(".")[0]
    return ROOTS[root][1], False


def bucket_for(code: str):
    for prefix, bucket in BUCKET_RULES:
        if code == prefix or code.startswith(prefix + "."):
            return bucket
    return None


def tag_for(code: str):
    for prefix, tag in TAG_RULES:
        if code == prefix or code.startswith(prefix + "."):
            return tag
    return None


def cashflow_for(bucket, tags):
    for tag in tags:
        if tag in CASHFLOW_BY_TAG:
            return CASHFLOW_BY_TAG[tag]
    if bucket in NOMINAL_BUCKETS:
        return "utilidad_neta"
    return None


def read_csv_blocks(text: str):
    blocks = []
    pattern = FENCE + "csv\n(.*?)" + FENCE
    for raw in re.findall(pattern, text, flags=re.S):
        rows = list(csv.DictReader(io.StringIO(raw)))
        if rows:
            blocks.append(rows)
    return blocks


def block_with(blocks, *headers):
    for rows in blocks:
        keys = set(rows[0].keys())
        if all(h in keys for h in headers):
            return rows
    raise SystemExit("No se encontro el bloque CSV con encabezados " + str(headers))


def money(value):
    if value is None or value.strip() == "":
        return None
    return str(Decimal(value.strip()).quantize(Decimal("0.01")))


def to_debit_credit(bucket: str, amount: Decimal):
    """Convierte un importe de presentacion (anexo B.1) a naturaleza contable."""
    zero = Decimal("0.00")
    if bucket in ASSET_BUCKETS:
        # Activos con signo: negativo identifica una contracuenta acreedora.
        return (amount, zero) if amount >= 0 else (zero, -amount)
    if bucket in LIAB_EQUITY_BUCKETS or bucket in {"ingreso_operativo", "ingreso_no_operativo"}:
        return (zero, amount) if amount >= 0 else (-amount, zero)
    # Costos, gastos, ISR, devoluciones y dividendos decretados: deudores.
    return (amount, zero) if amount >= 0 else (zero, -amount)


def sort_key(code: str):
    return [(0, int(s)) if s.isdigit() else (1, s) for s in code.split(".")]


# --------------------------------------------------------------------------
# Generacion
# --------------------------------------------------------------------------

def build(prd_path: Path) -> None:
    text = prd_path.read_text(encoding="utf-8")
    blocks = read_csv_blocks(text)

    anexo_a = block_with(blocks, "codigo", "nombre", "hoja", "fila_excel", "codigo_fuente", "tipo")
    anexo_b_groups = [
        r for rows in blocks if set(rows[0].keys()) == {"codigo", "nombre"} for r in rows
    ]
    anexo_b1 = block_with(blocks, "numero_pdf", "codigo", "nombre_altamira", "debe_2025")
    anexo_c_par = block_with(blocks, "parametro", "2024", "2025", "observacion")
    anexo_c_prod = block_with(blocks, "periodo", "producto", "unidades", "precio_unitario")
    anexo_d = block_with(blocks, "ratio_key", "valor", "unidad")
    anexo_e = block_with(blocks, "concepto", "valor_pdf_2024")

    # ---------------- Anexo A: catalogo original completo ----------------
    original = {}
    for row in anexo_a:
        code = canonical(row["codigo"])
        original[code] = {
            "code": code,
            "name": row["nombre"].strip(),
            "parent_code": parent_of(code),
            "is_group": row["tipo"].strip() == "grupo",
            "origin": "excel_original",
            "source_code": row["codigo_fuente"].strip(),
            "source_sheet": row["hoja"].strip(),
            "source_row": int(row["fila_excel"]),
            "alias": None,
            "case_number": None,
        }

    # Las raices se aseguran aunque el Excel no las repita en cada hoja.
    for root, info in ROOTS.items():
        original.setdefault(root, {
            "code": root, "name": info[0], "parent_code": None, "is_group": True,
            "origin": "excel_original", "source_code": root, "source_sheet": None,
            "source_row": None, "alias": None, "case_number": None,
        })

    # ---------------- Anexo B: extensiones industriales ----------------
    extension = {}
    for row in anexo_b_groups:
        code = canonical(row["codigo"])
        if code in original:
            continue
        extension[code] = {
            "code": code,
            "name": row["nombre"].strip(),
            "parent_code": parent_of(code),
            "is_group": True,
            "origin": "extension_altamira",
            "source_code": None,
            "source_sheet": None,
            "source_row": None,
            "alias": None,
            "case_number": None,
        }

    case_rows = []
    for row in anexo_b1:
        code = canonical(row["codigo"])
        case_rows.append({
            "case_number": int(row["numero_pdf"]),
            "code": code,
            "name": row["nombre_altamira"].strip(),
            "debit_2025": money(row["debe_2025"]) or "0.00",
            "credit_2025": money(row["haber_2025"]) or "0.00",
            "amount_2024": money(row["importe_2024"]),
            "amount_2023": money(row["importe_2023"]),
            "report_bucket": row["rubro"].strip(),
            "tag": row["etiqueta"].strip(),
        })
        if code in original:
            # Codigo reutilizado por equivalencia semantica: se conserva el
            # nombre del Excel y el nombre del caso queda como alias visible.
            original[code]["alias"] = row["nombre_altamira"].strip()
            original[code]["case_number"] = int(row["numero_pdf"])
        else:
            extension[code] = {
                "code": code,
                "name": row["nombre_altamira"].strip(),
                "parent_code": parent_of(code),
                "is_group": False,
                "origin": "extension_altamira",
                "source_code": None,
                "source_sheet": None,
                "source_row": None,
                "alias": None,
                "case_number": int(row["numero_pdf"]),
            }

    all_accounts = dict(original)
    all_accounts.update(extension)

    # Grupo = tipo declarado en el anexo A o existencia de descendientes.
    parents = {a["parent_code"] for a in all_accounts.values() if a["parent_code"]}
    for code, acc in all_accounts.items():
        if code in parents:
            acc["is_group"] = True

    # Rubro, etiquetas, naturaleza y clasificacion de flujo.
    case_by_code = {r["code"]: r for r in case_rows}
    for code, acc in all_accounts.items():
        nature, contra = nature_for(code)
        acc["nature"] = nature
        acc["is_contra"] = contra
        acc["active"] = True
        if code in case_by_code and not acc["is_group"]:
            acc["report_bucket"] = case_by_code[code]["report_bucket"]
            acc["tags"] = [case_by_code[code]["tag"]] if case_by_code[code]["tag"] else []
            acc["mapping_confirmed"] = True
        elif acc["is_group"]:
            acc["report_bucket"] = None
            acc["tags"] = []
            acc["mapping_confirmed"] = True
        else:
            acc["report_bucket"] = bucket_for(code)
            tag = tag_for(code)
            acc["tags"] = [tag] if tag else []
            acc["mapping_confirmed"] = False
        acc["cashflow_bucket"] = (
            None if acc["is_group"] else cashflow_for(acc["report_bucket"], acc["tags"])
        )

    missing_parents = sorted(
        {a["parent_code"] for a in all_accounts.values()
         if a["parent_code"] and a["parent_code"] not in all_accounts}
    )
    if missing_parents:
        raise SystemExit("Padres inexistentes en el seed: " + ", ".join(missing_parents))

    def ordered(accounts):
        return [accounts[c] for c in sorted(accounts, key=sort_key)]

    write_json("catalog_original.json", {
        "source": "Anexo A del PRD v3.0 (hojas Reales y Nominales del Excel original)",
        "accounts": ordered(original),
    })
    write_json("catalog_altamira.json", {
        "source": "Anexo B del PRD v3.0 (extension propuesta, compatible con el catalogo original)",
        "accounts": ordered(extension),
        "case_aliases": [
            {"code": c, "alias": original[c]["alias"], "case_number": original[c]["case_number"]}
            for c in sorted(original, key=sort_key) if original[c]["alias"]
        ],
    })

    # ---------------- Saldos por periodo ----------------
    rows_2025 = [
        {"code": r["code"], "debit": r["debit_2025"], "credit": r["credit_2025"],
         "case_number": r["case_number"]}
        for r in case_rows
    ]
    write_json("trial_balance_2025.json", {
        "year": 2025,
        "input_type": "balanza_precierre",
        "label": "Balanza de comprobacion antes del cierre 2025",
        "rows": rows_2025,
    })

    def presentation_rows(field):
        out = []
        for r in case_rows:
            if r[field] is None:
                continue
            debit, credit = to_debit_credit(r["report_bucket"], Decimal(r[field]))
            out.append({
                "code": r["code"],
                "debit": str(debit.quantize(Decimal("0.01"))),
                "credit": str(credit.quantize(Decimal("0.01"))),
                "presentation_amount": r[field],
                "case_number": r["case_number"],
            })
        return out

    write_json("statements_2024.json", {
        "year": 2024,
        "input_type": "estados_cerrados",
        "label": "Estados financieros cerrados 2024",
        "rows": presentation_rows("amount_2024"),
    })
    write_json("balances_2023.json", {
        "year": 2023,
        "input_type": "balance_cerrado",
        "label": "Balance general 2023 (comparativo para el flujo de efectivo)",
        "rows": presentation_rows("amount_2023"),
    })

    # ---------------- Parametros, productos, industria ----------------
    par = {r["parametro"].strip(): r for r in anexo_c_par}

    def param(key, year):
        value = par[key][year].strip()
        return value or None

    periods = [{
        "year": 2023,
        "input_type": "balance_cerrado",
        "label": "Balance general 2023",
        "tax_rate": "0.25",
        "shares": 200000,
        "par_value": "5.00",
        "commercial_days": 360,
        "credit_sales_fraction": "1",
        "dividends_declared": None,
        "market_price": None,
        "no_asset_disposals": False,
        "comment": "Solo balance: comparativo para el flujo de efectivo 2024.",
    }]
    for year in ("2024", "2025"):
        periods.append({
            "year": int(year),
            "input_type": "estados_cerrados" if year == "2024" else "balanza_precierre",
            "label": "Ejercicio " + year,
            "tax_rate": param("tasa_isr", year),
            "shares": int(Decimal(param("acciones", year))),
            "par_value": money(param("valor_nominal", year)),
            "commercial_days": int(Decimal(param("dias", year))),
            "credit_sales_fraction": param("fraccion_ventas_credito", year),
            "dividends_declared": money(param("dividendos_declarados", year)),
            "market_price": money(param("precio_mercado", year)),
            "no_asset_disposals": (param("sin_bajas_activos", year) or "").lower() == "true",
            "comment": None,
        })

    write_json("parameters.json", {
        "source": "Anexo C del PRD v3.0",
        "periods": periods,
        "products_sales": [
            {
                "year": int(r["periodo"]),
                "product": r["producto"].strip(),
                "quantity": str(Decimal(r["unidades"])),
                "unit_price": money(r["precio_unitario"]),
            }
            for r in anexo_c_prod
        ],
    })

    write_json("industry.json", {
        "source": "Anexo D del PRD v3.0",
        "applies_to_years": [2024, 2025],
        "benchmarks": [
            {"ratio_key": r["ratio_key"].strip(), "value": r["valor"].strip(),
             "unit": r["unidad"].strip()}
            for r in anexo_d
        ],
    })

    write_json("fixtures_2024.json", {
        "source": "Anexo E del PRD v3.0 - valores impresos en el PDF. NO son entradas.",
        "note": "Se usan unicamente como fixtures de verificacion en las pruebas.",
        "values": {r["concepto"].strip(): r["valor_pdf_2024"].strip() for r in anexo_e},
    })

    # ---------------- Resumen de control ----------------
    debit_total = sum(Decimal(r["debit"]) for r in rows_2025)
    credit_total = sum(Decimal(r["credit"]) for r in rows_2025)
    print("catalogo original .......... %4d cuentas" % len(original))
    print("extension Altamira ........ %4d cuentas" % len(extension))
    print("cuentas del caso 2025 ..... %4d (esperado 50)" % len(rows_2025))
    print("balanza 2025 Debe ......... %16s" % format(debit_total, ",.2f"))
    print("balanza 2025 Haber ........ %16s" % format(credit_total, ",.2f"))
    print("diferencia ................ %16s" % format(debit_total - credit_total, ",.2f"))
    if len(rows_2025) != 50:
        raise SystemExit("El caso debe tener exactamente 50 cuentas en 2025")
    if not (debit_total == credit_total == Decimal("20116250.00")):
        raise SystemExit("La balanza 2025 no cuadra en 20,116,250")
    print("OK: seeds generados y verificados.")


def write_json(name, payload):
    path = SEED_DIR / name
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("escrito " + path.name)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python generate_seed.py <ruta al PRD .md>")
    build(Path(sys.argv[1]).resolve())

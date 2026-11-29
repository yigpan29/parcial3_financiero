"""Coherencia del informe ejecutivo con los resultados del aplicativo y formato
compacto del PDF de indicadores complementarios.

Las cifras esperadas se toman del motor: si un calculo cambia, la prueba exige
actualizar el informe en lugar de dejarlo desactualizado.
"""

from __future__ import annotations

import io
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pytest

from app.engine import compute_all
from app.export import pdf as pdf_export
from app.export.report import build_report
from app.seedload import build_dataset

INFORME = Path(__file__).resolve().parents[2] / "docs" / "INFORME_EJECUTIVO.md"


def _money(value) -> str:
    return f"{Decimal(value):,.2f}"


def _pct(fraction) -> str:
    return f"{Decimal(fraction) * 100:,.2f}%"


@pytest.fixture(scope="module")
def result():
    return compute_all(build_dataset(), 2025, 2024)


@pytest.fixture(scope="module")
def informe() -> str:
    if not INFORME.exists():
        pytest.skip("docs/INFORME_EJECUTIVO.md no está disponible en este entorno")
    return INFORME.read_text(encoding="utf-8")


def _prose(text: str) -> str:
    """Texto con los saltos de linea del Markdown convertidos en espacios."""
    return " ".join(text.split())


def test_semaforo_del_informe_coincide_con_el_modulo_de_razones(result, informe):
    ratios = result["ratios"]["ratios"]
    count_2025 = Counter(r["status"] for r in ratios)
    count_2024 = Counter(r["status_base"] for r in ratios)
    prose = _prose(informe)
    assert f"**{count_2025['desfavorable']} quedan en rojo**" in prose
    assert f"**{count_2025['aceptable']} en amarillo**" in prose
    assert count_2025["favorable"] == 0 and "**ninguna en verde**" in prose
    assert (f"En 2024 había {count_2024['favorable']} en verde, "
            f"{count_2024['aceptable']} en amarillo") in prose
    assert "Nueve quedan en rojo" not in prose and "cuatro en amarillo" not in prose
    # La tabla del informe asigna el mismo color a cada razón.
    colors = {"favorable": "Verde", "aceptable": "Amarillo", "desfavorable": "Rojo"}
    rows = [line for line in informe.splitlines() if line.startswith("| ") and "Semáforo" not in line]
    for ratio in ratios:
        line = next((l for l in rows if f"| {colors[ratio['status_base']]} | {colors[ratio['status']]} |" in l
                     and ratio["category"] in l), None)
        assert line is not None, ratio["key"]


def test_cifras_principales_del_informe(result, informe):
    income, balance, flow = (result["income"]["totals"], result["balance"]["totals"],
                             result["cashflow"]["totals"])
    base_balance = result["balance_base"]["totals"]
    extras = result["extras"]
    expected = [
        _money(income["ventas_netas"]), _money(income["utilidad_neta"]),
        _money(balance["activos_totales"]), _money(balance["pasivos_totales"]),
        _money(balance["patrimonio"]), _money(balance["retenidas_cierre"]),
        _money(flow["flujo_operacion"]), f"({_money(-Decimal(flow['fcl']))})",
        # Variacion de pasivos totales (antes el informe decia 18.93%).
        "+" + _pct((Decimal(balance["pasivos_totales"]) - Decimal(base_balance["pasivos_totales"]))
                   / Decimal(base_balance["pasivos_totales"])),
        _money(extras["costo_politica_credito"]["valor"]).replace(".00", ""),
        _money(extras["escudo_fiscal"]["ahorro_efectivo"]).replace(".00", ""),
        _money(extras["escudo_fiscal"]["escenario_sin_gastos"]["flujo_operacion"]).replace(".00", ""),
        _money(extras["costo_despues_impuestos"]["items"][0]["costo_neto"]).replace(".00", ""),
    ]
    prose = _prose(informe)
    for text in expected:
        assert text in prose, text
    assert "18.93%" not in informe
    assert "231,500" not in informe                      # afirmacion erronea eliminada
    assert "convenants" not in informe


def test_capital_de_trabajo_y_du_pont_del_informe(result, informe):
    serie = next(s for s in result["extras"]["utilidad_vs_flujo"]["series"] if s["year"] == 2025)
    for group in serie["principales_grupos"]:
        amount = f"{abs(group['efecto']):,.0f}"
        assert amount in informe, group["nombre"]
    for effect in result["extras"]["dupont_descompuesto"]["efectos"]:
        value = Decimal(effect["efecto"]) * 100
        text = f"{'−' if value < 0 else '+'}{abs(value):.2f} pp"
        assert text in informe, effect["factor"]


def test_informe_responde_las_siete_preguntas(informe):
    for heading in ("### 3.1", "### 3.2", "### 3.3", "### 3.4", "### 3.5", "### 3.6", "### 3.7"):
        assert heading in informe
    assert "va en inversión" in informe and "van en financiamiento" in informe
    assert "relajación de la política de\ncrédito" in informe or "relajación de la política de crédito" in informe
    assert "Período promedio de cobro de 50.07 días" in informe


def test_pdf_de_indicadores_compacto_y_otros_modulos_sin_cambios(result):
    payload = dict(result, scenario={"id": 1, "name": "Prueba"})
    report = build_report(payload, "indicadores")
    assert report["compacto"] is True
    pages = pdf_export.render(report).count(b"/Type /Page\n") or \
        pdf_export.render(report).count(b"/Type /Page")
    assert pages <= 6, pages                              # antes: 10 paginas
    # Todos los bloques y notas siguen presentes.
    assert len(report["blocks"]) == 10
    for module in ("razones", "analisis", "flujo"):
        assert build_report(payload, module)["compacto"] is False

"""Pruebas de integracion API + PostgreSQL.

Cubren T01, T02, T04, T05, T06, T19, T20, T23, T24, T25, T26, T27, T28, T29,
T30 y T32 del plan de pruebas. Requieren la base de datos: se omiten
automaticamente si no hay PostgreSQL disponible (por ejemplo al correr las
pruebas unitarias en el host sin Docker).

Ejecucion recomendada:
    docker compose run --rm api python -m pytest
"""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.db import engine
from app.main import app


def _database_available() -> bool:
    try:
        with engine().connect():
            return True
    except Exception:  # noqa: BLE001
        return False


pytestmark = pytest.mark.skipif(
    not _database_available(),
    reason="Sin PostgreSQL disponible: estas pruebas corren dentro de Docker.",
)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def base_scenario(client) -> dict:
    payload = client.get("/api/scenarios").json()
    return next(item for item in payload["scenarios"] if item["is_base"])


@pytest.fixture
def sandbox(client, base_scenario) -> dict:
    """Clon aislado del caso base para las pruebas que modifican datos."""
    name = f"prueba {uuid.uuid4().hex[:8]}"
    response = client.post(f"/api/scenarios/{base_scenario['id']}/clone",
                           json={"name": name})
    assert response.status_code == 201, response.text
    scenario = response.json()["scenario"]
    yield scenario
    client.delete(f"/api/scenarios/{scenario['id']}")


def period_of(scenario: dict, year: int) -> dict:
    return next(period for period in scenario["periods"] if period["year"] == year)


def test_periodo_nuevo_isr_calculado_y_contrapartida_manual(client):
    fresh = client.post("/api/scenarios", json={"name": f"ISR {uuid.uuid4().hex[:8]}"})
    assert fresh.status_code == 201
    scenario_id = fresh.json()["scenario"]["id"]
    try:
        created = client.post(f"/api/scenarios/{scenario_id}/periods", json={"year": 2032})
        assert created.status_code == 201, created.text
        period_id = created.json()["period"]["id"]
        endpoint = f"/api/periods/{period_id}"

        def save(*rows):
            new = client.put(f"{endpoint}/balances", json={"rows": rows})
            assert new.status_code == 200, new.text
            return next(c for c in new.json()["validation"]["checks"] if c["key"] == "balanza")

        check = save({"code": "1.1.01.03", "debit": "100"},
                     {"code": "4.4.01", "credit": "100"})
        assert check["detail"]["diferencia"] == "25"
        assert client.post(f"{endpoint}/validate").status_code == 422
        check = save({"code": "2.1.03.01", "credit": "25"})
        assert check["detail"]["debe"] == check["detail"]["haber"] == "125"
        assert check["detail"]["debe_capturado"] == "100"
        assert client.post(f"{endpoint}/validate").status_code == 200
        analysis = client.get(f"/api/analysis/{scenario_id}?target=2032").json()
        assert analysis["income"]["totals"]["utilidad_neta"] == "75"
        assert analysis["income"]["isr_detail"]["referencia"] is None
        balances = client.get(f"{endpoint}/balances").json()
        assert balances["totals"]["debe"] == "100"
        assert balances["effective_totals"]["debe"] == "125"
        captured = balances["rows"]
        assert {row["code"] for row in captured} == {"1.1.01.03", "4.4.01", "2.1.03.01"}
        manual = client.post("/api/analysis/preview", json={
            "scenario_id": scenario_id, "target": 2032, "rows": [{"code": "6.4.04", "debit": "1"}],
        })
        assert manual.status_code == 422

        rate = client.put(f"{endpoint}/parameters", json={"tax_rate": "0.20"})
        assert rate.status_code == 200, rate.text
        validation = rate.json()["validation"]["checks"]
        assert next(c for c in validation if c["key"] == "balanza")["detail"]["diferencia"] == "-5"
        assert client.post(f"{endpoint}/validate").status_code == 422
        # Pago por caja, en vez de ISR pendiente. El usuario decide la contrapartida.
        check = save({"code": "1.1.01.03", "debit": "80"}, {"code": "2.1.03.01", "credit": "0"})
        assert check["status"] == "ok"
        assert client.post(f"{endpoint}/validate").status_code == 200
        for value in ("NaN", "Infinity"):
            bad = client.put(f"{endpoint}/balances",
                             json={"rows": [{"code": "4.4.01", "credit": value}]})
            assert bad.status_code == 422
        removed = client.delete(f"{endpoint}/balances/4.4.01")
        assert removed.status_code == 200
        checks = removed.json()["validation"]["checks"]
        assert next(c for c in checks if c["key"] == "balanza")["detail"]["diferencia"] == "80"
    finally:
        client.delete(f"/api/scenarios/{scenario_id}")


# ---------------------------------------------------------------- T01
def test_carga_inicial_completa(client, base_scenario):
    health = client.get("/api/health").json()
    assert health["status"] == "ok"
    # 154 cuentas del Excel original + 35 cuentas nuevas del caso (mapeo v3).
    assert health["cuentas"] >= 189
    assert health["periodos"] >= 3

    period = period_of(base_scenario, 2025)
    balances = client.get(f"/api/periods/{period['id']}/balances").json()
    assert balances["totals"]["cuentas"] == 50
    assert Decimal(balances["totals"]["debe"]) == Decimal("20116250")
    assert Decimal(balances["totals"]["haber"]) == Decimal("20116250")
    assert Decimal(balances["totals"]["diferencia"]) == 0


# ---------------------------------------------------------------- T02
def test_segunda_carga_no_duplica(client):
    """La carga del seed es idempotente: una segunda ejecucion no cambia nada."""
    from sqlalchemy.orm import Session

    from app.seedstore import seed_database

    before = client.get("/api/health").json()
    with Session(bind=engine()) as session:
        report = seed_database(session)
        session.commit()
    after = client.get("/api/health").json()

    assert report["accion"] == "sin_cambios"
    assert after["cuentas"] == before["cuentas"]
    assert after["periodos"] == before["periodos"]
    assert after["saldos"] == before["saldos"]


def test_analisis_completo_por_api(client, base_scenario):
    response = client.get(f"/api/analysis/{base_scenario['id']}",
                          params={"target": 2025, "base": 2024})
    assert response.status_code == 200
    payload = response.json()
    assert Decimal(payload["income"]["totals"]["utilidad_neta"]) == Decimal("208500")
    assert Decimal(payload["balance"]["totals"]["activos_totales"]) == Decimal("7793750")
    assert Decimal(payload["cashflow"]["totals"]["fcl"]) == Decimal("-669500")
    assert len(payload["ratios"]["ratios"]) == 13
    assert payload["validation"]["provisional"] is False


# ---------------------------------------------------------------- T28
def test_sugerencia_de_codigo_por_prefijo(client):
    payload = client.get("/api/accounts/suggest", params={"prefix": "6"}).json()
    assert payload["found"] is True
    assert payload["group_name"] == "Gastos"
    assert payload["nature"] == "deudora"
    assert payload["suggested_code"].startswith("6.")
    assert any(group["code"] == "6.1" for group in payload["subgroups"])
    # El catalogo actual del grupo 6 contiene todos los hijos de 6.1 a 6.7.
    # La sugerencia continua con 6.8, sin reutilizar numeros existentes.
    assert payload["suggested_code"] == "6.8"
    # No hay huecos en la numeracion actual del grupo.
    assert payload["codigos_libres"] == []

    missing = client.get("/api/accounts/suggest", params={"prefix": "9"}).json()
    assert missing["found"] is False


# ---------------------------------------------------------------- T05 y T24
def test_crear_cuenta_valida_y_disponible_en_otros_periodos(client, sandbox):
    period_2025 = period_of(sandbox, 2025)
    # El codigo libre lo da la propia sugerencia del catalogo (decision 2).
    code = client.get("/api/accounts/suggest", params={"prefix": "1.1.05"}).json()["suggested_code"]

    response = client.post("/api/accounts", json={
        "code": code,
        "name": "Inventario de prueba",
        "report_bucket": "activo_corriente",
        "cashflow_bucket": "operacion",
        "tags": ["inventario"],
        "add_to_period_id": period_2025["id"],
    })
    assert response.status_code == 201, response.text
    payload = response.json()
    assert payload["account"]["nature"] == "deudora"
    assert payload["account"]["report_bucket"] == "activo_corriente"
    assert payload["account"]["origin"] == "personalizada"
    assert payload["added_to_period"] == 2025

    # La cuenta nueva participa en los calculos: cambia inventario y razones.
    before = client.get(f"/api/analysis/{sandbox['id']}",
                        params={"target": 2025, "base": 2024}).json()
    client.put(f"/api/periods/{period_2025['id']}/balances",
               json={"rows": [{"code": code, "debit": "100000", "credit": "0"}]})
    after = client.get(f"/api/analysis/{sandbox['id']}",
                       params={"target": 2025, "base": 2024}).json()

    ratios_before = {r["key"]: r["value"] for r in before["ratios"]["ratios"]}
    ratios_after = {r["key"]: r["value"] for r in after["ratios"]["ratios"]}
    assert ratios_after["rotacion_inventario"] != ratios_before["rotacion_inventario"]
    assert (Decimal(after["balance"]["totals"]["activos_corrientes"])
            - Decimal(before["balance"]["totals"]["activos_corrientes"])) == Decimal("100000")

    # Queda disponible en el buscador de otro periodo del mismo escenario.
    period_2024 = period_of(sandbox, 2024)
    search = client.get("/api/accounts", params={
        "query": code, "only_imputable": True, "period_id": period_2024["id"]}).json()
    assert search["accounts"][0]["code"] == code
    assert search["accounts"][0]["in_period"] is False

    # Limpieza: primero la fila del periodo, luego la cuenta (sin historial se elimina).
    client.delete(f"/api/periods/{period_2025['id']}/balances/{code}")
    removed = client.delete(f"/api/accounts/{payload['account']['id']}")
    assert removed.json()["accion"] == "eliminada"


# ---------------------------------------------------------------- T06
@pytest.mark.parametrize("payload,expected", [
    ({"code": "1.1.03", "name": "Duplicada"}, "ya existe"),
    ({"code": "1.9.99.01", "name": "Padre inexistente"}, "no existe"),
    ({"code": "7.1.01", "name": "Raiz invalida"}, "Codigo invalido"),
    ({"code": "1.1.03.99", "name": "Padre especifico"}, "cuenta especifica"),
    ({"code": "6.1.01.99", "name": "Rubro incompatible", "report_bucket": "activo_corriente"},
     "no es compatible"),
])
def test_rechazo_de_cuentas_invalidas(client, payload, expected):
    response = client.post("/api/accounts", json=payload)
    assert response.status_code == 422
    text = response.text
    assert expected.lower() in text.lower(), text


# ---------------------------------------------------------------- T23 y T25
def test_agregar_cuentas_del_catalogo(client, sandbox):
    period = period_of(sandbox, 2025)

    # Cuenta del Excel original que el caso no usa.
    response = client.post(f"/api/periods/{period['id']}/accounts",
                           json={"codes": ["1.1.01.01"]})
    assert response.status_code == 200, response.text
    assert response.json()["agregadas"][0]["code"] == "1.1.01.01"

    rows = client.get(f"/api/periods/{period['id']}/balances").json()["rows"]
    added = next(row for row in rows if row["code"] == "1.1.01.01")
    assert Decimal(added["debit"]) == 0 and Decimal(added["credit"]) == 0

    # Duplicado y grupo no imputable.
    again = client.post(f"/api/periods/{period['id']}/accounts",
                        json={"codes": ["1.1.01.01"]})
    assert again.status_code == 422
    assert "ya esta agregada" in again.text.lower()

    group = client.post(f"/api/periods/{period['id']}/accounts", json={"codes": ["1.1"]})
    assert group.status_code == 422
    assert "no admite saldos" in group.text.lower()


# ---------------------------------------------------------------- T19
def test_lote_con_una_fila_invalida_no_guarda_nada(client, sandbox):
    period = period_of(sandbox, 2025)
    before = client.get(f"/api/periods/{period['id']}/balances").json()
    original = {row["code"]: row["debit"] for row in before["rows"]}

    response = client.put(f"/api/periods/{period['id']}/balances", json={"rows": [
        {"code": "1.1.01.03", "debit": "400000", "credit": "0", "row": 1},
        {"code": "1.2.01", "debit": "no es numero", "credit": "0", "row": 2},
        {"code": "1.2.02", "debit": "1800000", "credit": "0", "row": 3},
    ]})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["guardado"] is False
    assert any(error["row"] == 2 for error in detail["errors"])

    after = client.get(f"/api/periods/{period['id']}/balances").json()
    assert {row["code"]: row["debit"] for row in after["rows"]} == original


def test_rechazos_de_captura(client, sandbox):
    period = period_of(sandbox, 2025)
    cases = [
        ([{"code": "1.1.01.03", "debit": "-500", "credit": "0"}], "negativos"),
        ([{"code": "1.1.01.03", "debit": "100", "credit": "100"}], "Debe y Haber positivos"),
        ([{"code": "1.1", "debit": "100", "credit": "0"}], "no admite saldos"),
        ([{"code": "9.9.99", "debit": "100", "credit": "0"}], "no existe"),
    ]
    for rows, expected in cases:
        response = client.put(f"/api/periods/{period['id']}/balances", json={"rows": rows})
        assert response.status_code == 422, rows
        assert expected.lower() in response.text.lower(), response.text


# ---------------------------------------------------------------- T27
def test_el_isr_no_es_editable(client, sandbox):
    period = period_of(sandbox, 2025)
    response = client.put(f"/api/periods/{period['id']}/balances",
                          json={"rows": [{"code": "6.4.04", "debit": "1", "credit": "0"}]})
    assert response.status_code == 422
    assert "calculado automáticamente" in response.text.lower()

    rows = client.get(f"/api/periods/{period['id']}/balances").json()["rows"]
    isr_row = next(row for row in rows if row["code"] == "6.4.04")
    assert isr_row["readonly"] is True

    removal = client.delete(f"/api/periods/{period['id']}/balances/6.4.04")
    assert removal.status_code == 422


# ---------------------------------------------------------------- T22 y T27
def test_cambiar_intereses_recalcula_sin_tocar_la_uaii(client, sandbox):
    period = period_of(sandbox, 2025)
    before = client.get(f"/api/analysis/{sandbox['id']}",
                        params={"target": 2025, "base": 2024}).json()

    client.put(f"/api/periods/{period['id']}/balances",
               json={"rows": [{"code": "6.3.01", "debit": "314000", "credit": "0"}]})
    after = client.get(f"/api/analysis/{sandbox['id']}",
                       params={"target": 2025, "base": 2024}).json()

    assert after["income"]["totals"]["uaii"] == before["income"]["totals"]["uaii"]
    assert Decimal(after["income"]["totals"]["uai"]) == Decimal("178000")
    assert Decimal(after["income"]["totals"]["isr"]) == Decimal("44500")
    assert Decimal(after["income"]["totals"]["utilidad_neta"]) == Decimal("133500")

    # El ISR calculado difiere de la referencia del seed: se avisa.
    isr = after["income"]["isr_detail"]
    assert Decimal(isr["referencia"]) == Decimal("69500")
    assert Decimal(isr["diferencia"]) == Decimal("-25000")
    codes = [warning["code"] for warning in after["warnings"]]
    assert "isr_difiere_referencia" in codes


# ---------------------------------------------------------------- T04 y T30
def test_descuadre_guarda_con_alerta_y_queda_provisional(client, sandbox):
    period = period_of(sandbox, 2025)
    response = client.put(f"/api/periods/{period['id']}/balances",
                          json={"rows": [{"code": "1.2.01", "debit": "700000", "credit": "0"}]})
    assert response.status_code == 200
    validation = response.json()["validation"]
    assert validation["provisional"] is True
    assert any(check["key"] == "balanza" and check["status"] == "error"
               for check in validation["checks"])

    # El dato queda guardado aunque descuadre.
    rows = client.get(f"/api/periods/{period['id']}/balances").json()["rows"]
    assert Decimal(next(r for r in rows if r["code"] == "1.2.01")["debit"]) == Decimal("700000")

    # No se puede marcar como validado.
    blocked = client.post(f"/api/periods/{period['id']}/validate")
    assert blocked.status_code == 422
    assert "conciliaciones fallidas" in blocked.text.lower()


# ---------------------------------------------------------------- T26
def test_edicion_desde_el_estado_financiero_actualiza_la_captura(client, sandbox):
    period = period_of(sandbox, 2025)
    # Editar la partida de Caja y bancos como se hace desde el balance.
    client.put(f"/api/periods/{period['id']}/balances",
               json={"rows": [{"code": "1.1.01.03", "debit": "350000", "credit": "0"}],
                     "context": "edicion directa desde un estado financiero"})

    rows = client.get(f"/api/periods/{period['id']}/balances").json()["rows"]
    assert Decimal(next(r for r in rows if r["code"] == "1.1.01.03")["debit"]) == Decimal("350000")

    analysis = client.get(f"/api/analysis/{sandbox['id']}",
                          params={"target": 2025, "base": 2024}).json()
    caja = next(line for line in analysis["balance"]["lines"]
                if line["account_code"] == "1.1.01.03")
    assert Decimal(caja["amount"]) == Decimal("350000")

    audit = client.get("/api/audit", params={"limit": 20}).json()["items"]
    assert any(item["entity"] == "balances" and item["new_value"] == "350000.00"
               for item in audit)


# ---------------------------------------------------------------- T29
def test_quitar_fila_recalcula(client, sandbox):
    period = period_of(sandbox, 2025)
    before = client.get(f"/api/periods/{period['id']}/balances").json()
    assert before["totals"]["cuentas"] == 50

    response = client.delete(f"/api/periods/{period['id']}/balances/1.2.05")
    assert response.status_code == 200
    after = client.get(f"/api/periods/{period['id']}/balances").json()
    assert after["totals"]["cuentas"] == 49
    assert after["validation"]["provisional"] is True


# ---------------------------------------------------------------- T20
def test_clonar_escenario_deja_intacto_el_caso_base(client, base_scenario, sandbox):
    period = period_of(sandbox, 2025)
    client.put(f"/api/periods/{period['id']}/balances",
               json={"rows": [{"code": "4.4.01", "debit": "0", "credit": "9000000"}]})

    clone_analysis = client.get(f"/api/analysis/{sandbox['id']}",
                                params={"target": 2025, "base": 2024}).json()
    base_analysis = client.get(f"/api/analysis/{base_scenario['id']}",
                               params={"target": 2025, "base": 2024}).json()

    assert Decimal(clone_analysis["income"]["totals"]["ventas_brutas"]) == Decimal("9000000")
    assert Decimal(base_analysis["income"]["totals"]["ventas_brutas"]) == Decimal("9540000")
    assert Decimal(base_analysis["income"]["totals"]["utilidad_neta"]) == Decimal("208500")


# ---------------------------------------------------------------- T16
def test_precio_de_mercado_ausente_y_capturado(client, sandbox):
    period = period_of(sandbox, 2025)
    analysis = client.get(f"/api/analysis/{sandbox['id']}",
                          params={"target": 2025, "base": 2024}).json()
    assert analysis["extras"]["valor_libros_pu"]["pu"] is None

    client.put(f"/api/periods/{period['id']}/parameters", json={"market_price": "18.50"})
    with_price = client.get(f"/api/analysis/{sandbox['id']}",
                            params={"target": 2025, "base": 2024}).json()
    book = with_price["extras"]["valor_libros_pu"]
    assert Decimal(book["precio_mercado"]) == Decimal("18.50")
    assert book["pu"] is not None


def test_referencias_de_industria_editables(client, sandbox):
    period = period_of(sandbox, 2025)
    items = client.get(f"/api/periods/{period['id']}/industry").json()["items"]
    updated = [
        {"ratio_key": item["ratio_key"],
         "value": "0.05" if item["ratio_key"] == "margen" else item["value"],
         "unit": item["unit"]}
        for item in items
    ]
    response = client.put(f"/api/periods/{period['id']}/industry", json={"items": updated})
    assert response.status_code == 200
    analysis = client.get(f"/api/analysis/{sandbox['id']}",
                          params={"target": 2025, "base": 2024}).json()
    margin = next(r for r in analysis["ratios"]["ratios"] if r["key"] == "margen")
    assert Decimal(margin["industry"]) == Decimal("0.05")


# ---------------------------------------------------------------- T17
def test_ventas_por_producto_editables(client, sandbox):
    period = period_of(sandbox, 2025)
    response = client.put(f"/api/periods/{period['id']}/products", json={"items": [
        {"product": "Garrafones de 5 galones", "quantity": "1160000", "unit_price": "4.50"},
        {"product": "Cubetas industriales", "quantity": "480000", "unit_price": "9.00"},
    ]})
    assert response.status_code == 200
    analysis = client.get(f"/api/analysis/{sandbox['id']}",
                          params={"target": 2025, "base": 2024}).json()
    products = analysis["extras"]["ventas_por_producto"]
    assert Decimal(products["total_productos"]) == Decimal("9540000")
    assert Decimal(products["diferencia"]) == 0
    assert products["conciliado"] is True


# ---------------------------------------------------------------- T21
def test_cuenta_nueva_con_impacto_en_flujo(client, sandbox):
    """Una cuenta de balance sin clasificacion de flujo se detecta y avisa."""
    period_2024 = period_of(sandbox, 2024)
    period_2025 = period_of(sandbox, 2025)
    code = client.get("/api/accounts/suggest", params={"prefix": "1.1.04"}).json()["suggested_code"]
    created = client.post("/api/accounts", json={
        "code": code, "name": "Otro activo corriente de prueba",
        "report_bucket": "activo_corriente", "tags": [],
    })
    assert created.status_code == 201, created.text
    account = created.json()["account"]
    account_id = account["id"]
    # El codigo propone operacion. Se vacia manualmente para comprobar que
    # la validacion sigue detectando una clasificacion incompleta.
    assert account["cashflow_bucket"] == "operacion"
    assert account["mapping_confirmed"] is True
    cleared = client.patch(f"/api/accounts/{account_id}", json={
        "cashflow_bucket": None, "mapping_confirmed": False,
    })
    assert cleared.status_code == 200
    assert cleared.json()["account"]["cashflow_bucket"] is None

    client.post(f"/api/periods/{period_2024['id']}/accounts", json={"codes": [code]})
    client.post(f"/api/periods/{period_2025['id']}/accounts", json={"codes": [code]})
    client.put(f"/api/periods/{period_2025['id']}/balances",
               json={"rows": [{"code": code, "debit": "50000", "credit": "0"}]})

    analysis = client.get(f"/api/analysis/{sandbox['id']}",
                          params={"target": 2025, "base": 2024}).json()
    codes = [warning["code"] for warning in analysis["warnings"]]
    assert "cuentas_sin_clasificacion_flujo" in codes

    # Al clasificarla como operativa, la conciliacion vuelve a explicarse.
    client.patch(f"/api/accounts/{account_id}",
                 json={"cashflow_bucket": "operacion", "tags": ["anticipos"]})
    fixed = client.get(f"/api/analysis/{sandbox['id']}",
                       params={"target": 2025, "base": 2024}).json()
    fixed_codes = [warning["code"] for warning in fixed["warnings"]]
    assert "cuentas_sin_clasificacion_flujo" not in fixed_codes

    client.delete(f"/api/periods/{period_2025['id']}/balances/{code}")
    client.delete(f"/api/periods/{period_2024['id']}/balances/{code}")
    assert client.delete(f"/api/accounts/{account_id}").json()["accion"] == "eliminada"


# ---------------------------------------------------------------- T31
@pytest.mark.parametrize("module", [
    "captura", "resultados", "balance", "flujo", "razones", "analisis",
    "indicadores", "validacion", "completo",
])
@pytest.mark.parametrize("file_format", ["xlsx", "pdf"])
def test_exportacion_de_cada_modulo(client, base_scenario, module, file_format):
    response = client.get(
        f"/api/exports/{base_scenario['id']}/{module}.{file_format}",
        params={"target": 2025, "base": 2024},
    )
    assert response.status_code == 200
    assert len(response.content) > 1200
    if file_format == "pdf":
        assert response.content[:5] == b"%PDF-"
    else:
        assert response.content[:2] == b"PK"


@pytest.mark.parametrize(("module", "comparative", "columns", "concept", "values"), [
    ("resultados", False, ["USD"], "Ventas netas", [9311000]),
    ("resultados", True, ["2024", "2025"], "Ventas netas", [8575000, 9311000]),
    ("balance", True, ["2024", "2025"], "TOTAL DE ACTIVOS", [6985250, 7793750]),
    ("flujo", False, ["USD"], "Flujo neto de operación", [194500]),
    ("flujo", True, ["2024", "2025"], "Flujo neto de operación", [734250, 194500]),
])
def test_exportacion_formal_muestra_los_periodos_seleccionados(
    client, base_scenario, module, comparative, columns, concept, values,
):
    from io import BytesIO
    from openpyxl import load_workbook

    response = client.get(f"/api/exports/{base_scenario['id']}/{module}.xlsx", params={
        "target": 2025, "base": 2024, "comparative": str(comparative).lower(),
    })
    assert response.status_code == 200
    workbook = load_workbook(BytesIO(response.content), data_only=True)
    rows = list(workbook.active.values)
    assert rows[0][0] == "INDUSTRIAS PLÁSTICAS ALTAMIRA, S.A."
    assert list(next(row for row in rows if row[0] == "Concepto")[1:]) == columns
    assert list(next(row for row in rows if row[0] == concept)[1:]) == values
    if module == "resultados":
        upa = next(row for row in workbook.active.rows if row[0].value == "Utilidad por acción (UPA)")
        assert upa[-1].value == 1.0425
        assert upa[-1].number_format == "#,##0.00;(#,##0.00)"
    if module == "balance":
        retained = list(workbook.worksheets[1].values)
        assert next(row for row in retained if row[0] == "Saldo final de utilidades retenidas")[1] == 2101750
        assert any("diferencia 0.00 USD" in str(row[0]) for row in rows)


def test_edicion_actualiza_los_tres_estados_y_sus_exportaciones(client, sandbox):
    from io import BytesIO
    from openpyxl import load_workbook

    sid = sandbox["id"]
    target = period_of(sandbox, 2025)["id"]
    payload = client.put(f"/api/periods/{target}/balances", json={"rows": [
        {"code": "4.4.01", "credit": "9540100"},
        {"code": "1.1.01.03", "debit": "337850"},
        {"code": "2.1.03.01", "credit": "88025"},
    ]})
    assert payload.status_code == 200, payload.text
    report = client.get(f"/api/analysis/{sid}?target=2025&base=2023").json()
    assert report["cashflow"]["base_year"] == 2024
    for key, amount in (("income", ("utilidad_neta", "208575")),
                        ("balance", ("activos_totales", "7793850")),
                        ("cashflow", ("flujo_operacion", "194600"))):
        assert report[key]["totals"][amount[0]] == amount[1]
    assert report["cashflow"]["checks"]["conciliacion"]["conciliado"]
    for module, label, amount in (("resultados", "UTILIDAD NETA", 208575),
                                  ("balance", "TOTAL DE ACTIVOS", 7793850),
                                  ("flujo", "Flujo neto de operación", 194600)):
        endpoint = f"/api/exports/{sid}/{module}"
        params = {"target": 2025, "comparative": False}
        workbook = load_workbook(BytesIO(client.get(endpoint + ".xlsx", params=params).content), data_only=True)
        assert next(row for row in workbook.active.values if row[0] == label)[1] == amount
        assert client.get(endpoint + ".pdf", params=params).content.startswith(b"%PDF-")


def test_movimientos_invalida_el_periodo_y_los_dependientes(client, sandbox):
    current = period_of(sandbox, 2025)["id"]
    opening = period_of(sandbox, 2024)["id"]
    endpoint = f"/api/periods/{opening}/movements"
    assert client.post(f"/api/periods/{current}/validate").status_code == 200
    incorrect = client.post(endpoint, json={"account_code": "1.2.13", "section": "inversion",
                                           "movement_type": "compra", "amount": "25"})
    assert incorrect.status_code == 422
    assert client.get(f"/api/periods/{current}").json()["period"]["validated"]
    movement = client.post(endpoint, json={"account_code": "1.2.13", "section": "inversion",
                                          "movement_type": "compra", "amount": "-250000"})
    assert movement.status_code == 201
    registered, = movement.json()["items"]
    assert registered["amount"] == "-250000"
    assert not client.get(f"/api/periods/{current}").json()["period"]["validated"]
    assert client.post(f"/api/periods/{current}/validate").status_code == 200
    removed = client.delete(f"{endpoint}/{registered['id']}")
    assert removed.status_code == 200 and removed.json()["items"] == []
    assert not client.get(f"/api/periods/{current}").json()["period"]["validated"]


# ---------------------------------------------------------------- T32
def test_restablecer_caso_base(client, base_scenario):
    period = period_of(base_scenario, 2025)

    sin_confirmacion = client.post("/api/admin/reset")
    assert sin_confirmacion.status_code == 422

    client.put(f"/api/periods/{period['id']}/balances",
               json={"rows": [{"code": "1.2.01", "debit": "1", "credit": "0"}]})
    modified = client.get(f"/api/periods/{period['id']}/balances").json()
    assert Decimal(next(r for r in modified["rows"]
                        if r["code"] == "1.2.01")["debit"]) == Decimal("1")

    response = client.post("/api/admin/reset", params={"confirm": "RESTABLECER"})
    assert response.status_code == 200, response.text
    assert response.json()["accion"] == "restablecido"

    scenarios = client.get("/api/scenarios").json()["scenarios"]
    base = next(item for item in scenarios if item["is_base"])
    restored_period = period_of(base, 2025)
    restored = client.get(f"/api/periods/{restored_period['id']}/balances").json()
    assert restored["totals"]["cuentas"] == 50
    assert Decimal(restored["totals"]["debe"]) == Decimal("20116250")
    assert Decimal(next(r for r in restored["rows"]
                        if r["code"] == "1.2.01")["debit"]) == Decimal("650000")
    assert restored["validation"]["provisional"] is False

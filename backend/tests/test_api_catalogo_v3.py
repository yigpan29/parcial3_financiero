"""Pruebas de integracion del mapeo de catalogo v3 sobre PostgreSQL.

Comprueban por API lo que la seccion 5 y 6 del encargo piden de la base de
datos: codificacion migrada, cuentas generales que admiten saldo, busqueda por
los dos nombres, sugerencia de codigos y validaciones de jerarquia. Se omiten
sin PostgreSQL, igual que el resto de las pruebas de integracion.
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
    name = f"prueba v3 {uuid.uuid4().hex[:8]}"
    response = client.post(f"/api/scenarios/{base_scenario['id']}/clone", json={"name": name})
    assert response.status_code == 201, response.text
    scenario = response.json()["scenario"]
    yield scenario
    client.delete(f"/api/scenarios/{scenario['id']}")


def period_of(scenario: dict, year: int) -> dict:
    return next(period for period in scenario["periods"] if period["year"] == year)


def account(client, code: str) -> dict:
    payload = client.get("/api/accounts", params={"query": code, "limit": 500}).json()
    return next(a for a in payload["accounts"] if a["code"] == code)


# ------------------------------------------------------------------ seccion 6
def test_el_catalogo_pasa_sus_propias_validaciones(client):
    payload = client.get("/api/admin/catalog-check").json()
    assert payload["ok"] is True, payload["problemas"]
    assert payload["problemas"] == []
    assert payload["cuentas_del_caso"] == 50
    # Conserva las 26 recodificaciones del caso y agrega la correccion de ISR
    # retenido, que pertenece al catalogo general y no a las 50 cuentas del caso.
    assert len([a for a in payload["recodificadas"] if a['case_number'] is not None]) == 26
    assert {(a['previous_code'], a['code']) for a in payload['recodificadas']
            if a['case_number'] is None} == {('2.1.04.04', '2.1.03.02')}
    # Los nodos mixtos que quedan: las cuentas 5, 12 y 34 usan subcuenta.
    assert {c["code"] for c in payload["cuentas_generales"]} == {"2.1.03", "3.2"}


def test_el_catalogo_llega_ordenado_numerica_y_jerarquicamente(client):
    codes = [a["code"] for a in client.get(
        "/api/accounts", params={"limit": 5000}).json()["accounts"]]
    key = lambda code: [int(p) for p in code.split(".")]  # noqa: E731
    assert codes == sorted(codes, key=key)
    assert codes.index("6.7") > codes.index("6.6")


def test_la_recodificacion_no_se_repite(client):
    """Reiniciar no vuelve a migrar ni duplica registros."""
    from sqlalchemy.orm import Session

    from app.recode import recode

    before = client.get("/api/health").json()
    with Session(bind=engine()) as session:
        report = recode(session)
        session.commit()
    after = client.get("/api/health").json()
    assert report["accion"] == "sin_cambios"
    assert after == before


# ------------------------------------------------------------------ seccion 2
def test_reiniciar_no_sobrescribe_las_ediciones_del_catalogo(client):
    """La realineacion del mapeo se aplica una sola vez, no en cada arranque."""
    from sqlalchemy.orm import Session

    from app.recode import realign_catalog

    cuenta = account(client, "1.1.08")  # cuenta del Excel que el caso no usa
    patched = client.patch(f"/api/accounts/{cuenta['id']}",
                           json={"alias": "Seguros anticipados del usuario"})
    assert patched.status_code == 200, patched.text
    try:
        with Session(bind=engine()) as session:
            report = realign_catalog(session)
            session.commit()
        assert report["accion"] == "sin_cambios"
        assert account(client, "1.1.08")["alias"] == "Seguros anticipados del usuario"
    finally:
        client.patch(f"/api/accounts/{cuenta['id']}", json={"alias": None})
    assert account(client, "1.1.08")["alias"] is None


def test_las_cuentas_del_caso_usan_subcuenta_especifica(client, sandbox):
    """Caja y bancos, depreciacion acumulada y mano de obra directa."""
    period = period_of(sandbox, 2025)
    rows = {r["code"]: r for r in
            client.get(f"/api/periods/{period['id']}/balances").json()["rows"]}
    esperado = {
        "1.1.01.03": ("1.1.01", 5, Decimal("337750")),
        "1.2.11.05": ("1.2.11", 12, Decimal("2662000")),
        "5.4.03": ("5.4", 34, Decimal("1415000")),
    }
    for codigo, (padre, caso, importe) in esperado.items():
        cuenta = account(client, codigo)
        assert cuenta["kind"] == "especifica", codigo
        assert cuenta["case_number"] == caso, codigo
        assert cuenta["parent_code"] == padre, codigo
        assert codigo in rows, codigo
        neto = Decimal(rows[codigo]["debit"]) + Decimal(rows[codigo]["credit"])
        assert neto == importe, codigo
        # El padre volvio a ser agrupador puro y no admite saldos.
        grupo = account(client, padre)
        assert grupo["kind"] == "grupo", padre
        assert grupo["allows_balance"] is False, padre
        assert grupo["case_number"] is None, padre
        assert padre not in rows, padre


def test_una_cuenta_general_admite_saldo_directo(client, sandbox):
    period = period_of(sandbox, 2025)
    # 3.2 tiene subcuenta (3.2.01) y admite saldo directo a la vez.
    general = account(client, "3.2")
    assert general["kind"] == "general"
    assert general["allows_balance"] is True
    assert general["allows_children"] is True
    assert general["balance_scope"] == "propio"

    client.post(f"/api/periods/{period['id']}/accounts", json={"codes": ["3.2"]})
    response = client.put(f"/api/periods/{period['id']}/balances",
                          json={"rows": [{"code": "3.2", "debit": "0", "credit": "90000"}]})
    assert response.status_code == 200, response.text
    assert response.json()["guardado"] is True
    rows = {r["code"]: r for r in
            client.get(f"/api/periods/{period['id']}/balances").json()["rows"]}
    # El saldo general y el de la subcuenta conviven, cada uno una sola vez.
    assert Decimal(rows["3.2"]["credit"]) == Decimal("90000")
    assert Decimal(rows["3.2.01"]["credit"]) == Decimal("400000")


def test_una_cuenta_general_aparece_en_el_buscador_de_imputables(client):
    payload = client.get("/api/accounts", params={
        "query": "3.2", "only_imputable": True, "limit": 50}).json()
    codes = {a["code"] for a in payload["accounts"]}
    assert "3.2" in codes             # cuenta general
    assert "3.2.01" in codes          # y su subcuenta
    # Los agrupadores puros no se listan, tengan o no subcuentas con saldo.
    sin_grupos = {a["code"] for a in client.get("/api/accounts", params={
        "query": "1.1.01", "only_imputable": True, "limit": 500}).json()["accounts"]}
    assert "1.1.01" not in sin_grupos
    assert "1.1.01.03" in sin_grupos


def test_saldo_general_y_subcuenta_avisan_sin_modificar_importes(client, sandbox):
    """Capturar en la cuenta general y en su subcuenta avisa, no borra nada."""
    period = period_of(sandbox, 2025)
    client.post(f"/api/periods/{period['id']}/accounts", json={"codes": ["3.2"]})
    response = client.put(f"/api/periods/{period['id']}/balances", json={
        "rows": [{"code": "3.2", "debit": "0", "credit": "90000"}]})
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["guardado"] is True
    # El alcance declarado es "propio": no hay duplicidad y no se avisa.
    duplicidad = next(c for c in payload["validation"]["checks"] if c["key"] == "duplicidad")
    assert duplicidad["status"] == "ok"
    assert [row["code"] for row in duplicidad["detail"]["cuentas"]] == ["3.2"]

    rows = {r["code"]: r for r in client.get(
        f"/api/periods/{period['id']}/balances").json()["rows"]}
    # Los dos importes siguen registrados, cada uno una sola vez.
    assert Decimal(rows["3.2"]["credit"]) == Decimal("90000")
    assert Decimal(rows["3.2.01"]["credit"]) == Decimal("400000")
    assert rows["3.2"]["subcuentas_con_saldo"] == ["3.2.01"]
    assert rows["3.2.01"]["generales_con_saldo"] == ["3.2"]


def test_alcance_incluye_subcuentas_no_duplica_el_saldo(client, sandbox):
    """Con el saldo general incluyendo a las subcuentas, no se suman dos veces."""
    period = period_of(sandbox, 2025)
    general = account(client, "3.2")
    try:
        patched = client.patch(f"/api/accounts/{general['id']}",
                               json={"balance_scope": "incluye_subcuentas"})
        assert patched.status_code == 200, patched.text

        before = client.get(f"/api/analysis/{sandbox['id']}",
                            params={"target": 2025, "base": 2024}).json()
        client.post(f"/api/periods/{period['id']}/accounts", json={"codes": ["3.2"]})
        saved = client.put(f"/api/periods/{period['id']}/balances", json={
            "rows": [{"code": "3.2", "debit": "0", "credit": "400000"}]})
        assert saved.status_code == 200, saved.text
        after = client.get(f"/api/analysis/{sandbox['id']}",
                           params={"target": 2025, "base": 2024}).json()

        # El patrimonio no cambia: la subcuenta ya estaba incluida en el saldo
        # general, de modo que se cuenta una sola vez.
        assert (after["balance"]["totals"]["capital_social"]
                == before["balance"]["totals"]["capital_social"])
        duplicidad = next(c for c in after["validation"]["checks"] if c["key"] == "duplicidad")
        assert duplicidad["status"] == "aviso"
        assert "ya incluye" in duplicidad["message"]
        # El importe no se elimino ni se modifico.
        rows = {r["code"]: r for r in client.get(
            f"/api/periods/{period['id']}/balances").json()["rows"]}
        assert Decimal(rows["3.2.01"]["credit"]) == Decimal("400000")
    finally:
        client.patch(f"/api/accounts/{general['id']}", json={"balance_scope": "propio"})


def test_un_agrupador_puro_no_admite_saldos(client, sandbox):
    period = period_of(sandbox, 2025)
    agrupador = account(client, "2.2")
    assert agrupador["kind"] == "grupo"
    assert agrupador["allows_balance"] is False
    response = client.put(f"/api/periods/{period['id']}/balances",
                          json={"rows": [{"code": "2.2", "debit": "100", "credit": "0"}]})
    assert response.status_code == 422
    assert "no admite saldos" in response.text.lower()


# ------------------------------------------------------------------ seccion 3
def test_los_dos_nombres_viajan_por_api(client):
    cxc = account(client, "1.1.03")
    assert cxc["name"] == "Cuentas por cobrar a clientes"
    assert cxc["secondary_name"] == "Cuentas por cobrar comerciales"
    # Nombres iguales o sin nombre en el Excel: una sola linea.
    bonos = account(client, "2.2.04")
    assert bonos["name"] == "Bonos por pagar"
    assert bonos["secondary_name"] is None
    caja = account(client, "1.1.01.03")
    assert caja["name"] == "Caja y bancos"
    assert caja["secondary_name"] is None


def test_se_busca_por_codigo_nombre_original_y_nombre_de_altamira(client):
    for needle, esperado in (
        ("1.1.01.03", "1.1.01.03"),
        ("Caja y equivalentes", "1.1.01"),
        ("Caja y bancos", "1.1.01.03"),
        ("Cuentas por cobrar comerciales", "1.1.03"),
        ("Equipo de transporte", "1.2.05"),
    ):
        payload = client.get("/api/accounts", params={"query": needle, "limit": 50}).json()
        codes = {a["code"] for a in payload["accounts"]}
        assert esperado in codes, (needle, codes)


def test_los_reportes_traen_el_nombre_de_altamira_como_segunda_linea(client, base_scenario):
    payload = client.get(f"/api/analysis/{base_scenario['id']}",
                         params={"target": 2025, "base": 2024}).json()
    line = next(l for l in payload["balance"]["lines"] if l["account_code"] == "1.1.03")
    assert line["label"] == "Cuentas por cobrar a clientes"
    assert line["secondary_label"] == "Cuentas por cobrar comerciales"
    # Nombres iguales: solo uno.
    bonos = next(l for l in payload["balance"]["lines"] if l["account_code"] == "2.2.04")
    assert bonos["secondary_label"] is None


# ------------------------------------------------------------------ seccion 6
def test_la_sugerencia_usa_el_siguiente_codigo_del_grupo(client):
    raiz = client.get("/api/accounts/suggest", params={"prefix": "6"}).json()
    assert raiz["suggested_code"] == "6.8"
    assert "6.7" not in raiz["codigos_libres"]

    grupo = client.get("/api/accounts/suggest", params={"prefix": "2.1"}).json()
    hijos_pasivo = [a['code'] for a in client.get('/api/accounts', params={
        'query': '2.1.', 'limit': 5000, 'include_inactive': True}).json()['accounts']
        if a['parent_code'] == '2.1']
    ocupados = set(hijos_pasivo) | set(grupo['codigos_reservados'])
    siguiente = max(int(c.rsplit('.', 1)[-1]) for c in ocupados) + 1
    assert grupo['suggested_code'] == f'2.1.{siguiente:02d}'
    assert {'2.1.11', '2.1.12'} <= set(grupo['codigos_reservados'])
    assert not (set(grupo['codigos_libres']) & set(grupo['codigos_reservados']))
    assert "2.1.08" not in grupo["codigos_libres"]

    # 1.1.01 agrupa caja general, caja chica y caja y bancos. La sugerencia es
    # el siguiente al mayor en uso, se calcule cuando se calcule.
    grupo_caja = client.get("/api/accounts/suggest", params={"prefix": "1.1.01"}).json()
    assert grupo_caja["found"] is True
    assert grupo_caja["group_kind"] == "grupo"
    hijos = [a["code"] for a in client.get("/api/accounts", params={
        "query": "1.1.01.", "limit": 100}).json()["accounts"]
        if a["parent_code"] == "1.1.01"]
    mayor = max(int(c.rsplit(".", 1)[-1]) for c in hijos + grupo_caja['codigos_reservados'])
    assert grupo_caja["suggested_code"] == f"1.1.01.{mayor + 1:02d}"
    assert "1.1.01.03" in hijos

    general = client.get("/api/accounts/suggest", params={"prefix": "3.2"}).json()
    assert general["group_allows_children"] is True
    assert general["group_kind"] == "general"
    assert general["suggested_code"] == "3.2.02"


def test_crear_subcuenta_bajo_una_cuenta_general(client, sandbox):
    """Una cuenta general admite subcuentas sin perder su saldo directo."""
    period = period_of(sandbox, 2025)
    parent = account(client, "3.2.01")
    enabled = client.patch(f"/api/accounts/{parent['id']}", json={"allows_children": True})
    assert enabled.status_code == 200, enabled.text
    code = client.get("/api/accounts/suggest",
                      params={"prefix": "3.2.01"}).json()["suggested_code"]
    response = client.post("/api/accounts", json={
        "code": code, "name": "Aporte de prueba",
        "report_bucket": "patrimonio", "cashflow_bucket": "financiamiento",
        "tags": ["capital_adicional"], "add_to_period_id": period["id"],
    })
    assert response.status_code == 201, response.text
    created = response.json()["account"]
    assert created["parent_code"] == "3.2.01"
    # La cuenta general sigue admitiendo su saldo directo.
    assert account(client, "3.2")["allows_balance"] is True

    client.delete(f"/api/periods/{period['id']}/balances/{code}")
    assert client.delete(f"/api/accounts/{created['id']}").json()["accion"] == "eliminada"
    restored = client.patch(f"/api/accounts/{parent['id']}",
                            json={"allows_children": False, "balance_scope": None})
    assert restored.status_code == 200, restored.text


def test_crear_subcuenta_bajo_una_cuenta_especifica_exige_conversion(client):
    """No se convierte una cuenta especifica en general en silencio."""
    rejected = client.post("/api/accounts", json={
        "code": "1.1.03.01", "name": "Subcuenta de clientes",
        "report_bucket": "activo_corriente", "cashflow_bucket": "operacion"})
    assert rejected.status_code == 422
    assert "cuenta especifica" in rejected.text.lower()

    accepted = client.post("/api/accounts", json={
        "code": "1.1.03.01", "name": "Subcuenta de clientes",
        "report_bucket": "activo_corriente", "cashflow_bucket": "operacion",
        "convert_parent_to_general": True})
    assert accepted.status_code == 201, accepted.text
    created = accepted.json()["account"]
    try:
        padre = account(client, "1.1.03")
        assert padre["kind"] == "general"
        assert padre["allows_children"] is True
        # Conserva su saldo directo: el caso lo usa de forma general.
        assert padre["allows_balance"] is True
        assert padre["balance_scope"] == "indeterminado"
    finally:
        client.delete(f"/api/accounts/{created['id']}")
        restore = client.patch(f"/api/accounts/{padre['id']}",
                               json={"allows_children": False, "balance_scope": None})
        assert restore.status_code == 200, restore.text
    restored = account(client, "1.1.03")
    assert restored["kind"] == "especifica"
    # El alcance del saldo se puede volver a vaciar.
    assert restored["balance_scope"] is None


def test_no_se_quita_el_permiso_de_subcuentas_con_subcuentas_vivas(client):
    general = account(client, "3.2")
    response = client.patch(f"/api/accounts/{general['id']}",
                            json={"allows_children": False})
    assert response.status_code == 422
    assert "subcuentas" in response.text.lower()


def test_meta_publica_los_tipos_de_cuenta_y_el_alcance_del_saldo(client):
    meta = client.get("/api/meta").json()
    assert set(meta["account_kinds"]) == {"grupo", "general", "especifica"}
    assert set(meta["balance_scopes"]) == {"propio", "incluye_subcuentas", "indeterminado"}
    assert "cuentas_generales" in meta["politicas"]
    assert "duplicidad" in meta["politicas"]
    for tag in ("sueldos", "fletes", "publicidad", "seguros", "mantenimiento"):
        assert tag in meta["tags"]

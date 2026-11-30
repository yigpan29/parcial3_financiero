"""Pruebas del mapeo de catalogo v3: codificacion, nombres y cuentas generales.

Cubren las secciones 1 a 4, 6 y 7 del encargo de recodificacion:

  * los codigos del mapeo se respetan exactamente y quedan ordenados numerica
    y jerarquicamente por cada segmento;
  * se conservan las 154 cuentas del Excel original y se agregan las nuevas,
    sin generar cuentas adicionales innecesarias;
  * las 50 cuentas de Altamira estan vinculadas una sola vez y sus importes no
    cambiaron de valor, solo de codigo;
  * una cuenta general admite saldo directo y conserva sus subcuentas;
  * los nombres de Altamira son alias de la misma cuenta y no crean registros
    independientes;
  * los resultados financieros del caso son los mismos que antes de migrar.
"""

from __future__ import annotations

import json
from decimal import Decimal

import pytest

from app.engine.dataset import Balance, sort_key
from app.engine.validation import compute_validation, validate_balance_row
from app.seedload import SEED_DIR, build_dataset, migration_plan, seed_accounts

MAPEO = SEED_DIR / "mapeo_catalogo_actualizado_v3.json"

# Nodos mixtos declarados por el mapeo: admiten saldo directo y subcuentas.
CUENTAS_GENERALES = {"2.1.03", "3.2"}

# Cuentas del caso que se registran en una subcuenta especifica en lugar de en
# el nodo mixto: su padre vuelve a ser un agrupador puro.
CUENTAS_ESPECIFICAS_DEL_CASO = {
    5: ("1.1.01", "1.1.01.03", "Caja y bancos"),
    12: ("1.2.11", "1.2.11.05", "Depreciación acumulada"),
    34: ("5.2.01", "5.4.03", "Mano de obra directa"),
}


def mutar(account, **campos):
    """Copia una cuenta del motor cambiando algunos campos (es inmutable)."""
    datos = {f: getattr(account, f) for f in account.__dataclass_fields__}
    datos.update(campos)
    return type(account)(**datos)


@pytest.fixture(scope="module")
def accounts():
    return {account.code: account for account in seed_accounts()}


@pytest.fixture(scope="module")
def data():
    return build_dataset()


@pytest.fixture(scope="module")
def mapeo():
    return json.loads(MAPEO.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ seccion 1
def test_los_codigos_son_exactamente_los_del_mapeo(accounts, mapeo):
    corrected = json.loads((SEED_DIR / 'catalogo_cuentas_corregido.json').read_text(encoding='utf-8'))
    esperados = {entry["codigo"] for entry in corrected["cuentas"]}
    assert set(accounts) == esperados
    assert len(accounts) == len(mapeo["cuentas"]) == 192


def test_no_hay_codigos_duplicados_y_todo_padre_existe(accounts):
    for code, account in accounts.items():
        segments = code.split(".")
        esperado = ".".join(segments[:-1]) if len(segments) > 1 else None
        assert account.parent_code == esperado, code
        if esperado:
            assert esperado in accounts, code


def test_el_catalogo_esta_ordenado_numerica_y_jerarquicamente(accounts):
    codes = [a.code for a in seed_accounts()]
    assert codes == sorted(codes, key=sort_key)
    # El orden alfabetico del texto pondria 6.10 antes de 6.2.
    assert codes.index("6.7") > codes.index("6.6")
    assert codes.index("6.7.01") == codes.index("6.7") + 1
    assert sorted(["6.10", "6.2"], key=sort_key) == ["6.2", "6.10"]


def test_se_conservan_las_cuentas_del_excel_y_los_grupos_pedidos(accounts):
    originales = [a for a in accounts.values() if a.origin == "excel_original"]
    assert len(originales) == 154
    # Grupo 5.4 con el nombre pedido y bonos por pagar en 2.2.04.
    assert accounts["5.4"].name == "Costos industriales"
    assert accounts["2.2.04"].name == "Bonos por pagar"
    assert accounts["2.2.04"].case_number == 4
    # 2.2 es exclusivamente agrupador: no recibe saldos.
    assert accounts["2.2"].is_group is True
    assert accounts["2.2"].allows_balance is False


# ------------------------------------------------------------------ seccion 2
def test_las_cuentas_generales_admiten_saldo_y_subcuentas(accounts):
    for code in CUENTAS_GENERALES:
        account = accounts[code]
        assert account.kind == "general", code
        assert account.allows_balance is True, code
        assert account.allows_children is True, code
        # Tener subcuentas no la vuelve invalida.
        assert any(a.parent_code == code for a in accounts.values()), code


def test_las_cuentas_del_caso_usan_subcuenta_especifica(accounts, data):
    """Caja y bancos, depreciacion acumulada y mano de obra directa."""
    for caso, (padre, codigo, nombre) in CUENTAS_ESPECIFICAS_DEL_CASO.items():
        cuenta = accounts[codigo]
        assert cuenta.case_number == caso, codigo
        assert cuenta.kind == "especifica", codigo
        assert cuenta.name == nombre, codigo
        assert cuenta.parent_code == codigo.rsplit(".", 1)[0], codigo
        # El padre vuelve a ser agrupador puro: sin saldo ni mapeo financiero.
        grupo = accounts[padre]
        assert grupo.kind == "grupo", padre
        assert grupo.allows_balance is False, padre
        assert grupo.case_number is None, padre
        assert grupo.secondary_name is None, padre
        assert grupo.report_bucket is None, padre
        assert not data.has_balance(2025, padre), padre

    assert data.presentation(2025, "1.1.01.03") == Decimal("337750.00")
    assert data.presentation(2025, "1.2.11.05") == Decimal("-2662000.00")
    assert data.presentation(2025, "5.4.03") == Decimal("1415000.00")
    # Cuentas por cobrar comerciales si usa 1.1.03 de forma directa: una cuenta
    # general del caso no obliga a bajar al ultimo nivel.
    assert data.presentation(2025, "1.1.03") == Decimal("1335000.00")


def test_depreciacion_y_amortizacion_acumuladas_son_hermanas(accounts, data):
    """Mapeos independientes: 1.2.11 solo las agrupa."""
    assert accounts["1.2.11.04"].parent_code == "1.2.11"
    assert accounts["1.2.11.05"].parent_code == "1.2.11"
    assert accounts["1.2.11.04"].report_bucket == "otros_activos"
    assert accounts["1.2.11.05"].report_bucket == "activo_fijo"
    assert data.presentation(2025, "1.2.11.05") == Decimal("-2662000.00")
    assert data.presentation(2025, "1.2.11.04") == Decimal("-194000.00")
    assert data.sum_tag(2025, "depreciacion_acumulada") == Decimal("-2662000.00")
    assert data.sum_tag(2025, "amortizacion_acumulada") == Decimal("-194000.00")


def test_tres_tipos_de_cuenta(accounts):
    assert accounts["1.1"].kind == "grupo"
    assert accounts["1.1.01"].kind == "grupo"
    assert accounts["3.2"].kind == "general"
    assert accounts["1.1.03"].kind == "especifica"
    assert accounts["1.1.01.03"].kind == "especifica"
    assert accounts["1.1"].allows_balance is False
    assert accounts["3.2"].allows_balance is True
    assert accounts["3.2"].allows_children is True
    assert accounts["1.1.03"].allows_children is False


def test_el_caso_no_tiene_cuentas_generales_con_saldo(data):
    """Las tres cuentas del caso usan subcuenta: no hay duplicidad posible."""
    assert data.overlaps(2025) == []
    assert data.duplicated_codes(2025) == set()
    check = next(c for c in compute_validation(data, 2025, 2024)["checks"]
                 if c["key"] == "duplicidad")
    assert check["status"] == "ok"


def _con_saldo_general(scope):
    """Dataset con 3.2 (cuenta general) y su subcuenta 3.2.01, ambas con saldo."""
    data = build_dataset()
    data.accounts["3.2"] = mutar(data.accounts["3.2"], balance_scope=scope)
    data.periods[2025].balances["3.2"] = Balance("3.2", credit=Decimal("90000.00"))
    return data


def test_alcance_propio_suma_cada_importe_una_sola_vez():
    """El saldo general no incluye la subcuenta: los dos cuentan, una vez cada uno."""
    data = _con_saldo_general("propio")
    overlaps = data.overlaps(2025)
    assert [row["code"] for row in overlaps] == ["3.2"]
    assert overlaps[0]["scope"] == "propio"
    assert overlaps[0]["saldo_general"] == Decimal("90000.00")
    assert overlaps[0]["saldo_subcuentas"] == Decimal("400000.00")
    assert data.duplicated_codes(2025) == set()
    assert data.sum_tag(2025, "capital_adicional") == Decimal("490000.00")

    check = next(c for c in compute_validation(data, 2025, 2024)["checks"]
                 if c["key"] == "duplicidad")
    assert check["status"] == "ok"


def test_alcance_indeterminado_avisa_y_no_modifica_importes():
    """Sin alcance declarado se avisa y se pide aclaracion, sin tocar importes."""
    data = _con_saldo_general(None)

    assert data.duplicated_codes(2025) == set()
    assert data.presentation(2025, "3.2") == Decimal("90000.00")
    assert data.presentation(2025, "3.2.01") == Decimal("400000.00")

    check = next(c for c in compute_validation(data, 2025, 2024)["checks"]
                 if c["key"] == "duplicidad")
    assert check["status"] == "aviso"
    assert "doble contabilizacion" in check["message"]
    assert "3.2" in check["message"]


def test_alcance_incluye_subcuentas_excluye_los_importes_ya_contenidos():
    """Si el saldo general ya incluye las subcuentas, estas no se suman otra vez."""
    data = _con_saldo_general("incluye_subcuentas")

    assert data.duplicated_codes(2025) == {"3.2.01"}
    # Solo cuenta el saldo general: la subcuenta ya estaba incluida en el.
    assert data.sum_tag(2025, "capital_adicional") == Decimal("90000.00")
    # El importe sigue registrado: no se elimino ni se modifico.
    assert data.periods[2025].balances["3.2.01"].credit == Decimal("400000.00")

    check = next(c for c in compute_validation(data, 2025, 2024)["checks"]
                 if c["key"] == "duplicidad")
    assert check["status"] == "aviso"
    assert "ya incluye" in check["message"]


def test_captura_en_una_cuenta_general_es_valida(accounts):
    general = accounts["3.2"]
    errors, warnings, debit, credit = validate_balance_row(
        general, "0", "90000", input_type="balanza_precierre")
    assert errors == []
    assert warnings == []
    assert debit == Decimal("0")
    assert credit == Decimal("90000")

    # Con subcuentas que tambien tienen saldo nunca se rechaza la captura. Con
    # alcance "propio" no hay duplicidad posible, de modo que tampoco se avisa.
    errors, warnings, _d, _c = validate_balance_row(
        general, "0", "90000", input_type="balanza_precierre",
        descendants_with_balance=["3.2.01"])
    assert errors == []
    assert warnings == []

    # Sin alcance declarado se avisa y se pide aclaracion.
    errors, warnings, _d, _c = validate_balance_row(
        mutar(general, balance_scope=None), "0", "90000", input_type="balanza_precierre",
        descendants_with_balance=["3.2.01"])
    assert errors == []
    assert any("3.2.01" in w["message"] for w in warnings)
    assert any("doble contabilizacion" in w["message"] for w in warnings)

    # La subcuenta avisa de que su cuenta general tambien tiene saldo.
    errors, warnings, _d, _c = validate_balance_row(
        accounts["3.2.01"], "0", "400000", input_type="balanza_precierre",
        ancestors_with_balance=["3.2"])
    assert errors == []
    assert any("3.2" in w["message"] for w in warnings)


def test_captura_en_un_agrupador_se_rechaza(accounts):
    errors, _w, _d, _c = validate_balance_row(
        accounts["2.2"], "100", "0", input_type="balanza_precierre")
    assert errors
    assert "no admite saldos" in errors[0]["message"]


# ------------------------------------------------------------------ seccion 3
def test_nombre_principal_del_excel_y_nombre_de_altamira_debajo(accounts):
    # 1.1.01 es un agrupador del Excel y ya no lleva el nombre del caso: ese
    # nombre pertenece a la subcuenta especifica 1.1.01.03.
    caja = accounts["1.1.01"]
    assert caja.display_name == "Caja y equivalentes de efectivo"
    assert caja.secondary_name is None
    assert accounts["1.1.01.03"].display_name == "Caja y bancos"
    assert accounts["1.1.01.03"].secondary_name is None

    cxc = accounts["1.1.03"]
    assert cxc.display_name == "Cuentas por cobrar a clientes"
    assert cxc.secondary_name == "Cuentas por cobrar comerciales"

    # Nombres iguales: se muestra solo uno.
    assert accounts["2.2.04"].display_name == "Bonos por pagar"
    assert accounts["2.2.04"].secondary_name is None
    assert accounts["5.4.01"].secondary_name is None


def test_el_nombre_original_del_excel_se_mantiene_como_principal(accounts):
    """6.2.01 conserva el nombre del Excel aunque el caso use otro."""
    assert accounts["6.2.01"].display_name == "Publicidad y mercadeo digital"
    assert accounts["6.2.01"].secondary_name == "Publicidad y mercadeo"
    assert accounts["6.2.01"].case_number == 42


def test_un_alias_no_crea_una_cuenta_independiente(accounts):
    por_nombre = {}
    for account in accounts.values():
        por_nombre.setdefault(account.name.strip().lower(), []).append(account.code)
    for account in accounts.values():
        if not account.secondary_name:
            continue
        gemelas = [c for c in por_nombre.get(account.secondary_name.strip().lower(), [])
                   if c != account.code]
        assert not gemelas, (account.code, account.secondary_name, gemelas)


# ------------------------------------------------------------------ seccion 4
def test_las_cuentas_del_caso_estan_vinculadas_una_sola_vez(accounts):
    casos = sorted(a.case_number for a in accounts.values() if a.case_number is not None)
    assert casos == list(range(1, 51))


def test_los_mapeos_confirmados_no_se_vuelven_a_pedir(accounts):
    """El catalogo entrega todas las cuentas mapeadas y sin revision pendiente."""
    pendientes = sorted(a.code for a in accounts.values() if a.needs_review)
    assert pendientes == []
    assert all(a.mapping_confirmed for a in accounts.values())
    # Ninguna cuenta con saldo en el caso queda pendiente de revision.
    data = build_dataset()
    for year in (2023, 2024, 2025):
        for code in data.periods[year].balances:
            assert accounts[code].mapping_confirmed, (year, code)

def test_los_grupos_no_piden_mapeo(accounts):
    for account in accounts.values():
        if account.is_group:
            assert account.mapping_confirmed is True, account.code
            assert account.report_bucket is None, account.code


def test_pasivos_corrientes_sin_saltos_y_con_subcuenta_bancaria(data):
    accounts = data.accounts
    directos = [a.code for a in accounts.values() if a.parent_code == "2.1"]
    assert directos == [f"2.1.{number:02}" for number in range(1, 11)]
    assert accounts["2.1.08"].is_group
    assert accounts["2.1.08.01"].parent_code == "2.1.08"
    assert accounts["2.1.08.01"].case_number == 16
    assert accounts["2.1.09"].case_number == 23
    assert accounts["2.1.10"].case_number == 40
    from app.engine.balance import compute_balance

    for year in (2023, 2024, 2025):
        rows = compute_balance(data, year)["lines"]
        pasivos = [row["account_code"] for row in rows
                   if (row.get("account_code") or "").startswith("2.1.")]
        assert pasivos == sorted(pasivos, key=sort_key)


# ------------------------------------------------------------------ seccion 5
def test_el_plan_de_migracion_no_hace_reemplazos_globales():
    plan = migration_plan()
    migracion = {entry["numero_pdf"]: entry for entry in plan["migracion_altamira"]}
    assert len(migracion) == 50

    anteriores = {e["codigo_anterior"]: c for c, e in migracion.items()}
    nuevos = {e["codigo_nuevo"]: c for c, e in migracion.items()}
    # Codigos reutilizados: el anterior de una cuenta es el nuevo de otra.
    reutilizados = {
        code for code, caso in anteriores.items()
        if code in nuevos and nuevos[code] != caso
    }
    assert reutilizados == {
        "1.1.10", "1.2.12", "1.2.13", "2.1.09", "2.1.10", "6.2.06",
        "6.1.09", "6.1.10", "6.1.11", "6.1.12", "6.1.13",
    }

    base = next(r for r in plan["rondas"] if r["version"] == "002_recodificacion_altamira")
    estructurales = [o for o in base["operaciones"] if o["op"] == "rename_group"]
    assert estructurales == [{
        "op": "rename_group", "from": "1.1.12", "to": "1.1.11",
        "name": "Inventarios industriales", "origin": "extension_altamira",
        "case_number": None,
    }]
    operaciones = [o for o in base["operaciones"] if o["op"] not in ("drop_group", "rename_group")]
    assert len(operaciones) == 27
    assert sum(1 for o in operaciones if o["op"] == "merge") == 7
    assert sum(1 for o in operaciones if o["op"] == "rename") == 19
    assert sum(1 for o in operaciones if o["op"] == "split") == 1
    # Cada operacion identifica la cuenta del caso que mueve.
    for op in operaciones:
        assert op["case_number"] in migracion
        assert migracion[op["case_number"]]["codigo_anterior"] == op["from"]
        assert migracion[op["case_number"]]["codigo_nuevo"] == op["to"]


def test_la_segunda_ronda_mueve_las_tres_cuentas_a_su_subcuenta(accounts):
    """Ronda 003: el padre sobrevive como agrupador y la cuenta nueva recibe
    los importes. Es una separacion, no un renombrado."""
    plan = migration_plan()
    versiones = [r["version"] for r in plan["rondas"]]
    assert versiones == ["002_recodificacion_altamira", "003_cuentas_especificas_altamira",
                         "006_correccion_clasificacion_catalogo"]

    ronda = plan["rondas"][1]
    assert {op["op"] for op in ronda["operaciones"]} == {"split"}
    movimientos = {op["case_number"]: (op["from"], op["to"]) for op in ronda["operaciones"]}
    assert movimientos == {
        caso: (padre, codigo)
        for caso, (padre, codigo, _nombre) in CUENTAS_ESPECIFICAS_DEL_CASO.items()
    }
    # El destino de cada separacion existe en el catalogo y el origen sobrevive.
    for padre, codigo in movimientos.values():
        assert codigo in accounts
        assert padre in accounts
        assert accounts[padre].is_group is True


def test_los_importes_de_altamira_no_cambian_de_valor(accounts):
    """La migracion cambia el codigo, nunca el importe."""
    nuevos = {a.case_number: a.code for a in accounts.values()
              if a.case_number is not None}
    esperados = {
        2023: Decimal("0"), 2024: Decimal("0"), 2025: Decimal("20116250.00"),
    }
    for name, year in (("balances_2023.json", 2023),
                       ("statements_2024.json", 2024),
                       ("trial_balance_2025.json", 2025)):
        block = json.loads((SEED_DIR / name).read_text(encoding="utf-8"))
        total = Decimal("0")
        for row in block["rows"]:
            assert row["code"] == nuevos[row["case_number"]], (name, row["case_number"])
            total += Decimal(row["debit"])
        if esperados[year]:
            assert total == esperados[year], name
    assert len(json.loads(
        (SEED_DIR / "trial_balance_2025.json").read_text(encoding="utf-8"))["rows"]) == 50


def test_la_balanza_2025_sigue_cuadrando(data):
    period = data.periods[2025]
    debit = sum(b.debit for b in period.balances.values())
    credit = sum(b.credit for b in period.balances.values())
    assert len(period.balances) == 50
    assert debit == credit == Decimal("20116250.00")


# ------------------------------------------------------------------ seccion 7
@pytest.mark.parametrize("year,base,esperado", [
    (2024, 2023, {"utilidad_neta": "458250", "activos_totales": "6985250",
                  "flujo_operacion": "734250", "fcl": "227250"}),
    (2025, 2024, {"utilidad_neta": "208500", "activos_totales": "7793750",
                  "flujo_operacion": "194500", "fcl": "-669500"}),
])
def test_los_resultados_financieros_no_cambian_tras_la_recodificacion(
        data, year, base, esperado):
    from app.engine import compute_all

    result = compute_all(data, year, base)
    assert result["income"]["totals"]["utilidad_neta"] == Decimal(esperado["utilidad_neta"])
    assert result["balance"]["totals"]["activos_totales"] == Decimal(esperado["activos_totales"])
    assert result["cashflow"]["totals"]["flujo_operacion"] == Decimal(esperado["flujo_operacion"])
    assert result["cashflow"]["totals"]["fcl"] == Decimal(esperado["fcl"])
    assert result["cashflow"]["checks"]["conciliacion"]["conciliado"] is True
    assert result["balance"]["checks"]["cuadre"]["conciliado"] is True
    assert len(result["ratios"]["ratios"]) == 13
    assert result["validation"]["status"] == "ok"
    assert result["validation"]["provisional"] is False


def test_el_panel_de_validacion_incluye_la_revision_de_duplicidad(data):
    checks = {c["key"] for c in compute_validation(data, 2025, 2024)["checks"]}
    assert "duplicidad" in checks
    assert "agrupadores" not in checks  # no hay saldos sobre agrupadores


@pytest.fixture
def catalog_session():
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.models import Base

    connection = create_engine("sqlite://")
    Base.metadata.create_all(connection)
    with Session(connection) as session:
        session.execute(text("CREATE TABLE schema_migrations (version TEXT PRIMARY KEY)"))
        yield session
    connection.dispose()


def test_actualizar_desde_seeds_conserva_ids_saldos_y_ediciones_posteriores(catalog_session):
    from sqlalchemy import select, text
    from app import models
    from app.recode import realign_catalog
    from app.seedstore import seed_database

    session = catalog_session
    seed_database(session)
    accounts = list(session.scalars(select(models.Account)))
    by_case = {a.case_number: a for a in accounts if a.case_number is not None}
    original_ids = {case: account.id for case, account in by_case.items()}
    # Simula la base anterior a las correcciones, con los mismos ids y saldos.
    legacy_codes = {16: "2.1.09.01", 23: "2.1.10", 40: "2.1.12",
                    21: "6.1.10", 22: "6.1.11", 35: "6.1.12",
                    38: "6.1.13", 43: "6.1.14", 39: "6.10.01"}
    changes = [(by_case[case], code) for case, code in legacy_codes.items()]
    changes += [(a, {"2.1.08": "2.1.09", "6.7": "6.10"}[a.code])
                for a in accounts if a.code in ("2.1.08", "6.7")]
    for account, _code in changes:
        account.code = f"temporal-{account.id}"
    session.flush()
    for account, code in changes:
        account.code = code
    reserve = next(a for a in accounts if a.code == "3.3")
    reserve.mapping_confirmed = False
    reserve.needs_review = True
    session.execute(text("INSERT INTO schema_migrations VALUES ('003_realineacion_catalogo_v3')"))

    keep = models.Account(code="1.1.98", name="Cuenta propia", nature="deudora")
    same_name = models.Account(code="1.1.99", name="Otros activos corrientes del usuario",
                               nature="deudora")
    session.add_all([keep, same_name])
    session.flush()
    period = session.scalar(select(models.Period.id))
    session.add(models.Balance(period_id=period, account_id=keep.id, debit=Decimal("75")))
    session.add(models.Balance(period_id=period, account_id=same_name.id, debit=Decimal("12")))
    session.flush()
    before = [(b.id, b.period_id, b.account_id, b.debit, b.credit)
              for b in session.scalars(select(models.Balance).order_by(models.Balance.id))]
    same_name_id = same_name.id

    assert realign_catalog(session)["accion"] == "aplicada"
    after = [(b.id, b.period_id, b.account_id, b.debit, b.credit)
             for b in session.scalars(select(models.Balance).order_by(models.Balance.id))]
    assert after == before
    assert session.get(models.Account, same_name_id).name == "Otros activos corrientes del usuario"
    assert session.get(models.Account, keep.id).name == "Cuenta propia"
    for row in seed_accounts():
        if row.case_number is not None:
            assert by_case[row.case_number].id == original_ids[row.case_number]
            assert by_case[row.case_number].code == row.code
    assert reserve.mapping_confirmed and not reserve.needs_review
    assert by_case[16].parent_id == session.scalar(
        select(models.Account.id).where(models.Account.code == "2.1.08"))
    audit = session.scalar(select(models.AuditLog).where(
        models.AuditLog.entity_id == str(same_name_id), models.AuditLog.action == "eliminar"))
    assert audit is None
    session.commit()

    by_case[21].alias = "Nombre editado despues de actualizar"
    reserve.note = "Nota descriptiva anterior"
    session.commit()
    assert realign_catalog(session)["accion"] == "sin_cambios"
    assert by_case[21].alias == "Nombre editado despues de actualizar"
    assert reserve.note is None


def test_actualizar_seeds_no_ocupa_el_codigo_de_una_cuenta_personalizada(catalog_session):
    from app import models
    from app.recode import RecodeError, realign_catalog

    session = catalog_session
    source = models.Account(code="6.1.10", name="Amortizacion", nature="deudora",
                            origin="extension_altamira", case_number=21)
    custom = models.Account(code="6.1.09", name="Cuenta propia", nature="deudora")
    session.add_all([source, custom])
    session.flush()
    with pytest.raises(RecodeError, match="codigo esta ocupado"):
        realign_catalog(session)
    assert source.code == "6.1.10"
    assert custom.code == "6.1.09"


@pytest.mark.parametrize("code,bucket,flow,tag", [
    ("6.1.01.01", "gasto_operativo", "utilidad_neta", None),
    ("2.1.01.01", "pasivo_corriente", "operacion", None),
    ("1.1.01.04", "activo_corriente", "conciliacion_caja", "caja"),
    ("2.1.08.02", "pasivo_corriente", "financiamiento", "deuda"),
    ("3.2.01.01", "patrimonio", "financiamiento", "capital_adicional"),
])
def test_crear_solo_con_codigo_y_nombre_clasifica_y_ubica(
        catalog_session, code, bucket, flow, tag):
    from app import store
    from app.schemas import AccountIn
    from app.seedstore import upsert_catalog

    session = catalog_session
    upsert_catalog(session)
    # La entrada real de la API no exige rubro, flujo ni etiquetas.
    payload = AccountIn(code=code, name="Cuenta nueva", convert_parent_to_general=True).model_dump()
    errors, classification = store.validate_new_account(session, payload)
    assert errors == []
    created = store.create_account(session, payload, classification)
    assert created.report_bucket == bucket
    assert created.cashflow_bucket == flow
    assert created.mapping_confirmed
    assert session.get(type(created), created.parent_id).code == code.rsplit(".", 1)[0]
    if tag:
        session.expire(created, ["tags"])
        assert tag in created.tag_list
    assert classification["path"][-1]["code"] == code.rsplit(".", 1)[0]


def test_subcuenta_de_contracuenta_conserva_su_naturaleza(catalog_session):
    from app import store
    from app.schemas import AccountIn
    from app.seedstore import upsert_catalog

    session = catalog_session
    upsert_catalog(session)
    payload = AccountIn(code="1.1.10.01", name="Estimacion adicional",
                        convert_parent_to_general=True).model_dump()
    errors, classification = store.validate_new_account(session, payload)
    assert errors == []
    created = store.create_account(session, payload, classification)
    assert created.nature == "acreedora"
    assert created.is_contra
    assert created.cashflow_bucket == "operacion"


def test_codigo_sin_ceros_identifica_una_cuenta_existente(catalog_session):
    from app import store
    from app.seedstore import upsert_catalog

    session = catalog_session
    upsert_catalog(session)
    classification = store.classify_code(session, "1.1.1.1")
    assert classification["code"] == "1.1.01.01"
    assert classification["exists"]
    errors, _ = store.validate_new_account(session, {"code": "1.1.1.1", "name": "Duplicada"})
    assert any("ya existe" in error["message"] for error in errors)


# --------------------------------------------------------------------------
# Rubro dudoso: el grupo reparte sus cuentas en varios rubros
# --------------------------------------------------------------------------

# (codigo libre, rubros que ya usa el grupo, rubro que elige el usuario, flujo)
GRUPOS_DUDOSOS = [
    ("1.2.14", {"activo_fijo", "otros_activos"}, "otros_activos", "inversion"),
    ("3.4.03", {"patrimonio", "cierre_patrimonio"}, "patrimonio", "financiamiento"),
    ("4.3.05", {"ingreso_operativo", "ingreso_no_operativo"}, "ingreso_no_operativo",
     "utilidad_neta"),
    ("4.4.03", {"ingreso_operativo", "contra_ingreso"}, "contra_ingreso", "utilidad_neta"),
    ("6.4.05", {"gasto_operativo", "gasto_no_operativo", "isr"}, "isr", "utilidad_neta"),
]


@pytest.mark.parametrize("code,usados,elegido,flujo", GRUPOS_DUDOSOS)
def test_grupo_con_varios_rubros_pide_elegir_el_rubro(
        catalog_session, code, usados, elegido, flujo):
    from app import store
    from app.seedstore import upsert_catalog

    session = catalog_session
    upsert_catalog(session)
    classification = store.classify_code(session, code)
    assert not classification["exists"], code
    assert classification["bucket_ambiguous"] is True
    assert classification["bucket_source"] == "ambiguo"
    # No se adivina: ni rubro ni flujo propuestos hasta que el usuario elija.
    assert classification["report_bucket"] is None
    assert classification["cashflow_bucket"] is None
    assert set(classification["bucket_options"]) == usados
    # Los rubros del grupo se ofrecen primero y todos son validos para la raiz.
    choices = classification["bucket_choices"]
    assert set(choices[:len(usados)]) == usados
    assert elegido in choices
    assert all(b in store.BUCKET_ROOTS[code[0]] for b in choices)

    # Sin elegir rubro la cuenta no se crea, y el error trae las opciones.
    errors, _ = store.validate_new_account(session, {"code": code, "name": "Cuenta nueva"})
    error = next(e for e in errors if e["field"] == "report_bucket")
    assert "mas de un rubro" in error["message"]
    assert error["options"] == choices


@pytest.mark.parametrize("code,usados,elegido,flujo", GRUPOS_DUDOSOS)
def test_rubro_elegido_en_grupo_dudoso_se_guarda_y_queda_confirmado(
        catalog_session, code, usados, elegido, flujo):
    from app import models, store
    from app.schemas import AccountIn
    from app.seedstore import upsert_catalog

    session = catalog_session
    upsert_catalog(session)
    # El alta actual exige cuatro segmentos. Prepara una cuenta principal
    # de tres niveles cuya familia reparte los rubros de este escenario.
    ancestor = store.accounts_by_code(session)[code.rsplit(".", 1)[0]]
    nature = "deudora" if code[0] in "156" else "acreedora"
    parent = models.Account(code=code, name="Grupo mixto de prueba", parent_id=ancestor.id,
                            is_group=True, allows_children=True, nature=nature)
    session.add(parent)
    session.flush()
    for index, bucket in enumerate(sorted(usados), 1):
        session.add(models.Account(code=f"{code}.{index:02}", name=f"Detalle {index}",
                                   parent_id=parent.id, nature=nature, report_bucket=bucket))
    session.flush()
    code += f".{len(usados) + 1:02}"
    payload = AccountIn(code=code, name="Cuenta nueva", report_bucket=elegido,
                        cashflow_bucket=flujo, classification_reviewed=True).model_dump()
    errors, classification = store.validate_new_account(session, payload)
    assert errors == []
    created = store.create_account(session, payload, classification)
    assert created.report_bucket == elegido
    assert created.cashflow_bucket == flujo
    assert created.mapping_confirmed


def test_rubro_elegido_en_grupo_dudoso_debe_ser_compatible_con_la_raiz(catalog_session):
    from app import store
    from app.seedstore import upsert_catalog

    session = catalog_session
    upsert_catalog(session)
    errors, _ = store.validate_new_account(
        session, {"code": "1.2.14", "name": "Cuenta nueva", "report_bucket": "pasivo_corriente"})
    assert any("no es compatible" in e["message"] for e in errors)


@pytest.mark.parametrize("code", ["6.1.14", "2.1.11", "1.1.01.04", "2.1.08.02", "3.2.02"])
def test_grupo_con_un_solo_rubro_se_clasifica_sin_preguntar(catalog_session, code):
    from app import store
    from app.seedstore import upsert_catalog

    session = catalog_session
    upsert_catalog(session)
    classification = store.classify_code(session, code)
    assert classification["bucket_ambiguous"] is False
    assert classification["bucket_choices"] == []
    assert classification["report_bucket"] is not None
    assert classification["bucket_source"] in ("herencia", "hermanos")

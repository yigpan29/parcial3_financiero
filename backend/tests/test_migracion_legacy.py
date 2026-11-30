"""Regresiones PostgreSQL enfocadas de ronda002, con identidades de ab67701.

Cada caso usa un schema temporal propio dentro del PostgreSQL de pruebas.
La fixture es un subconjunto exacto del catalogo/balanza historicos; el upgrade
completo se verifica ademas con el inicializador original en el repro externo.
"""
from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import uuid

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app import models
from app.db import database_url, engine
from app.initdb import BOOTSTRAP
from app.recode import CODE_FORMAT_CONSTRAINT, REALIGN_VERSION, RecodeError, _apply_round, recode, realign_catalog
from app.seedload import migration_plan
from app.seedstore import _apply_seed_fields, seed_database


FIXTURE = Path(__file__).parent / 'fixtures' / 'legacy_ab67701_inventarios.json'
GROUP_ID = 157
CHILDREN = {30: (158, '1.1.11.01'), 31: (159, '1.1.11.02'), 32: (160, '1.1.11.03')}
CUSTOM_ID = 901


def _postgres_available():
    try:
        if engine().dialect.name != 'postgresql':
            return False
        with engine().connect():
            return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _postgres_available(), reason='Requiere PostgreSQL aislado de pruebas')


@pytest.fixture
def isolated_db():
    schema = 'migration_legacy_' + uuid.uuid4().hex
    with engine().begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    db = create_engine(database_url(), connect_args={'options': f'-csearch_path={schema}'})
    try:
        models.Base.metadata.create_all(db)
        with db.begin() as connection:
            connection.execute(text(BOOTSTRAP))
            connection.execute(text(CODE_FORMAT_CONSTRAINT))
        yield db
    finally:
        db.dispose()
        with engine().begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))


def snapshot(db):
    """Filas completas, incluyendo auditoria, markers y restricciones reales."""
    with db.connect() as connection:
        result = {table.name: list(connection.scalars(text(
            f'SELECT to_jsonb(t)::text FROM "{table.name}" t ORDER BY to_jsonb(t)::text')))
            for table in models.Base.metadata.sorted_tables}
        result['schema_migrations'] = list(connection.scalars(text(
            'SELECT to_jsonb(t)::text FROM schema_migrations t ORDER BY version')))
        result['constraints'] = list(connection.execute(text(
            "SELECT conname,pg_get_constraintdef(oid) FROM pg_constraint "
            "WHERE conrelid='accounts'::regclass ORDER BY conname")))
    return result


def history(session):
    return {
        'balances': list(session.execute(select(models.Balance.id, models.Balance.account_id,
            models.Balance.period_id, models.Balance.debit, models.Balance.credit).order_by(models.Balance.id))),
        'movements': list(session.execute(select(models.CashflowMovement.id, models.CashflowMovement.account_id,
            models.CashflowMovement.period_id, models.CashflowMovement.amount, models.CashflowMovement.note)
            .order_by(models.CashflowMovement.id))),
    }


@pytest.fixture
def legacy_db(isolated_db):
    payload = json.loads(FIXTURE.read_text(encoding='utf-8'))
    assert payload['source_commit'] == 'ab67701ceab6b6aac04e9eabba4920f47132edda'
    ids = {'1': 1, '1.1': 2, '1.1.11': 156, '1.1.12': GROUP_ID,
           '1.1.12.01': 158, '1.1.12.02': 159, '1.1.12.03': 160, '1.1.13': 161}
    with Session(isolated_db) as session:
        accounts = {}
        for row in payload['accounts']:
            account = models.Account(id=ids[row['code']], code=row['code'])
            _apply_seed_fields(account, row)
            accounts[row['code']] = account
            session.add(account)
        session.flush()
        for row in payload['accounts']:
            account = accounts[row['code']]
            account.parent_id = ids[row['parent_code']] if row['parent_code'] else None
            session.add_all(models.AccountTag(account_id=account.id, tag=tag) for tag in row.get('tags', []))
        custom_group = models.Account(id=900, code='1.1.99', name='Grupo del usuario', parent_id=2,
            is_group=True, allows_children=True, nature='deudora', origin='personalizada', mapping_confirmed=True)
        session.add(custom_group)
        session.flush()
        custom = models.Account(id=CUSTOM_ID, code='1.1.99.01', name='Cuenta del usuario', alias='Alias historico',
            parent_id=900, is_group=False, allows_children=False, nature='deudora', origin='personalizada',
            report_bucket='activo_corriente', cashflow_bucket='inversion', mapping_confirmed=True,
            note='Conservar nota y cuenta personalizadas')
        session.add(custom)
        session.add(models.AccountTag(account_id=CUSTOM_ID, tag='valores_negociables'))
        session.add(models.Scenario(id=10, name='Caso historico', is_base=True))
        session.flush()
        session.add(models.Period(id=20, scenario_id=10, year=2025, input_type='balanza_precierre'))
        session.flush()
        for number, row in enumerate(payload['balances'], start=1000):
            session.add(models.Balance(id=number, account_id=ids[row['code']], period_id=20,
                debit=Decimal(row['debit']), credit=Decimal(row['credit'])))
        session.add(models.Balance(id=1100, account_id=CUSTOM_ID, period_id=20, debit=Decimal('88.88'), credit=0))
        session.add_all([
            models.CashflowMovement(id=2000, account_id=161, period_id=20, section='inversion',
                movement_type='compra', amount=Decimal('-17.25'), note='Movimiento historico de valores'),
            models.CashflowMovement(id=2001, account_id=CUSTOM_ID, period_id=20, section='inversion',
                movement_type='compra', amount=Decimal('-12.34'), note='Movimiento del usuario'),
        ])
        models.record_audit(session, 'accounts', CUSTOM_ID, 'crear', new_value=custom.code, context='Historial previo')
        # IDs originales fijos: adelanta las secuencias para las cuentas que
        # las fases siguientes creen desde el seed actual.
        session.flush()
        for name in ('accounts', 'balances', 'cashflow_movements', 'scenarios', 'periods'):
            session.execute(text(f"SELECT setval(pg_get_serial_sequence('{name}', 'id'), (SELECT max(id) FROM {name}), true)"))
        session.commit()
    return isolated_db


def test_upgrade_legacy_conserva_identidades_hijos_historial_y_custom(legacy_db):
    with Session(legacy_db) as session:
        before_history = history(session)
        original_audit = list(session.execute(select(models.AuditLog.id, models.AuditLog.entity_id,
            models.AuditLog.action, models.AuditLog.context).order_by(models.AuditLog.id)))
        custom_before = session.scalar(text('SELECT to_jsonb(a)::text FROM accounts a WHERE id=:id'), {'id': CUSTOM_ID})
        report = recode(session)
        realign_catalog(session)
        session.commit()
        assert report['accion'] == 'aplicada'
        assert [r['accion'] for r in report['rondas']] == ['aplicada', 'aplicada', 'aplicada']
        assert sum(op['op'] == 'rename_group' for op in report['rename']) == 1
        assert session.get(models.Account, GROUP_ID).code == '1.1.11'
        assert session.get(models.Account, GROUP_ID).parent_id == 2
        assert session.get(models.Account, 161).code == '1.1.12'
        assert session.get(models.Account, 161).case_number == 49
        assert session.get(models.Account, 156).code == '1.1.10'
        for case, (account_id, code) in CHILDREN.items():
            child = session.get(models.Account, account_id)
            assert (child.code, child.case_number, child.parent_id) == (code, case, GROUP_ID)
        assert history(session) == before_history
        assert session.scalar(text('SELECT to_jsonb(a)::text FROM accounts a WHERE id=:id'), {'id': CUSTOM_ID}) == custom_before
        assert list(session.execute(select(models.AuditLog.id, models.AuditLog.entity_id,
            models.AuditLog.action, models.AuditLog.context).where(models.AuditLog.id == original_audit[0].id))) == original_audit
        group_audit = session.scalars(select(models.AuditLog).where(models.AuditLog.entity_id == str(GROUP_ID),
            models.AuditLog.action == 'recodificar', models.AuditLog.field == 'code')).all()
        assert len(group_audit) == 1
        assert (group_audit[0].old_value, group_audit[0].new_value) == ('1.1.12', '1.1.11')
        assert set(session.scalars(text('SELECT version FROM schema_migrations'))) == {
            '002_recodificacion_altamira', '003_cuentas_especificas_altamira',
            '006_correccion_clasificacion_catalogo', REALIGN_VERSION}
    stable = snapshot(legacy_db)
    with Session(legacy_db) as session:
        assert recode(session)['accion'] == 'sin_cambios'
        assert realign_catalog(session)['accion'] == 'sin_cambios'
        session.commit()
    assert snapshot(legacy_db) == stable


@pytest.mark.parametrize(('field', 'value'), [
    ('name', 'Grupo distinto'), ('origin', 'personalizada'), ('is_group', False), ('case_number', 999),
])
def test_grupo_con_identidad_distinta_aborta_sin_cambiar_datos(legacy_db, field, value):
    with Session(legacy_db) as session:
        setattr(session.get(models.Account, GROUP_ID), field, value)
        session.commit()
    before = snapshot(legacy_db)
    with Session(legacy_db) as session:
        with pytest.raises(RecodeError, match='1.1.12'):
            recode(session)
        session.rollback()
    assert snapshot(legacy_db) == before


@pytest.mark.parametrize('authentic_destination', [False, True])
def test_destino_ocupado_no_migrante_no_se_sobrescribe(legacy_db, authentic_destination):
    with Session(legacy_db) as session:
        destination = session.get(models.Account, 156)
        destination.name = 'Inventarios industriales' if authentic_destination else 'Grupo del usuario en destino'
        destination.origin = 'extension_altamira' if authentic_destination else 'personalizada'
        destination.is_group = destination.allows_children = True
        destination.case_number = None
        session.commit()
    before = snapshot(legacy_db)
    with Session(legacy_db) as session:
        with pytest.raises(RecodeError, match='ocupado'):
            recode(session)
        session.rollback()
    assert snapshot(legacy_db) == before


def test_hijo_personalizado_sin_traslado_aborta_y_conserva_su_saldo(legacy_db):
    with Session(legacy_db) as session:
        session.add(models.Account(id=950, code='1.1.12.99', name='Subcuenta creada por el usuario',
            parent_id=GROUP_ID, origin='personalizada', is_group=False, allows_children=False,
            nature='deudora', report_bucket='activo_corriente', cashflow_bucket='operacion'))
        session.flush()
        session.add(models.Balance(id=1200, account_id=950, period_id=20, debit=Decimal('432.10'), credit=0))
        session.commit()
    before = snapshot(legacy_db)
    with Session(legacy_db) as session:
        with pytest.raises(RecodeError, match=r'1\.1\.12\.99'):
            recode(session)
        session.rollback()
    assert snapshot(legacy_db) == before


def test_estado_final_sin_markers_reconoce_grupo_ya_renumerado(isolated_db):
    # Aisla la propiedad del opcode nuevo: no se simula eliminar markers de
    # otras rondas cuyas fusiones/separaciones tienen sus propias identidades.
    with Session(isolated_db) as session:
        seed_database(session)
        session.commit()
        before = snapshot(isolated_db)
        group_op = next(op for op in migration_plan()['rondas'][0]['operaciones'] if op['op'] == 'rename_group')
        round_ = {'version': 'test_grupo_ya_en_destino', 'operaciones': [group_op]}
        report = _apply_round(session, round_)
        session.commit()
        assert report['accion'] == 'aplicada'
        assert report['rename'] == []
        assert any(op['op'] == 'rename_group' for op in report['omitidas'])
        after = snapshot(isolated_db)
        assert set(session.scalars(text('SELECT version FROM schema_migrations'))) == {round_['version']}
        assert {key: value for key, value in after.items() if key != 'schema_migrations'} == {
            key: value for key, value in before.items() if key != 'schema_migrations'}
        assert _apply_round(session, round_)['accion'] == 'sin_cambios'
        session.commit()
    assert snapshot(isolated_db) == after


def test_base_vacia_carga_final_e_idempotencia_sin_colision(isolated_db):
    with Session(isolated_db) as session:
        assert recode(session)['accion'] == 'no_aplica'
        realign_catalog(session)
        seed_database(session)
        session.commit()
        assert len(session.scalars(select(models.Account)).all()) == 192
        assert len(session.scalars(select(models.Balance)).all()) == 128
    before = snapshot(isolated_db)
    with Session(isolated_db) as session:
        assert recode(session)['accion'] == 'sin_cambios'
        assert realign_catalog(session)['accion'] == 'sin_cambios'
        assert seed_database(session)['accion'] == 'sin_cambios'
        session.commit()
    assert snapshot(isolated_db) == before


def test_rondas_marcadas_no_revalidan_ni_reescriben_el_grupo(legacy_db):
    with Session(legacy_db) as session:
        session.get(models.Account, GROUP_ID).name = 'Nombre editado tras migrar'
        for round_ in migration_plan()['rondas']:
            session.execute(text('INSERT INTO schema_migrations(version) VALUES (:v)'), {'v': round_['version']})
        session.commit()
    before = snapshot(legacy_db)
    with Session(legacy_db) as session:
        assert recode(session)['accion'] == 'sin_cambios'
        session.commit()
    assert snapshot(legacy_db) == before


def test_drop_omitido_no_reutiliza_la_cuenta_dividendos_del_rename(isolated_db):
    """2.1.09 historico es caso15; el drop homonimo no debe tocar esa identidad."""
    payload = json.loads(FIXTURE.read_text(encoding='utf-8'))
    ids = {'2': 46, '2.1': 47, '2.1.09': 168, '2.1.11': 170}
    with Session(isolated_db) as session:
        for row in payload['dividend_accounts']:
            account = models.Account(id=ids[row['code']], code=row['code'])
            _apply_seed_fields(account, row)
            account.parent_id = ids[row['parent_code']] if row['parent_code'] else None
            session.add(account)
        session.add(models.Scenario(id=10, name='Dividendos historicos', is_base=True))
        session.flush()
        for number, row in enumerate(payload['dividend_balances'], start=20):
            session.add(models.Period(id=number, scenario_id=10, year=row['year'], input_type='balance_cerrado'))
            session.flush()
            session.add(models.Balance(account_id=168, period_id=number,
                debit=Decimal(row['debit']), credit=Decimal(row['credit'])))
        session.flush()
        session.execute(text("SELECT setval(pg_get_serial_sequence('accounts','id'),170,true)"))
        session.commit()
        before_history = history(session)
        assert len(before_history['balances']) == 3
        report = recode(session)
        realign_catalog(session)
        session.commit()
        dividend = session.get(models.Account, 168)
        assert (dividend.code, dividend.case_number, dividend.active) == ('2.1.02.03', 15, True)
        assert dividend.parent.code == '2.1.02'
        assert session.get(models.Account, 170).code == '2.1.09'
        assert session.get(models.Account, 170).case_number == 23
        assert history(session) == before_history
        assert any(op['op'] == 'drop_group' and op['code'] == '2.1.09'
                   for op in report['rondas'][0]['omitidas'])
        assert '2.1.09' not in report['drop_group']

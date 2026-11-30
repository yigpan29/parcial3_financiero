"""Seeds corregidos e identidad de cuentas sin numero del caso Altamira."""

import importlib.util
import json
from decimal import Decimal
from pathlib import Path
import shutil

import pytest
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.orm import Session

from app import models
from app.engine.account_rules import validate_account_mapping
from app.recode import RecodeError, _apply_round, recode, realign_catalog
from app.seedload import SEED_DIR, migration_plan, seed_payload
from app.seedstore import seed_database


def test_seeds_reproducen_todas_las_clasificaciones_corregidas():
    corrected = json.loads((SEED_DIR / 'catalogo_cuentas_corregido.json').read_text(encoding='utf-8'))
    payload = seed_payload()
    rows = {a['code']: a for key in ('catalog_original', 'catalog_altamira') for a in payload[key]['accounts']}
    assert set(rows) == {a['codigo'] for a in corrected['cuentas']}
    fields = {'name': 'nombre', 'parent_code': 'codigo_padre', 'report_bucket': 'rubro',
              'cashflow_bucket': 'flujo', 'nature': 'naturaleza', 'needs_review': 'requiere_revision',
              'mapping_confirmed': 'mapeo_confirmado', 'balance_scope': 'alcance_saldo'}
    for expected in corrected['cuentas']:
        row = rows[expected['codigo']]
        for field, source in fields.items():
            assert row[field] == expected.get(source), (row['code'], field)
        assert row['tags'] == sorted(expected.get('etiquetas') or [])
        assert not validate_account_mapping(row['code'], row)
    assert len(rows) == 192
    assert sorted(row['case_number'] for row in rows.values() if row['case_number'] is not None) == list(range(1, 51))


def test_generador_repetible_conserva_procedencia_importes_y_rondas(tmp_path):
    spec = importlib.util.spec_from_file_location('corrected_seed_generator', SEED_DIR / 'apply_catalogo_corregido.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for path in SEED_DIR.glob('*.json'):
        shutil.copyfile(path, tmp_path / path.name)
    module.SEED_DIR = tmp_path
    for field in ('DEFAULT_CATALOGO', 'MAPEO', 'PLAN', 'CATALOG_ORIGINAL', 'CATALOG_ALTAMIRA'):
        setattr(module, field, tmp_path / getattr(module, field).name)
    files = ['catalog_original.json', 'catalog_altamira.json', 'migracion_altamira.json', *module.BALANCE_FILES]
    before = {name: (tmp_path / name).read_bytes() for name in files}
    assert module.main(['generator']) == 0
    first = {name: (tmp_path / name).read_bytes() for name in files}
    assert module.main(['generator']) == 0
    assert first == {name: (tmp_path / name).read_bytes() for name in files}
    assert first == before


@pytest.fixture
def legacy_session():
    db = create_engine('sqlite://')
    models.Base.metadata.create_all(db)
    # Solo emula los dos ALTER de restricciones, no la logica de la migracion.
    # Las pruebas PostgreSQL siguen siendo necesarias para las restricciones reales.
    def ignore_postgres_alter(_connection, _cursor, statement, parameters, _context, _many):
        return ('SELECT 1', ()) if statement.lstrip().startswith('ALTER TABLE accounts ') else (statement, parameters)
    event.listen(db, 'before_cursor_execute', ignore_postgres_alter, retval=True)
    with Session(db, expire_on_commit=False) as session:
        seed_database(session)
        session.execute(text('CREATE TABLE schema_migrations (version TEXT PRIMARY KEY)'))
        for version in ('002_recodificacion_altamira', '003_cuentas_especificas_altamira', '005_clasificaciones_confirmadas'):
            session.execute(text('INSERT INTO schema_migrations VALUES (:version)'), {'version': version})
        account = session.scalar(select(models.Account).where(models.Account.code == '2.1.03.02'))
        account.code = '2.1.04.04'
        account.parent_id = session.scalar(select(models.Account.id).where(models.Account.code == '2.1.04'))
        period = session.scalar(select(models.Period.id).where(models.Period.year == 2025))
        session.add(models.Balance(account_id=account.id, period_id=period, credit=Decimal('83.17')))
        session.add(models.CashflowMovement(account_id=account.id, period_id=period, section='operacion',
                                           movement_type='pago', amount=Decimal('-12.34'), note='Conservar evento'))
        session.commit()
        yield session, account.id
    db.dispose()


def test_actualizacion_conserva_id_saldos_movimientos_y_ediciones_posteriores(legacy_session):
    session, identity = legacy_session
    before = [(b.id, b.account_id, b.debit, b.credit) for b in session.scalars(select(models.Balance))]
    events = [(m.id, m.account_id, m.amount, m.note) for m in session.scalars(select(models.CashflowMovement))]
    assert recode(session)['rondas'][-1]['accion'] == 'aplicada'
    assert realign_catalog(session)['accion'] == 'aplicada'
    session.commit()
    session.expire_all()
    account = session.get(models.Account, identity)
    assert account.code == '2.1.03.02'
    assert account.parent.code == '2.1.03'
    assert [(b.id, b.account_id, b.debit, b.credit) for b in session.scalars(select(models.Balance))] == before
    assert [(m.id, m.account_id, m.amount, m.note) for m in session.scalars(select(models.CashflowMovement))] == events
    account.alias = 'Alias posterior del usuario'
    account.mapping_confirmed = False
    session.commit()
    assert recode(session)['accion'] == 'sin_cambios'
    assert realign_catalog(session)['accion'] == 'sin_cambios'
    assert account.alias == 'Alias posterior del usuario'
    assert not account.mapping_confirmed


def test_ronda_anterior_no_crea_el_destino_antes_de_renumerar(legacy_session):
    session, identity = legacy_session
    _apply_round(session, {'version': '004_intermedia_de_prueba', 'operaciones': []})
    assert session.scalar(select(models.Account).where(models.Account.code == '2.1.03.02')) is None
    assert session.get(models.Account, identity).code == '2.1.04.04'
    recode(session)
    assert session.get(models.Account, identity).code == '2.1.03.02'


def test_null_no_demuestra_identidad_para_mover_otra_cuenta(legacy_session):
    session, identity = legacy_session
    account = session.get(models.Account, identity)
    account.name = 'Otro concepto distinto'
    session.commit()
    with pytest.raises(RecodeError, match='identidad'):
        _apply_round(session, migration_plan()['rondas'][-1])
    assert account.code == '2.1.04.04'


def test_destino_ocupado_revierte_el_traslado_sin_borrar_cuentas(legacy_session):
    session, identity = legacy_session
    occupied = models.Account(code='2.1.03.02', name='Cuenta propia', nature='acreedora', origin='personalizada')
    session.add(occupied)
    session.commit()
    occupied_id = occupied.id
    with pytest.raises(RecodeError, match='ocupado'):
        recode(session)
    session.rollback()
    assert session.get(models.Account, identity).code == '2.1.04.04'
    assert session.get(models.Account, occupied_id).name == 'Cuenta propia'

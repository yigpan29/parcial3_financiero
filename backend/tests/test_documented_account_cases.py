"""Reproduce las entradas y expectativas vigentes del Markdown."""

import importlib.util
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy.orm import Session


@pytest.fixture(scope='module')
def documented():
    path = Path(__file__).resolve().parents[2] / 'scripts/verify_documented_accounts.py'
    spec = importlib.util.spec_from_file_location('documented_account_runner', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = module.DOCUMENT.read_text(encoding='utf-8')
    with module.IsolatedAPI() as api:
        forms = module.compare_forms(source, api)
        previews = module.compare_previews(source, api)
        with Session(api.connection) as session:
            tables = module.compare_tables(source, session)
    return {'forms': forms, 'previews': previews, 'tables': tables,
            'financial': module.compare_financial(source)}


def test_los_45_casos_literales_pasan_por_http_y_no_crean_cuentas_invalidas(documented):
    cases = documented['forms']
    assert len(cases) == 45
    assert {c['id'] for c in cases if c['accepted']} == {
        'P01', 'P02', 'P04', 'P05', 'P24', 'P31', 'P32', 'P33', 'P35'}
    assert all(case['http_status'] in (201, 422) for case in cases)
    assert all(not case['differences'] for case in cases)
    for case in cases:
        if case['accepted']:
            assert case['stored']['code'] == case['account']['code']
            assert case['stored']['tags'] == case['account']['tags']
        else:
            assert case['errors'], case['id']
    # P35: el padre condicional ya no queda pendiente, asi que la subcuenta
    # hereda el flujo del padre en lugar de pedirlo.
    inherited_parent = next(c for c in cases if c['id'] == 'P35')
    assert inherited_parent['accepted'] and not inherited_parent['errors']
    assert inherited_parent['stored']['mapping_confirmed']
    assert not inherited_parent['stored']['needs_review']
    # P31 evidencia el limite del sistema: el nombre no determina la ubicacion.
    wrong_name = next(c for c in cases if c['id'] == 'P31')
    assert wrong_name['account']['tags'] == ['inventario']


def test_las_matrices_no_confunden_formato_y_coherencia_financiera(documented):
    tables = documented['tables']
    assert len(tables['MX']) == 112
    assert sum(c['accepted'] for c in tables['MX']) == 31
    assert all(c['matches'] for c in tables['MX'])
    matrix = {c['id']: c for c in tables['MX']}
    assert matrix['MX001']['accepted']  # Activo operativo.
    assert matrix['MX010']['accepted']  # Activo fijo de inversion.
    assert not matrix['MX003']['accepted']  # Activo corriente en financiamiento.
    assert matrix['MX004']['accepted'] and matrix['MX004']['payload']['tags'] == ['caja']
    assert matrix['MX072']['accepted'] and matrix['MX072']['resolved']['is_contra']
    assert {c['id'] for c in tables['L'] if c['accepted']} == {'L1', 'L5'}
    assert len(tables['T']) == 88
    assert sum(c['accepted'] for c in tables['T']) == 23
    assert all(c['matches'] for c in tables['T'])
    tags = {c['id']: c for c in tables['T']}
    assert not tags['T01A']['accepted']  # Caja bajo gasto administrativo.
    assert tags['T30A']['accepted'] and not tags['T30B']['accepted']
    assert tags['T32A']['accepted'] and not tags['T32B']['accepted']
    assert not any(c['accepted'] for c in tables['E'])
    errors = {c['id']: {e['field'] for e in c['errors']} for c in tables['E']}
    assert 'nature' in errors['E09']
    assert 'balance_scope' in errors['E10']
    assert 'cashflow_bucket' in errors['E11']
    assert 'tags' in errors['E12']
    assert 'is_contra' in errors['E13']
    assert 'is_group' in errors['E14']


def test_las_192_propuestas_respetan_el_limite_de_niveles(documented):
    assert len(documented['previews']) == 192
    for case in documented['previews']:
        assert not case['differences']
        if len(case['code'].split('.')) > 4:
            assert case['actual'] is None and case['errors']
        else:
            assert case['actual'] is not None and not case['errors']
            assert case['actual']['parent_code'] == case['parent']


def test_los_21_casos_financieros_concilian_o_rechazan_la_ficha_defectuosa(documented):
    cases = documented['financial']
    assert len(cases) == 21
    for case in cases:
        assert case['balanced']
        assert case['matches']
        if case['id'] in ('F18', 'F19'):
            assert case['mapping_errors'], case['id']
        else:
            assert not case['mapping_errors'], case['id']
            assert case['actual'][-1] == 0, case['id']
        if case['id'] == 'F20':
            assert case['actual'] == [Decimal(0), Decimal(0), Decimal(0), Decimal(200), Decimal(0)]
        else:
            assert case['actual'] == case['expected'], case['id']

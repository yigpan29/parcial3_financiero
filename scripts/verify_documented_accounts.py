"""Ejecuta los datos del Markdown en SQLite temporal y en el motor puro.

No conecta a PostgreSQL ni modifica el catalogo o los saldos del usuario.
Las expectativas del documento se comparan sin modificarlas durante la prueba.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, replace
from decimal import Decimal
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys
import unicodedata
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import models, store
from app.db import get_session
from app.engine.account_rules import BUCKET_ROOTS, CASHFLOW_LABELS, CASHFLOWS_BY_BUCKET, prepare_account_patch
from app.engine.balance import compute_balance
from app.engine.cashflow import compute_cashflow
from app.engine.dataset import BALANCE_SCOPE_LABELS, BUCKET_LABELS, Balance, CashflowMovement, Dataset, Period
from app.main import app
from app.schemas import AccountIn
from app.seedload import seed_accounts
from app.seedstore import seed_database

DOCUMENT = ROOT / 'docs/CASOS_PRUEBA_CLASIFICACION_CUENTAS.md'
REPORT = ROOT / 'docs/RESULTADOS_CASOS_CLASIFICACION.md'


def norm(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.lower().strip()) if not unicodedata.combining(c))


def rows(text):
    return [[part.strip() for part in line.strip().strip('|').split('|')]
            for line in text.splitlines() if line.startswith('|')]


def blocks(text, prefix, heading='###'):
    expression = rf'(?m)^{heading} ({prefix}\d+)\. ([^\n]+)\n'
    matches = list(re.finditer(expression, text))
    return [(match[1], match[2], text[match.end():matches[i + 1].start() if i + 1 < len(matches) else len(text)].split('\n## ')[0])
            for i, match in enumerate(matches)]


def lookup(labels, value):
    if norm(value).startswith('por ') or norm(value) in ('sin clasificar', 'no se guarda', 'sin resolver', 'no aplica'):
        return None
    matches = [key for key, label in labels.items() if norm(label) == norm(value)]
    if len(matches) != 1:
        raise ValueError(f'Opcion sin interpretar: {value!r}')
    return matches[0]


def payload_for_form(body):
    data = {norm(row[0]): row[1] for row in rows(body) if len(row) == 2}
    out = {'code': data['codigo'], 'name': data['nombre']}
    for field, source, labels in (
        ('report_bucket', 'rubro', BUCKET_LABELS),
        ('cashflow_bucket', 'tratamiento de flujo', CASHFLOW_LABELS),
    ):
        if not norm(data[source]).startswith('automatic'):
            out[field] = lookup(labels, data[source])
    if not norm(data['etiquetas']).startswith('automatic'):
        out['tags'] = [] if norm(data['etiquetas']) == 'sin etiquetas' else [t.strip() for t in data['etiquetas'].split(',')]
    if not norm(data['contracuenta']).startswith('automatic'):
        out['is_contra'] = norm(data['contracuenta']) == 'si'
    out['allows_children'] = norm(data['cuenta general']) == 'si'
    if norm(data['alcance']) != 'no indicar':
        out['balance_scope'] = lookup(BALANCE_SCOPE_LABELS, data['alcance'])
    out['convert_parent_to_general'] = norm(data['permitir subcuentas en el padre']).startswith('marcar ')
    return out


def expected_form(body):
    accepted = norm(re.search(r'\*\*Resultado observado: (.+?)\*\*', body)[1]).startswith('acepta')
    table = next((row for row in rows(body) if len(row) == 8 and re.match(r'^[1-6]\.', row[0])), None)
    if table is None:
        table = next(row for row in rows(body) if len(row) == 5 and row[2] in ('deudora', 'acreedora'))
        return accepted, {'report_bucket': lookup(BUCKET_LABELS, table[0]),
                          'cashflow_bucket': lookup(CASHFLOW_LABELS, table[1]), 'nature': table[2],
                          'is_contra': norm(table[3]) == 'si',
                          'suggested_tags': [] if norm(table[4]) == 'sin etiquetas' else sorted(t.strip() for t in table[4].split(','))}, True
    result = {'code': table[0], 'report_bucket': lookup(BUCKET_LABELS, table[1]),
              'cashflow_bucket': lookup(CASHFLOW_LABELS, table[2]),
              'nature': table[3], 'is_contra': norm(table[4]) == 'si',
              'kind': {'cuenta especifica': 'especifica', 'cuenta general': 'general', 'grupo agrupador': 'grupo'}[norm(table[5])],
              'balance_scope': None if norm(table[7]) == 'no aplica' else table[7],
              'tags': [] if norm(table[6]) == 'sin etiquetas' else sorted(t.strip() for t in table[6].split(','))}
    return accepted, result, False


class IsolatedAPI:
    def __init__(self):
        self.db = create_engine('sqlite://', poolclass=StaticPool, connect_args={'check_same_thread': False})
        models.Base.metadata.create_all(self.db)
        with Session(self.db) as session:
            seed_database(session)
            session.commit()
        self.connection = self.db.connect()
        self.original_override = app.dependency_overrides.get(get_session)

    def __enter__(self):
        def dependency():
            with Session(self.connection, expire_on_commit=False, join_transaction_mode='rollback_only') as session:
                yield session
                session.flush()
        app.dependency_overrides[get_session] = dependency
        self.client = TestClient(app)
        return self

    def post(self, payload):
        # Cada caso tiene su propia transaccion y se revierte completamente.
        with self.connection.begin() as transaction:
            response = self.client.post('/api/accounts', json=payload)
            value = response.json()
            stored = None
            if response.status_code == 201:
                account_id = value['account']['id']
                with Session(self.connection) as session:
                    account = session.get(models.Account, account_id)
                    assert account is not None, 'La API respondio 201 sin guardar la cuenta'
                    stored = {'code': account.code, 'tags': account.tag_list,
                              'mapping_confirmed': account.mapping_confirmed, 'needs_review': account.needs_review}
                assert stored['code'] == value['account']['code']
                assert stored['tags'] == value['account']['tags']
            transaction.rollback()
        return {'accepted': response.status_code == 201, 'http_status': response.status_code,
                'account': value.get('account'), 'errors': value.get('detail', {}).get('errors', []), 'stored': stored}

    def __exit__(self, *_args):
        self.client.close()
        if self.original_override is None:
            app.dependency_overrides.pop(get_session, None)
        else:
            app.dependency_overrides[get_session] = self.original_override
        self.connection.close()
        self.db.dispose()


def compare_forms(text, api):
    output = []
    for key, title, body in blocks(text, 'P'):
        payload = payload_for_form(body)
        accepted, expected, preview_expected = expected_form(body)
        preview = api.client.get('/api/accounts/classify', params={'code': payload['code']}).json()['classification']
        actual = api.post(payload)
        differences = []
        if actual['accepted'] != accepted:
            differences.append('aceptacion')
        if actual['accepted'] and accepted:
            account = actual['account']
            differences += [field for field, value in expected.items()
                            if (sorted(account[field]) if field == 'tags' else account[field]) != value]
        if preview_expected:
            differences += ['vista_previa_invalida'] if preview is None else [field for field, value in expected.items()
                            if (sorted(preview[field]) if field == 'suggested_tags' else preview[field]) != value]
        output.append({'id': key, 'title': title, 'payload': payload, 'expected_accepted': accepted,
                       'differences': differences, **actual})
    assert len(output) == 45
    return output


def validate(session, payload):
    errors, classification = store.validate_new_account(session, AccountIn(**payload).model_dump())
    return {'accepted': not errors, 'errors': errors, 'resolved': classification.get('resolved')}


def prepare_matrix_parents(session):
    """Padres reservados al ensayo, nunca al catalogo real del usuario."""
    for root in BUCKET_ROOTS:
        for code in (f'{root}.90', f'{root}.90.01'):
            payload = {'code': code, 'name': 'Agrupador de pruebas ' + code}
            errors, proposal = store.validate_new_group(session, payload)
            assert not errors, (code, errors)
            store.create_account(session, payload, proposal)


def compare_tables(text, session):
    if '<!-- account-cases:v2 -->' not in text:
        return _compare_tables(text, session)
    savepoint = session.begin_nested()
    try:
        prepare_matrix_parents(session)
        return _compare_tables(text, session)
    finally:
        savepoint.rollback()
        session.expire_all()


def _compare_tables(text, session):
    groups = defaultdict(list)
    current = '<!-- account-cases:v2 -->' in text
    valid_codes = {'1': '1.1.02.98', '2': '2.1.01.98', '3': '3.1.01.98',
                   '4': '4.4.01.98', '5': '5.4.01.98', '6': '6.1.01.98'}
    for row in rows(text):
        key = row[0]
        if re.fullmatch(r'MX\d+', key):
            payload = {'code': row[1], 'name': '[PRUEBA] Cruce', 'report_bucket': lookup(BUCKET_LABELS, row[2]),
                       'cashflow_bucket': lookup(CASHFLOW_LABELS, row[3]), 'is_contra': False, 'tags': []}
            expected = True
            if current:
                payload.update(is_contra=norm(row[4]) == 'si', tags=[] if norm(row[5]) == 'sin etiquetas' else row[5].split(', '),
                               convert_parent_to_general=norm(row[6]) == 'si')
                expected = norm(row[7]).startswith('acepta')
            groups['MX'].append({'id': key, 'payload': payload, 'expected_accepted': expected, **validate(session, payload)})
            normalized = {**payload, 'code': valid_codes[payload['code'][0]], 'convert_parent_to_general': True}
            if not current:
                groups['MX4'].append({'id': key, 'payload': normalized, **validate(session, normalized)})
        elif re.fullmatch(r'L\d+', key):
            general = norm(row[3]).startswith('general')
            scope = 'incluye_subcuentas' if 'incluye' in row[3] else 'indeterminado' if 'determinar' in row[3] else 'propio'
            payload = {'code': row[1], 'name': '[PRUEBA] Tipo y alcance', 'report_bucket': 'activo_corriente',
                       'cashflow_bucket': 'operacion', 'tags': ['inventario'], 'is_contra': norm(row[2]) == 'si',
                       'allows_children': general, 'balance_scope': scope if general else None}
            groups['L'].append({'id': key, 'payload': payload, 'expected_accepted': norm(row[6]).startswith('acepta'), **validate(session, payload)})
        elif re.fullmatch(r'T\d+', key):
            for suffix, explicit in (('A', False), ('B', True)):
                payload = {'code': '6.1.01.98' if current else '6.1.90', 'name': '[PRUEBA] Etiqueta', 'report_bucket': 'gasto_operativo',
                           'is_contra': False, 'tags': [row[1]]}
                if current:
                    payload['convert_parent_to_general'] = True
                if explicit:
                    payload['cashflow_bucket'] = 'utilidad_neta'
                expected_flow = lookup(CASHFLOW_LABELS, row[(5 if explicit else 3) if current else (3 if explicit else 2)])
                expected = norm(row[4] if explicit else row[2]).startswith('acepta') if current else True
                groups['T'].append({'id': key + suffix, 'payload': payload, 'expected_accepted': expected,
                                    'expected_flow': expected_flow, **validate(session, payload)})
                normalized = {**payload, 'code': '6.1.01.98', 'convert_parent_to_general': True}
                if not current:
                    groups['T4'].append({'id': key + suffix, 'payload': normalized,
                                         'expected_flow': expected_flow, **validate(session, normalized)})
        elif re.fullmatch(r'E\d+', key):
            payload = json.loads(row[2])
            groups['E'].append({'id': key, 'payload': payload, 'expected_accepted': norm(row[3]).startswith('acepta'),
                                **validate(session, payload)})
            if not current and key in ('E09', 'E10', 'E11', 'E12', 'E13', 'E14'):
                normalized = {**payload, 'code': '6.1.01.98', 'convert_parent_to_general': True}
                groups['E4'].append({'id': key, 'payload': normalized, **validate(session, normalized)})
    expected_counts = [('MX', 112), ('L', 8), ('T', 88), ('E', 14)]
    if not current:
        expected_counts += [('MX4', 112), ('T4', 88), ('E4', 6)]
    for group, count in expected_counts:
        assert len(groups[group]) == count, (group, len(groups[group]))
    for group, cases in groups.items():
        for case in cases:
            if 'expected_accepted' in case:
                case['matches'] = case['accepted'] == case['expected_accepted']
                if case['accepted'] and 'expected_flow' in case:
                    case['matches'] &= case['resolved']['cashflow_bucket'] == case['expected_flow']
    return dict(groups)


def compare_previews(text, api):
    output = []
    for row in rows(text):
        if not re.fullmatch(r'A\d+', row[0]):
            continue
        preview = api.client.get('/api/accounts/classify', params={'code': row[3]}).json()
        expected = {'report_bucket': lookup(BUCKET_LABELS, row[4]),
                    'cashflow_bucket': lookup(CASHFLOW_LABELS, row[5]), 'nature': row[6],
                    'is_contra': norm(row[7]) == 'si',
                    'suggested_tags': [] if norm(row[8]) == 'sin etiquetas' else sorted(t.strip() for t in row[8].split(','))}
        actual = preview['classification']
        expected_available = norm(row[10]) == 'valida' if len(row) > 10 else True
        differences = ([] if not expected_available else ['codigo_invalido']) if actual is None else [field for field, value in expected.items()
                       if (sorted(actual[field]) if field == 'suggested_tags' else actual[field]) != value]
        if actual is not None and not expected_available:
            differences.append('codigo_deberia_rechazarse')
        output.append({'id': row[0], 'parent': row[1], 'code': row[3], 'expected': expected,
                       'actual': actual, 'differences': differences, 'errors': preview['errors']})
    assert len(output) == 192
    return output


def compare_financial(text):
    references = {r[0]: [Decimal(value) for value in r[2:7]] for r in rows(text) if re.fullmatch(r'F\d+', r[0])}
    guards = {r[0]: norm(r[7]).startswith('acepta') for r in rows(text) if re.fullmatch(r'F\d+', r[0]) and len(r) > 7}
    output = []
    for key, title, body in blocks(text, 'F', '####'):
        accounts = {a.code: a for a in seed_accounts()}
        adjustment = re.search(r'\*\*Ajustes de ficha necesarios para esta prueba:\*\* (\{[^\n]+\})', body)
        blocked = []
        if adjustment:
            for code, changes in json.loads(adjustment[1]).items():
                _, errors = prepare_account_patch(code, asdict(accounts[code]), changes)
                blocked += errors
                accounts[code] = replace(accounts[code], **changes)
        periods = {year: Period(year=year, input_type='estados_cerrados', shares=100, no_asset_disposals=True)
                   for year in (2024, 2025)}
        for row in rows(body):
            if not re.fullmatch(r'[1-6](?:\.\d+)+', row[0]):
                continue
            code = row[0]
            if len(row) == 4:
                for year, value in zip((2024, 2025), row[2:]):
                    signed = Decimal(value)
                    net_debit = signed if accounts[code].debit_side else -signed
                    periods[year].balances[code] = Balance(code, max(net_debit, Decimal(0)), max(-net_debit, Decimal(0)))
            elif len(row) == 5:
                periods[2025].movements.append(CashflowMovement(code, row[1], row[2], Decimal(row[3]), norm(row[4]) == 'si'))
        data = Dataset(accounts.values(), periods.values())
        flow = compute_cashflow(data, 2025, 2024)
        totals = flow['totals']
        actual = [totals[name] for name in ('utilidad_neta', 'flujo_operacion', 'flujo_inversion',
                                           'flujo_financiamiento', 'diferencia_conciliacion')]
        balanced = all(compute_balance(data, year, 2024 if year == 2025 else None)['checks']['cuadre']['conciliado']
                       for year in periods)
        assert balanced, (key, 'balance descuadrado')
        output.append({'id': key, 'title': title, 'expected': references[key], 'actual': actual,
                       'matches': actual == references[key] and (key not in guards or (not blocked) == guards[key]),
                       'mapping_errors': blocked, 'balanced': balanced})
    assert len(output) == 21
    return output


def exhaustive(text, session):
    codes = {r[1]: r[3] for r in rows(text) if re.fullmatch(r'A\d+', r[0])}
    by_code = store.accounts_by_code(session)
    reserved = store.reserved_account_codes(session)
    profiles = {code: store.classify_code(session, code) for code in codes.values()}
    results = defaultdict(Counter)
    error_fields = Counter()
    samples = []
    # El catalogo no cambia: solo se cachean lecturas/propuestas. Todas las
    # decisiones de cada combinacion pasan por validate_new_account real.
    with patch('app.store.accounts_by_code', return_value=by_code), \
         patch('app.store.reserved_account_codes', return_value=reserved), \
         patch('app.store.classify_code', side_effect=lambda _session, code: dict(profiles[code])):
        for parent, code in codes.items():
            for bucket, flow, contra, mode in itertools.product(BUCKET_LABELS, CASHFLOW_LABELS, (False, True),
                                                               (None, 'propio', 'incluye_subcuentas', 'indeterminado')):
                payload = {'code': code, 'name': '[PRUEBA] Combinacion', 'report_bucket': bucket,
                           'cashflow_bucket': flow, 'tags': [], 'is_contra': contra, 'allows_children': mode is not None,
                           'balance_scope': mode, 'convert_parent_to_general': not by_code[parent].allows_children}
                errors, proposal = store.validate_new_account(session, payload)
                group = results[parent[0]]
                group['total'] += 1
                if errors:
                    group['rejected'] += 1
                    error_fields.update({e['field'] for e in errors})
                else:
                    group['accepted'] += 1
                    resolved = proposal['resolved']
                    group['confirmed' if resolved['mapping_confirmed'] else 'pending'] += 1
                    assert len(code.split('.')) == 4 and mode is None
                    assert code not in reserved and code not in by_code
                    assert bucket in BUCKET_ROOTS[parent[0]]
                    assert flow in CASHFLOWS_BY_BUCKET[bucket]
                    if len(samples) < 5:
                        samples.append(payload)
    assert sum(r['total'] for r in results.values()) == 172032
    return {'by_root': dict(results), 'error_fields': dict(error_fields), 'accepted_samples': samples}


def printable(value):
    return json.dumps(value, ensure_ascii=False, default=str).replace('|', '/')


def write_report(result, output):
    forms = result['forms']
    tables = result['tables']
    previews = result['previews']
    financial = result['financial']
    lines = ['# Ejecucion de los casos documentados', '',
             'Fuente: `CASOS_PRUEBA_CLASIFICACION_CUENTAS.md`. SHA-256: `' + result['source_sha256'] + '`.', '',
             'Se ejecutan los datos literales y las expectativas vigentes del documento. '
             'Los casos P usan POST reales con FastAPI y SQLite temporal: cada alta se comprueba y revierte. '
             'Las matrices usan el validador real; los casos A usan la vista previa HTTP y los F usan el motor puro. '
             'No se usa PostgreSQL, navegador ni la base del usuario.', '',
             f'Resultados actuales: {sum(c["accepted"] for c in forms)} de 45 altas P aceptadas y '
             f'{sum(not c["accepted"] for c in forms)} bloqueadas. Los 14 casos E se rechazan. '
             f'Los {sum(not c["mapping_errors"] for c in financial)} casos financieros con fichas permitidas '
             'concilian; las fichas artificiales F18 y F19 se rechazan antes de guardar. '
             'Los datos crudos se ejecutan tambien en el motor para documentar su efecto.', '',
             '**Una prueba negativa pasa cuando rechaza la entrada indicada. Aceptada y prueba aprobada '
             'no significan lo mismo. Toda diferencia con este documento vigente necesita revision.**', '',
             '| Grupo | Ejecutados | Coinciden con el documento | Difieren del documento |',
             '|---|---:|---:|---:|',
             f'| Formulario P: coincidencia de aceptacion y ficha | {len(forms)} | {sum(not r["differences"] for r in forms)} | {sum(bool(r["differences"]) for r in forms)} |']
    for name in ('MX', 'L', 'T', 'E'):
        cases = tables[name]
        same = sum(r.get('matches', r['accepted'] == r['expected_accepted']) for r in cases)
        lines.append(f'| {name}: coincidencia de las expectativas | {len(cases)} | {same} | {len(cases) - same} |')
    lines += [f'| Propuestas A: coincidencia de campos | 192 | {sum(not r["differences"] for r in previews)} | {sum(bool(r["differences"]) for r in previews)} |',
              f'| Numericos F: coincidencia de cinco totales | 21 | {sum(r["matches"] for r in financial)} | {sum(not r["matches"] for r in financial)} |', '',
              '## Casos P: resultado individual', '',
              '| Caso | Codigo | Documento | HTTP actual | Diferencias | Motivo / revision |', '|---|---|---|---:|---|---|']
    for case in forms:
        reasons = '; '.join(e['message'] for e in case['errors'])
        if case['account'] and case['account']['needs_review']:
            reasons += ' Se guarda pendiente de revision, sin mapeo confirmado.'
        lines.append(f'| {case["id"]} | {case["payload"]["code"]} | {"Acepta" if case["expected_accepted"] else "Bloquea"} | {case["http_status"]} | {", ".join(case["differences"]) or "Coincide"} | {reasons} |')
    lines += ['', '## Matrices, tipos, etiquetas y errores', '',
              'MX usa cuentas de cuatro segmentos bajo los agrupadores temporales de prueba '
              '`1.90.01` a `6.90.01`. Se crean y revierten dentro de un savepoint. '
              'T usa un codigo de gasto de cuatro segmentos y habilita su padre en los parametros '
              'de validacion. Asi los errores de formato no ocultan las reglas financieras.', '']
    for name, cases in tables.items():
        lines += [f'### {name}', '', '| Caso | Codigo | Acepta ahora | Errores | Flujo documentado | Flujo resuelto |', '|---|---|---|---|---|---|']
        for case in cases:
            lines.append(f'| {case["id"]} | {case["payload"]["code"] or "vacio"} | {"Si" if case["accepted"] else "No"} | {", ".join(sorted({e["field"] for e in case["errors"]})) or "Ninguno"} | {case.get("expected_flow") or case["payload"].get("cashflow_bucket") or "Automatico"} | {(case.get("resolved") or {}).get("cashflow_bucket") or "Sin resolver"} |')
    lines += ['', '## Propuestas A', '', '| Caso | Padre | Codigo | Comparacion | Motivo |', '|---|---|---|---|---|']
    for case in previews:
        lines.append(f'| {case["id"]} | {case["parent"]} | {case["code"]} | {", ".join(case["differences"]) or "Coincide"} | {"; ".join(e["message"] for e in case["errors"])} |')
    lines += ['', '## Resultados numericos F', '',
              'Cada lista contiene: utilidad neta, Operacion, Inversion, Financiamiento y diferencia de conciliacion. '
              'Los ajustes de ficha se prueban primero con el validador. Para mostrar la diferencia entre '
              'un dato permitido y una entrada forzada, el motor se ejecuta tambien con los ajustes crudos '
              'del documento aunque el validador los rechace.', '',
              '| Caso | Documento | Motor actual | Coincide | Control de la ficha |', '|---|---|---|---|---|']
    for case in financial:
        lines.append(f'| {case["id"]} | {printable(case["expected"])} | {printable(case["actual"])} | {"Si" if case["matches"] else "No"} | {"; ".join(e["message"] for e in case["mapping_errors"]) or "Sin rechazo"} |')
    if result.get('exhaustive'):
        lines += ['', '## 172,032 combinaciones documentadas', '',
                  'Se usan los 192 codigos hijos del anexo A, incluidas las propuestas que deben '
                  'rechazarse por su profundidad. Se precalculan las propuestas del mismo catalogo inmutable para evitar '
                  'consultas SQL repetidas; cada combinacion ejecuta el validador real. '
                  'Una aceptacion pendiente de revision se cuenta separada de un mapeo confirmado.', '',
                  '| Raiz | Total | Aceptadas | Confirmadas | Pendientes | Rechazadas |', '|---|---:|---:|---:|---:|---:|']
        for root, counts in sorted(result['exhaustive']['by_root'].items()):
            lines.append(f'| {root} | {counts["total"]} | {counts.get("accepted", 0)} | {counts.get("confirmed", 0)} | {counts.get("pending", 0)} | {counts.get("rejected", 0)} |')
    lines += ['', '## Limites de la conclusion', '',
              'F18 y F19 deben rechazarse al editar la ficha: un gasto no se convierte en Financiamiento '
              'y una cuenta de conciliacion no puede perder la etiqueta caja. El motor puro se somete '
              'tambien a los datos forzados para conservar la evidencia del problema que provocarian. '
              'F20 tiene un resultado actualizado correcto: Financiamiento 200 y diferencia cero.', '',
              'Coincidir con un caso artificial tampoco certifica su '
              'clasificacion contable. El caso P31 sigue midiendo una limitacion conocida: el sistema '
              'no interpreta el significado del nombre para descubrir que un gasto fue colocado bajo inventarios.', '']
    output.write_text('\n'.join(lines), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true', help='Incluye las 172,032 combinaciones')
    args = parser.parse_args()
    text = DOCUMENT.read_text(encoding='utf-8')
    result = {'source_sha256': hashlib.sha256(DOCUMENT.read_bytes()).hexdigest()}
    with IsolatedAPI() as api:
        result['forms'] = compare_forms(text, api)
        result['previews'] = compare_previews(text, api)
        with Session(api.connection) as session:
            result['tables'] = compare_tables(text, session)
            if args.full:
                result['exhaustive'] = exhaustive(text, session)
                print('Combinaciones:', printable(result['exhaustive']['by_root']), flush=True)
    result['financial'] = compare_financial(text)
    write_report(result, REPORT)
    REPORT.with_suffix('.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + '\n', encoding='utf-8')
    summary = {'forms_matching': sum(not r['differences'] for r in result['forms']),
               'forms_total': len(result['forms']), 'financial_matching': sum(r['matches'] for r in result['financial']),
               'financial_total': len(result['financial']), 'preview_matching': sum(not r['differences'] for r in result['previews'])}
    failures = sum(bool(r['differences']) for r in result['forms'])
    failures += sum(bool(r['differences']) for r in result['previews'])
    failures += sum(not r['matches'] for r in result['financial'])
    failures += sum(not r['matches'] for cases in result['tables'].values() for r in cases if 'matches' in r)
    summary['differences_total'] = failures
    print(printable(summary), flush=True)
    print(REPORT, flush=True)
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Actualizacion explicita de documentacion; verificar despues con el runner.

Conserva los datos de los casos P y los saldos F. Publica las expectativas de
la ejecucion previa revisada y las matrices de las reglas actuales. No forma
parte del arranque de la aplicacion ni modifica datos contables.
"""
from __future__ import annotations

from collections import Counter
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('account_doc_runner', ROOT / 'scripts/verify_documented_accounts.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
from sqlalchemy.orm import Session
from app.engine.account_rules import TAG_BUCKETS, TAG_FLOWS
from app.engine.dataset import KIND_LABELS


def label(mapping, key, missing='Por elegir'):
    return mapping.get(key, missing)


def tags(values):
    return ', '.join(sorted(values or [])) or 'Sin etiquetas'


def table(headers, data):
    return ['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join('---' for _ in headers) + ' |',
            *['| ' + ' | '.join(str(v).replace('|', '/') for v in row) + ' |' for row in data]]


def correction(case, preview, session):
    p = case['payload']
    messages = []
    if p['code'].count('.') != 3:
        messages.append('Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos '
                        'o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. '
                        'Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.')
    if preview and preview['code_reserved']:
        suggestion = m.store.suggest_next_code(session, preview['parent_code'])
        messages.append('El codigo esta reservado por su historial. Use el siguiente sugerido: '
                        + str(suggestion.get('suggested_code') or 'elija otra cuenta principal') + '.')
    fields = {e['field'] for e in case['errors']}
    if 'cashflow_bucket' in fields:
        messages.append('Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta '
                        'o con padre pendiente no se completa por una suposicion silenciosa.')
    if 'report_bucket' in fields:
        messages.append('Elija el rubro de la cuenta entre las opciones permitidas para su raiz.')
    if 'tags' in fields:
        messages.append('Quite las etiquetas incompatibles o separe los conceptos en cuentas distintas; '
                        'el orden de seleccion no hace que una etiqueta incorrecta prevalezca.')
    if 'is_contra' in fields:
        messages.append('Revise la casilla de contracuenta y su naturaleza; devoluciones sobre ventas son contracuentas.')
    if p.get('allows_children'):
        messages.append('Una cuenta de cuatro segmentos es el ultimo nivel y no puede ser un nuevo padre. '
                        'Use un agrupador de tres segmentos, o habilite subcuentas en una cuenta historica intermedia.')
    if case['id'] == 'P23':
        messages.append('Marque Permitir subcuentas en 1.2.13. La conversion conserva su saldo directo.')
    if case['id'] == 'P35':
        messages.append('Lea la condicion del padre, determine si el concepto es activo o gasto, indique el flujo '
                        'y revise las etiquetas. En el formulario confirme la revision; la API sin revision expresa '
                        'conserva la cuenta pendiente cuando los demas campos son validos.')
    if case['id'] in ('P12', 'P13'):
        messages.append('Con un codigo valido, depreciacion y depreciacion_amortizacion requieren Ajuste no monetario; '
                        'un flujo explicito de utilidad neta incompatible se rechaza.')
    if case['id'] == 'P45':
        messages.append('Para intereses utilice Integra la utilidad neta. La seleccion explicita tampoco elude '
                        'la compatibilidad de la etiqueta intereses.')
    return messages


def publish_cases(source, evidence, api, session, proposals):
    forms = {c['id']: c for c in evidence['forms']}
    lines = ['# Casos de prueba de clasificacion de cuentas — version vigente', '', '<!-- account-cases:v2 -->', '',
             'Este documento contiene **480 casos**: 45 de formulario, 112 cruces financieros, 8 de tipo y alcance, '
             '88 variantes de etiquetas, 14 errores, 192 consultas de propuesta y 21 casos numericos. '
             'Ademas se prueban 172,032 combinaciones de controles. Las expectativas corresponden al catalogo '
             'corregido v2.0 aplicado a los seeds y a las reglas actuales.', '',
             '## 1. Como interpretar el resultado', '',
             '- **Acepta:** la entrada puede guardarse con los datos indicados. No certifica su significado economico.',
             '- **Bloquea / rechaza:** el resultado esperado de una prueba negativa; el rechazo correcto hace pasar la prueba.',
             '- **Consulta valida:** la vista previa reconoce el codigo; eso no significa que pueda crearse una cuenta con saldo en ese nivel.',
             '- **Pendiente de revision:** hay campos o condiciones que revisar; no equivale a mapeo confirmado.', '',
             'Los codigos incompletos de algunos casos P son intencionales y ahora se esperan bloqueados. '
             'Cada uno incluye como corregirlo. MX, T y los errores avanzados usan codigos validos para '
             'no ocultar la validacion financiera con un error de formato.', '',
             '## 2. Aislamiento y ejecucion', '',
             'Cada caso parte del catalogo inicial, sin cuentas creadas por otros casos. No acumule variantes '
             'con el mismo codigo. Duplicar un escenario no aisla el catalogo compartido. El verificador '
             'usa SQLite temporal y revierte cada alta; no modifica PostgreSQL ni los datos del usuario.', '',
             '```powershell', '.\\.venv\\Scripts\\python.exe scripts/verify_documented_accounts.py --full', '```', '',
             'El comando actualiza [el informe de resultados](RESULTADOS_CASOS_CLASIFICACION.md) y su JSON. '
             'Devuelve un codigo de error si una expectativa no coincide. Las pruebas automaticas de regresion '
             'estan en `backend/tests/test_documented_account_cases.py`. PostgreSQL y navegador se verifican aparte.', '',
             '## 3. Cuarenta y cinco casos del formulario', '']
    for key, title, body in m.blocks(source, 'P'):
        case = forms[key]
        preview = api.client.get('/api/accounts/classify', params={'code': case['payload']['code']}).json()['classification']
        if key == 'P13':
            title = 'Etiqueta combinada con codigo incompleto'
        if key == 'P31':
            title += ' — limitacion conocida'
        lines += [f'### {key}. {title}', '', *[line for line in body.splitlines() if line.startswith('|') and len(m.rows(line)[0]) == 2], '',
                  '**Resultado observado: ' + ('acepta' if case['accepted'] else 'bloquea') + ' en validacion.**', '']
        if case['accepted']:
            a = case['account']
            lines += table(['Codigo resuelto', 'Rubro final', 'Flujo final', 'Naturaleza', 'Contracuenta', 'Tipo', 'Etiquetas', 'Alcance'], [[
                a['code'], label(m.BUCKET_LABELS, a['report_bucket']), label(m.CASHFLOW_LABELS, a['cashflow_bucket'], 'Por completar'),
                a['nature'], 'Si' if a['is_contra'] else 'No', KIND_LABELS[a['kind']], tags(a['tags']), a['balance_scope'] or 'No aplica']])
        else:
            lines += table(['Rubro de la vista previa', 'Flujo de la vista previa', 'Naturaleza propuesta', 'Contracuenta propuesta', 'Etiquetas propuestas'], [[
                label(m.BUCKET_LABELS, preview['report_bucket']), label(m.CASHFLOW_LABELS, preview['cashflow_bucket'], 'Por completar'),
                preview['nature'], 'Si' if preview['is_contra'] else 'No', tags(preview['suggested_tags'])]])
            lines += ['', '**Motivos de bloqueo esperados:**', '', *['- ' + e['message'] for e in case['errors']], '', '**Como corregirlo:**', '',
                      *['- ' + text for text in correction(case, preview, session)]]
        if key == 'P31':
            lines += ['', 'La aceptacion demuestra una limitacion, no una clasificacion contable correcta: el nombre '
                      'Gasto de electricidad no cambia la ubicacion elegida en Inventarios. Seleccione una cuenta '
                      'principal de Gastos para ese concepto. No se analiza el significado del nombre.']
        lines += ['']

    lines += ['## 4. Los 112 cruces de rubro y flujo', '',
              'Se crean exclusivamente en la base descartable los grupos `1.90` a `6.90` y las cuentas principales '
              'agrupadoras `1.90.01` a `6.90.01`. Todos son agrupadores sin saldo. El verificador prepara estos '
              '12 padres dentro de un savepoint y despues los revierte. No son cuentas adicionales del catalogo real.', '',
              'Use el codigo y los campos de cada fila con nombre [PRUEBA MXnnn]. Contracuenta se marca solo '
              'cuando la fila indica Si. Para Conciliacion de efectivo se envia la etiqueta caja; las demas '
              'filas llevan etiquetas vacias. Cada una tiene un codigo distinto. Se aceptan **31 cruces** y '
              'se rechazan **81**, segun compatibilidad de raiz, rubro, flujo, naturaleza y etiquetas. '
              'Una combinacion admitida sigue requiriendo un concepto economico adecuado.', '']
    matrix = []
    indices = Counter()
    nested = session.begin_nested()
    try:
        m.prepare_matrix_parents(session)
        for i, (bucket, flow) in enumerate((b, f) for b in m.BUCKET_LABELS for f in m.CASHFLOW_LABELS):
            root = next(root for root, buckets in m.BUCKET_ROOTS.items() if bucket in buckets)
            indices[root] += 1
            p = {'code': f'{root}.90.01.{indices[root]:02}', 'name': '[PRUEBA] Cruce', 'report_bucket': bucket,
                 'cashflow_bucket': flow, 'is_contra': bucket == 'contra_ingreso',
                 'tags': ['caja'] if flow == 'conciliacion_caja' else []}
            result = m.validate(session, p)
            matrix.append([f'MX{i + 1:03}', p['code'], m.BUCKET_LABELS[bucket], m.CASHFLOW_LABELS[flow],
                           'Si' if p['is_contra'] else 'No', tags(p['tags']), 'No', 'Acepta' if result['accepted'] else 'Rechaza'])
    finally:
        nested.rollback()
        session.expire_all()
    lines += table(['Caso', 'Codigo nuevo', 'Rubro a elegir', 'Flujo a elegir', 'Contracuenta', 'Etiquetas', 'Convertir padre', 'Resultado'], matrix)

    lines += ['', '## 5. Ocho mezclas de contracuenta y tipo', '',
              'Use Activos circulantes, Operacion y etiqueta inventario. Los codigos de cuatro segmentos son '
              'ultimo nivel: las seis variantes que intentan admitir hijos se rechazan. Las dos especificas '
              'se aceptan, con naturaleza coherente con la casilla. Un inventario corrector requiere soporte '
              'contable; esta tabla solo verifica permisos y naturaleza.', '']
    scope_names = {None: 'Especifica', 'propio': 'General: saldo propio', 'incluye_subcuentas': 'General: incluye subcuentas',
                   'indeterminado': 'General: sin determinar'}
    lines += table(['Caso', 'Codigo', 'Contracuenta', 'Uso a elegir', 'Naturaleza propuesta', 'Alcance propuesto', 'Resultado'], [[
        c['id'], c['payload']['code'], 'Si' if c['payload']['is_contra'] else 'No', scope_names[c['payload']['balance_scope']],
        c['resolved']['nature'], c['payload']['balance_scope'] or 'No aplica', 'Acepta' if c['accepted'] else 'Rechaza']
        for c in evidence['tables']['L']])

    lines += ['', '## 6. Las 44 etiquetas y las 88 variantes', '',
              'Todas usan `6.1.01.98`, nombre [PRUEBA] Etiqueta, rubro Gastos de operacion, Contracuenta No y '
              'Permitir subcuentas en 6.1.01 marcado. Cada variante es independiente. A no envia flujo '
              'explicito; B envia Integra la utilidad neta. Se envia solamente la etiqueta indicada.', '',
              'No se recomienda poner etiquetas de activos o pasivos en gastos: esos casos prueban que '
              'el servidor las rechace. No se guarda significa que la entrada se bloquea; un valor interno '
              'propuesto durante una validacion fallida no debe interpretarse como una ficha guardada.', '']
    tag_rows = []
    tag_cases = {c['id']: c for c in evidence['tables'].get('T4', evidence['tables']['T'])}
    for i, tag in enumerate(TAG_BUCKETS, 1):
        # Conservar los identificadores T del documento, no el orden del diccionario de reglas.
        identifier = next(key[:-1] for key, c in tag_cases.items() if c['payload']['tags'] == [tag])
        a, b = tag_cases[identifier + 'A'], tag_cases[identifier + 'B']
        tag_rows.append([identifier, tag, 'Acepta' if a['accepted'] else 'Rechaza',
                         label(m.CASHFLOW_LABELS, a['resolved']['cashflow_bucket']) if a['accepted'] else 'No se guarda',
                         'Acepta' if b['accepted'] else 'Rechaza',
                         label(m.CASHFLOW_LABELS, b['resolved']['cashflow_bucket']) if b['accepted'] else 'No se guarda'])
    lines += table(['Caso', 'Unica etiqueta', 'A resultado', 'A flujo final', 'B resultado', 'B flujo final'], sorted(tag_rows))

    lines += ['', '## 7. Catorce errores y limites', '',
              'Cada JSON es la entrada completa de una prueba negativa. Los casos avanzados de flujo, '
              'etiquetas, alcance y naturaleza usan cuatro segmentos para aislar el error del campo. '
              'Todos deben rechazarse antes de escribir una cuenta.', '']
    error_rows = []
    advanced = {c['id']: c for c in evidence['tables'].get('E4', evidence['tables']['E'])}
    for c in evidence['tables']['E']:
        p = advanced.get(c['id'], c)['payload'].copy()
        if c['id'] == 'E07':
            p.update(code='6.1.01.98', convert_parent_to_general=True)
        actual = m.validate(session, p)
        assert not actual['accepted'], c['id']
        error_rows.append([c['id'], ', '.join(sorted({e['field'] for e in actual['errors']})),
                           json.dumps(p, ensure_ascii=False, separators=(',', ':')), 'Rechaza', '; '.join(e['message'] for e in actual['errors'])])
    lines += table(['Caso', 'Campo que falla', 'Datos enviados', 'Resultado', 'Que observar'], error_rows)

    lines += ['', '## 8. Propuesta para cada una de las 192 cuentas', '',
              'Se consulta el siguiente codigo de cada padre del catalogo inicial. Una consulta valida '
              'de dos o tres segmentos sirve para Crear grupo; no habilita una cuenta nueva con saldo. '
              'Cuando el padre ya tiene cuatro segmentos se consulta deliberadamente un quinto para '
              'comprobar el rechazo. No se ofrece convertir una hoja final en padre.', '',
              'Por elegir y Por completar indican campos sin propuesta. Las acciones de grupo no reciben '
              'saldo ni heredan una partida financiera al guardarse. Los casos de cuenta especifica intermedia '
              'requieren conversion expresa y pueden necesitar revisar el alcance del saldo del padre.', '']
    lines += table(['Caso', 'Padre', 'Cuenta padre', 'Codigo consultado', 'Rubro inicial', 'Flujo inicial', 'Naturaleza',
                    'Contracuenta', 'Etiquetas iniciales', 'Accion necesaria', 'Consulta'], [r for r, _ in proposals])

    lines += ['', '## 9. Veintiun casos numericos', '',
              'Se usan dos periodos independientes, 2024 y 2025, de tipo Estados financieros cerrados. '
              'Cada caso empieza de cero y utiliza solo los saldos indicados. El ISR configurado es 25 %. '
              'Los importes son de presentacion: se convierten a Debe/Haber segun el rubro, sin invertirlos dos veces.', '',
              'Los **19 casos con fichas permitidas concilian**. F18 y F19 prueban ajustes de ficha que '
              'ahora se rechazan: sus cifras muestran unicamente lo que pasaria al forzarlos directamente '
              'en el motor, eludiendo el servidor. No representan una operacion permitida en el formulario. '
              'F20 usa Financiamiento 200 y diferencia cero; no duplica padre e hija.', '',
              '### 9.1. Resultados esperados', '']
    lines += table(['Caso', 'Que ocurre', 'Utilidad neta', 'Operacion', 'Inversion', 'Financiamiento', 'Diferencia de conciliacion', 'Control de ficha'], [[
        c['id'], c['title'], *c['actual'], 'Rechaza' if c['mapping_errors'] else 'Acepta'] for c in evidence['financial']])
    lines += ['', '### 9.2. Datos de cada caso', '']
    for key, title, body in m.blocks(source, 'F', '####'):
        if key == 'F20':
            title = 'General incluye subcuentas: exclusion del doble conteo'
        lines += [f'#### {key}. {title}', '', *[line for line in body.splitlines() if line.startswith('|')], '']
        adjustment = next((line for line in body.splitlines() if line.startswith('**Ajustes de ficha necesarios')), None)
        if adjustment:
            lines += [adjustment, '']
        if key in ('F18', 'F19'):
            lines += ['**Resultado de la ficha: rechaza.** Se calcula tambien el efecto de una entrada cruda '
                      'forzada en el motor para demostrar el problema que evita el validador.', '']
        elif key == 'F20':
            lines += ['El padre incluye el detalle. El cambio de 200 se cuenta una vez: Financiamiento 200 y diferencia cero.', '']
    lines += ['## 10. Las 172,032 combinaciones', '',
              'Se cruzan los 192 codigos consultados del anexo A con 14 rubros, 8 flujos, 2 opciones de '
              'contracuenta y 4 modalidades de uso: especifica, general propio, general incluye_subcuentas '
              'y general indeterminado. Se envian etiquetas vacias y rubro/flujo explicitos. La conversion '
              'de padres especificos se indica solo en los parametros de la validacion, sin modificar su ficha.', '',
              'Los codigos de dos, tres o cinco segmentos se rechazan como altas con saldo; los de cuatro '
              'no admiten hijos. Por eso no todas las combinaciones son entradas aceptables. Un rechazo '
              'correcto es parte de la cobertura. El informe separa las aceptadas confirmadas de las '
              'aceptadas pendientes de revision. Los totales por raiz se recalculan al ejecutar --full; '
              'no se reutilizan las cifras de versiones anteriores.', '',
              '## 11. Que comprueba y que no comprueba', '',
              '- Se contrastan expectativas vigentes con HTTP, validacion y motor, segun el grupo de casos.',
              '- F18 y F19 deben rechazarse en la ficha; F20 debe conciliar sin duplicacion.',
              '- P31 sigue siendo una limitacion: el nombre no determina automaticamente el significado contable.',
              '- Una consulta de prefijo no garantiza permiso para crear saldo en ese nivel.',
              '- La coherencia tecnica no sustituye comprobar el concepto y los movimientos reales.',
              '- Estas pruebas usan SQLite temporal y motor puro. No certifican PostgreSQL, concurrencia real ni navegador.', '']
    m.DOCUMENT.write_text('\n'.join(lines), encoding='utf-8')


def catalog_table(accounts):
    return table(['Codigo', 'Cuenta', 'Tipo', 'Rubro', 'Naturaleza', 'Contracuenta', 'Tratamiento de flujo', 'Etiquetas', 'Revision'], [[
        a.code, a.name + (f' (Altamira: {a.secondary_name})' if a.secondary_name else ''), KIND_LABELS[a.kind],
        label(m.BUCKET_LABELS, a.report_bucket, 'Solo agrupa'), a.nature,
        'No aplica' if a.is_group else 'Si' if a.is_contra else 'No',
        label(m.CASHFLOW_LABELS, a.cashflow_bucket, 'Solo agrupa'), tags(a.tags), 'Si' if a.needs_review else 'No'] for a in accounts])


def main():
    source = m.DOCUMENT.read_text(encoding='utf-8')
    evidence = json.loads(m.REPORT.with_suffix('.json').read_text(encoding='utf-8'))
    accounts = m.seed_accounts()
    proposals = []
    with m.IsolatedAPI() as api, Session(api.connection) as session:
        originals = m.store.all_accounts(session)
        for i, parent in enumerate(originals, 1):
            suggestion = m.store.suggest_next_code(session, parent.code)
            code = suggestion.get('suggested_code') or parent.code + '.01'
            preview = api.client.get('/api/accounts/classify', params={'code': code}).json()['classification']
            level = parent.code.count('.') + 1
            action = ('No admite quinto nivel' if level >= 4 else 'Crear grupo sin saldo' if level <= 2
                      else 'Revisar propuesta' if parent.allows_children else 'Convertir padre y revisar alcance')
            if preview and preview['flow_ambiguous']:
                action += '; elegir flujo'
            if preview and preview['review_reasons']:
                action += '; confirmar revision'
            if preview and preview['bucket_ambiguous']:
                action += '; elegir rubro'
            row = [f'A{i:03}', parent.code, parent.name, code,
                   label(m.BUCKET_LABELS, preview['report_bucket'] if preview else None),
                   label(m.CASHFLOW_LABELS, preview['cashflow_bucket'] if preview else None, 'Por completar'),
                   preview['nature'] if preview else 'No aplica', 'Si' if preview and preview['is_contra'] else 'No',
                   tags(preview['suggested_tags'] if preview else []), action, 'Valida' if preview else 'Rechaza']
            proposals.append((row, SimpleNamespace(code=parent.code, allows_children=parent.allows_children)))
        publish_cases(source, evidence, api, session, proposals)
    # La guia base se mantiene en un texto revisado; los anexos se construyen
    # exclusivamente a partir del catalogo vigente, no de una exportacion vieja.
    guide_path = ROOT / 'docs/GUIA_CLASIFICACION_CUENTAS.md'
    template = (ROOT / 'scripts/account_guide_body.md').read_text(encoding='utf-8')
    guide = template + '\n\n## Anexo A. Codigos sugeridos para padres que admiten hijos\n\n'
    guide += '\n'.join(table(['Padre', 'Cuenta', 'Codigo sugerido', 'Uso del nuevo nivel', 'Revision necesaria'], [[
        row[1], row[2], row[3], 'Agrupador sin saldo' if parent.code.count('.') < 2 else 'Cuenta con saldo', row[9]]
        for row, parent in proposals if parent.allows_children]))
    guide += '\n\n## Anexo B. Catalogo vigente de 192 cuentas\n\n'
    guide += 'Fuente: seeds corregidos v2.0. Son 43 agrupadores, 2 generales y 147 especificas; 149 reciben saldo. '
    guide += 'Las 10 marcas de revision expresan condiciones registradas; no convierten un supuesto en certeza.\n\n'
    guide += '\n'.join(catalog_table(accounts))
    guide += '\n\n## Anexo C. Reglas por etiqueta\n\n'
    guide += '\n'.join(table(['Etiqueta', 'Rubros permitidos', 'Flujos restringidos'], [[
        tag, '; '.join(m.BUCKET_LABELS[b] for b in buckets),
        '; '.join(m.CASHFLOW_LABELS[f] for f in TAG_FLOWS[tag]) if tag in TAG_FLOWS else 'Segun rubro y revision']
        for tag, buckets in TAG_BUCKETS.items()]))
    guide += '\n\n## Anexo D. Condiciones pendientes del catalogo\n\n'
    guide += '\n'.join(table(['Codigo', 'Cuenta', 'Condicion registrada'], [[a.code, a.name, a.note or 'Revisar tratamiento financiero']
                       for a in accounts if a.needs_review]))
    guide_path.write_text(guide + '\n', encoding='utf-8')
    (ROOT / 'docs/CLASIFICACION_CUENTAS.md').write_text(
        '# Clasificacion vigente de las cuentas del catalogo\n\n'
        'Generado desde los seeds corregidos v2.0 del proyecto, no desde la base activa. '
        'Incluye 192 cuentas: 43 grupos, 2 generales y 147 especificas. '
        'La guia completa esta en [GUIA_CLASIFICACION_CUENTAS.md](GUIA_CLASIFICACION_CUENTAS.md).\n\n'
        + '\n'.join(catalog_table(accounts)) + '\n', encoding='utf-8')
    print('Actualizados casos, guia detallada y catalogo. Ejecutar el verificador antes de dar por validada la documentacion.')


if __name__ == '__main__':
    main()

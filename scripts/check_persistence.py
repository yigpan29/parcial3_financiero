"""Verifica PostgreSQL, reinicios e init idempotente en compose.test.yaml.

Solo acepta el compose de pruebas de este repositorio. No borra volumenes ni
restablece el caso base. Crea un escenario propio y una cuenta para la prueba.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from urllib.parse import urlparse
import uuid


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:18080')
    parser.add_argument('--project', default='altamira-cuentas-tests')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    compose = root / 'compose.test.yaml'
    if not args.project.startswith('altamira-cuentas-tests'):
        parser.error('El proyecto debe ser un entorno altamira-cuentas-tests aislado.')
    url = urlparse(args.url)
    published = subprocess.run(
        ['docker', 'compose', '-p', args.project, '-f', str(compose), 'port', 'web', '80'],
        cwd=root, check=True, text=True, capture_output=True).stdout.strip()
    published_port = int(published.rsplit(':', 1)[-1])
    if url.scheme != 'http' or url.hostname not in ('127.0.0.1', 'localhost') or url.port != published_port:
        parser.error('La URL debe apuntar al puerto web local publicado por compose.test.yaml.')

    def api(path, method='GET', payload=None):
        data = None if payload is None else json.dumps(payload).encode('utf-8')
        request = Request(args.url.rstrip('/') + '/api' + path, data=data, method=method,
                          headers={'Content-Type': 'application/json'})
        with urlopen(request, timeout=30) as response:
            return json.load(response)

    def docker(*command):
        subprocess.run(['docker', 'compose', '-p', args.project, '-f', str(compose), *command],
                       cwd=root, check=True)

    def wait_ready():
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            try:
                if api('/health').get('status') == 'ok':
                    return
            except (OSError, URLError):
                pass
            time.sleep(1)
        raise RuntimeError('El entorno de pruebas no recupero su estado saludable.')

    def account_by_code(code):
        return next(a for a in api('/accounts?include_inactive=true&query=' + code)['accounts']
                    if a['code'] == code)

    wait_ready()
    base = next(s for s in api('/scenarios')['scenarios'] if s['is_base'])
    baseline = api(f"/analysis/{base['id']}?target=2025&base=2024")
    name = 'persistencia ' + uuid.uuid4().hex[:10]
    sandbox = api(f"/scenarios/{base['id']}/clone", 'POST', {'name': name})['scenario']
    period = next(p['id'] for p in sandbox['periods'] if p['year'] == 2025)
    code = api('/accounts/suggest?prefix=1.1.02')['suggested_code']
    if not code:
        raise RuntimeError('No queda numeracion bancaria disponible en la base de pruebas.')
    account = api('/accounts', 'POST', {'code': code, 'name': name, 'add_to_period_id': period})['account']

    def snapshot():
        row = next(r for r in api(f'/periods/{period}/balances')['rows'] if r['code'] == code)
        movement = next(m for m in api(f'/periods/{period}/movements')['items'] if m['note'] == name)
        current = account_by_code(code)
        return { 'account_id': current['id'], 'name': current['name'], 'alias': current['alias'],
                 'tags': current['tags'], 'debit': row['debit'], 'credit': row['credit'],
                 'movement': {key: movement[key] for key in ('id', 'account_code', 'amount', 'note')},
                 'scenario_id': next(s['id'] for s in api('/scenarios')['scenarios'] if s['name'] == name) }

    try:
        api(f"/accounts/{account['id']}", 'PATCH', {'alias': 'Alias persistente ' + name})
        api(f'/periods/{period}/balances', 'PUT', {'rows': [{'code': code, 'debit': '123.45', 'credit': '0'}]})
        api(f'/periods/{period}/movements', 'POST', {'account_code': '1.2.13', 'section': 'inversion',
            'movement_type': 'compra', 'amount': '-7.25', 'note': name})
        before = snapshot()
        for services in [('api', 'web'), ('db', 'api', 'web')]:
            docker('restart', *services)
            wait_ready()
            assert snapshot() == before, f'Perdida de datos tras reiniciar {services}'
        docker('run', '--rm', '--no-deps', 'init')
        assert snapshot() == before, 'Init sobrescribio una cuenta, saldo o movimiento editado'
        analysis = api(f"/analysis/{base['id']}?target=2025&base=2024")
        assert analysis['income']['totals'] == baseline['income']['totals'], 'El escenario base cambio'
        assert analysis['balance']['totals'] == baseline['balance']['totals'], 'El balance base cambio'
        print('OK: cuenta, alias, etiquetas, saldo, movimiento y escenario sobreviven reinicios e init; caso base intacto.')
    finally:
        api(f"/scenarios/{sandbox['id']}", 'DELETE')
        api(f"/accounts/{account['id']}", 'DELETE')


if __name__ == '__main__':
    main()

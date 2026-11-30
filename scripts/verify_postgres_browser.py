"""Verificacion local aislada con PostgreSQL instalado y Chromium de Playwright.

Todos los servicios y clientes son hijos del mismo proceso para que compartan
el entorno de red de la ejecucion. Nunca conecta a la base habitual.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen

import psycopg

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / '.test-artifacts'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pg-bin', type=Path, required=True)
    parser.add_argument('--pg-data', type=Path, required=True)
    parser.add_argument('--browsers', type=Path, required=True)
    parser.add_argument('--browser-only', action='store_true')
    parser.add_argument('--backend-only', action='store_true')
    parser.add_argument('--grep', default='')
    parser.add_argument('--database-name', default='altamira_test_' + str(time.time_ns()))
    args = parser.parse_args()
    if not args.database_name.startswith('altamira_test_') or not args.database_name.replace('_', '').isalnum():
        parser.error('Use un nombre exclusivo de pruebas: altamira_test_...')
    data = args.pg_data.resolve()
    if not data.is_relative_to(ARTIFACTS.resolve()):
        parser.error('El cluster debe estar dentro de .test-artifacts.')
    if not (data / 'PG_VERSION').exists():
        parser.error('Inicialice primero el cluster temporal con initdb.')
    ARTIFACTS.mkdir(exist_ok=True)
    env = os.environ.copy()
    env['DATABASE_URL'] = f'postgresql+psycopg://codex_test@127.0.0.1:55433/{args.database_name}?connect_timeout=3'
    env['API_URL'] = 'http://127.0.0.1:18000'
    env['WEB_URL'] = 'http://127.0.0.1:18080'
    env['PLAYWRIGHT_BROWSERS_PATH'] = str(args.browsers)
    env['PLAYWRIGHT_JUNIT_OUTPUT_FILE'] = str(ARTIFACTS / 'browser-postgres.xml')
    env.pop('CI', None)
    processes, logs = [], []
    results = {'database': args.database_name}

    def launch(command, cwd, name):
        log = (ARTIFACTS / (name + '.log')).open('w', encoding='utf-8')
        logs.append(log)
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        processes.append(process)
        return process

    def run(command, cwd, name):
        print('[verificacion]', name, flush=True)
        log_path = ARTIFACTS / (name + '.log')
        with log_path.open('w', encoding='utf-8') as log:
            completed = subprocess.run(command, cwd=cwd, env=env, stdout=log,
                                       stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        print(log_path.read_text(encoding='utf-8', errors='replace')[-12000:], flush=True)
        results[name] = completed.returncode
        return completed.returncode

    def wait_http(url):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                with urlopen(url, timeout=2) as response:
                    if response.status == 200:
                        return
            except OSError:
                time.sleep(.25)
        raise RuntimeError('No responde el servidor de pruebas: ' + url)

    try:
        print('[verificacion] Iniciando PostgreSQL temporal en 127.0.0.1:55433', flush=True)
        launch([str(args.pg_bin / 'postgres.exe'), '-D', str(data), '-h', '127.0.0.1', '-p', '55433'],
               ROOT, 'postgres-native')
        deadline = time.monotonic() + 40
        while True:
            try:
                with psycopg.connect(host='127.0.0.1', port=55433, user='codex_test',
                                     dbname='postgres', connect_timeout=2, autocommit=True) as connection:
                    if not connection.execute('SELECT 1 FROM pg_database WHERE datname=%s', (args.database_name,)).fetchone():
                        connection.execute(psycopg.sql.SQL('CREATE DATABASE {}').format(psycopg.sql.Identifier(args.database_name)))
                    results['postgres_version'] = connection.execute('SELECT version()').fetchone()[0]
                break
            except psycopg.OperationalError:
                if time.monotonic() > deadline:
                    raise
                time.sleep(.3)
        if run([sys.executable, '-m', 'app.initdb'], ROOT / 'backend', 'init-postgres'):
            return 1
        if not args.browser_only:
            run([sys.executable, '-m', 'pytest', '-ra', '--junitxml=' + str(ARTIFACTS / 'backend-postgres.xml')],
                ROOT / 'backend', 'backend-postgres')
        if args.backend_only:
            return int(results.get('backend-postgres', 1) != 0)
        launch([sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '18000'],
               ROOT / 'backend', 'api-postgres')
        launch(['node', 'node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '18080', '--strictPort'],
               ROOT / 'frontend', 'web-postgres')
        wait_http(env['WEB_URL'] + '/api/health')
        command = ['node', 'node_modules/@playwright/test/cli.js', 'test', '--reporter=list,html,junit']
        if args.grep:
            command += ['--grep', args.grep]
        run(command, ROOT / 'e2e', 'browser-postgres')
        return int(any(value != 0 for value in results.values() if isinstance(value, int)))
    finally:
        for process in reversed(processes[1:]):
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
        if processes:
            subprocess.run([str(args.pg_bin / 'pg_ctl.exe'), '-D', str(data), '-m', 'fast', '-w', 'stop'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
            if processes[0].poll() is None:
                processes[0].terminate()
        for log in logs:
            log.close()
        (ARTIFACTS / 'postgres-browser-summary.json').write_text(
            json.dumps(results, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    raise SystemExit(main())

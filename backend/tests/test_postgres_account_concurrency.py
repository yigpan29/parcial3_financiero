"""Una carrera por el mismo codigo nunca crea dos cuentas ni responde 500."""
from concurrent.futures import ThreadPoolExecutor
import threading

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import engine
from app.main import app
from app import models


def _postgres_available():
    try:
        if engine().dialect.name != 'postgresql':
            return False
        with engine().connect():
            return True
    except Exception:
        return False


@pytest.mark.skipif(not _postgres_available(), reason='Requiere el PostgreSQL aislado de compose.test.yaml')
def test_dos_altas_simultaneas_conservan_una_identidad_y_auditoria():
    with TestClient(app) as client:
        code = client.get('/api/accounts/suggest', params={'prefix': '1.1.02'}).json()['suggested_code']
        assert code, 'El catalogo de pruebas agoto la numeracion bancaria'
        barrier = threading.Barrier(2)

        def create(number):
            with TestClient(app) as concurrent:
                barrier.wait(timeout=10)
                return concurrent.post('/api/accounts', json={'code': code, 'name': f'Carrera de prueba {number}'})

        created_id = None
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(create, (1, 2)))
            statuses = sorted(response.status_code for response in results)
            assert statuses in ([201, 409], [201, 422]), [r.text for r in results]
            created_id = next(r.json()['account']['id'] for r in results if r.status_code == 201)
            with Session(engine()) as session:
                assert session.scalar(select(func.count()).select_from(models.Account).where(models.Account.code == code)) == 1
                assert session.scalar(select(func.count()).select_from(models.AuditLog).where(
                    models.AuditLog.entity == 'accounts', models.AuditLog.entity_id == str(created_id),
                    models.AuditLog.action == 'crear')) == 1
            assert client.get('/api/health').status_code == 200
        finally:
            if created_id is not None:
                assert client.delete(f'/api/accounts/{created_id}').status_code == 200

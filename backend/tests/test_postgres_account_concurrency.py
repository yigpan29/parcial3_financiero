"""Una carrera por el mismo codigo nunca crea dos cuentas ni responde 500."""
from concurrent.futures import ThreadPoolExecutor
import threading
import time
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import event, func, select, text
from sqlalchemy.orm import Session

from app.db import engine
from app.main import app
from app import models, store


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
            # Tambien limpia si una peticion fallo despues del commit de la otra.
            with Session(engine()) as session:
                row = session.scalar(select(models.Account).where(models.Account.code == code))
                if row is not None and row.name.startswith('Carrera de prueba '):
                    created_id = row.id
            if created_id is not None:
                assert client.delete(f'/api/accounts/{created_id}').status_code == 200


@pytest.mark.skipif(not _postgres_available(), reason='Requiere el PostgreSQL aislado de compose.test.yaml')
@pytest.mark.parametrize('operation', ['patch', 'delete'])
def test_alta_bloquea_cambios_del_padre_hasta_revalidar_hijos(operation):
    """PostgreSQL confirma la espera real; no depende de pausas para ganar la carrera."""
    db = engine()
    token = uuid.uuid4().hex[:10]
    with Session(db) as session:
        group = session.scalar(select(models.Account).where(models.Account.code == '1.1'))
        used = set(session.scalars(select(models.Account.code).where(models.Account.parent_id == group.id)))
        reserved = store.reserved_account_codes(session)
        # La primera variante deja auditoria de su hija: otra variante no debe
        # reutilizar esa identidad o el rechazo ocurriria antes de la carrera.
        code = next(f'1.1.{number:02}' for number in range(99, 0, -1)
                    if f'1.1.{number:02}' not in used | reserved
                    and f'1.1.{number:02}.01' not in reserved)
        parent = models.Account(code=code, name=f'Padre concurrente {token}', parent_id=group.id,
            is_group=False, allows_children=True, balance_scope='propio', nature='deudora',
            report_bucket='activo_corriente', cashflow_bucket='operacion', mapping_confirmed=True,
            needs_review=False, origin='personalizada')
        session.add(parent)
        session.flush()
        parent_id = parent.id
        session.commit()
    child_code = code + '.01'
    insert_reached = threading.Event()
    release_insert = threading.Event()
    child_backend = []

    def hold_child_insert(connection, cursor, statement, parameters, context, executemany):
        if statement.lstrip().startswith('INSERT INTO accounts ') and isinstance(parameters, dict) and parameters.get('code') == child_code:
            child_backend.append(cursor.connection.info.backend_pid)
            insert_reached.set()
            assert release_insert.wait(20), 'No se libero la transaccion hija'

    def create():
        with TestClient(app) as client:
            return client.post('/api/accounts', json={'code': child_code, 'name': f'Hija concurrente {token}'})

    def change():
        with TestClient(app) as client:
            if operation == 'patch':
                return client.patch(f'/api/accounts/{parent_id}', json={'allows_children': False})
            return client.delete(f'/api/accounts/{parent_id}')

    event.listen(db, 'before_cursor_execute', hold_child_insert)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            created = pool.submit(create)
            try:
                assert insert_reached.wait(15), 'El alta no alcanzo el punto de insercion'
                changed = pool.submit(change)
                deadline = time.monotonic() + 10
                blocked = False
                # Cada consulta debe ver conexiones nacidas despues de la
                # anterior; una transaccion larga cachea pg_stat_activity.
                with db.connect().execution_options(isolation_level='AUTOCOMMIT') as observer:
                    while time.monotonic() < deadline:
                        blocked = observer.scalar(text('SELECT EXISTS (SELECT 1 FROM pg_stat_activity WHERE :pid = ANY(pg_blocking_pids(pid)))'), {'pid': child_backend[0]})
                        if blocked or changed.done():
                            break
                        # Espera acotada entre observaciones del estado del servidor.
                        release_insert.wait(0.01)
                if not blocked and changed.done():
                    response = changed.result()
                    pytest.fail(f'El cambio del padre no espero el alta: {response.status_code} {response.text}')
                assert blocked, 'No se observo el bloqueo del cambio del padre en PostgreSQL'
            finally:
                release_insert.set()
            child_response = created.result(timeout=15)
            parent_response = changed.result(timeout=15)
        assert child_response.status_code == 201, child_response.text
        assert parent_response.status_code == 422, parent_response.text
        with Session(db) as session:
            parent = session.get(models.Account, parent_id)
            assert parent is not None and parent.allows_children and parent.active
            children = session.scalars(select(models.Account).where(models.Account.parent_id == parent_id)).all()
            assert [child.code for child in children] == [child_code]
            assert not session.scalars(select(models.AuditLog).where(
                models.AuditLog.entity == 'accounts', models.AuditLog.entity_id == str(parent_id),
                models.AuditLog.action.in_(['editar', 'eliminar', 'desactivar']))).all()
    finally:
        release_insert.set()
        event.remove(db, 'before_cursor_execute', hold_child_insert)
        with Session(db) as session:
            child = session.scalar(select(models.Account).where(models.Account.code == child_code))
            if child is not None:
                session.delete(child)
                session.flush()
            parent = session.get(models.Account, parent_id)
            if parent is not None:
                session.delete(parent)
            session.commit()

import { useCallback, useEffect, useState } from 'react';
import { ApiError, api } from '../api';
import { Alert, ExportButtons, PageHead, Spinner } from '../components/common';
import { ValidationPanel } from '../components/ValidationPanel';
import { useApp } from '../state';

export function Tools() {
  const {
    result, scenario, scenarios, selectScenario, targetPeriod, years,
    reload, reloadScenarios, meta,
  } = useApp();
  const [audit, setAudit] = useState<Record<string, string>[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [newYear, setNewYear] = useState('2026');
  const [inputType, setInputType] = useState('balanza_precierre');
  const [copyAccounts, setCopyAccounts] = useState(true);
  const [loadRetained, setLoadRetained] = useState(true);

  const loadAudit = useCallback(async () => {
    try {
      const payload = await api.audit(80);
      setAudit(payload.items);
    } catch (exception) {
      setError(exception instanceof ApiError ? exception.message : String(exception));
    }
  }, []);

  useEffect(() => { void loadAudit(); }, [loadAudit, result?.meta.calculado_en]);

  const markValidated = async () => {
    if (!targetPeriod) return;
    try {
      await api.validatePeriod(targetPeriod.id);
      setMessage(`Período ${targetPeriod.year} marcado como validado.`);
      await Promise.all([reloadScenarios(), reload(), loadAudit()]);
    } catch (exception) {
      if (exception instanceof ApiError) {
        const detail = exception.detail as { message?: string } | undefined;
        setError(detail?.message ?? exception.message);
      } else setError(String(exception));
    }
  };

  const createPeriod = async () => {
    if (!scenario) return;
    const year = Number(newYear);
    if (!year || years.includes(year)) {
      setError('Indique un año que no exista en el escenario.');
      return;
    }
    const previous = years.filter((candidate) => candidate < year).pop();
    const previousPeriod = previous
      ? scenario.periods.find((period) => period.year === previous)
      : undefined;
    try {
      await api.createPeriod(scenario.id, {
        year,
        input_type: inputType,
        copy_accounts_from: copyAccounts && previousPeriod ? previousPeriod.id : null,
        copy_parameters_from: previousPeriod ? previousPeriod.id : null,
        load_retained_from: loadRetained && previousPeriod ? previousPeriod.id : null,
      });
      setMessage(`Período ${year} creado${copyAccounts ? ' con las cuentas del año anterior (sin importes)' : ''}.`);
      await Promise.all([reloadScenarios(), reload(), loadAudit()]);
    } catch (exception) {
      setError(exception instanceof ApiError ? exception.message : String(exception));
    }
  };

  const removeScenario = async (id: number) => {
    const target = scenarios.find((item) => item.id === id);
    if (!target || target.is_base) return;
    if (!window.confirm(`Eliminar el escenario "${target.name}" y todos sus datos?`)) return;
    try {
      await api.deleteScenario(id);
      await reloadScenarios();
      const base = scenarios.find((item) => item.is_base);
      if (base) selectScenario(base.id);
      setMessage('Escenario eliminado.');
    } catch (exception) {
      setError(exception instanceof ApiError ? exception.message : String(exception));
    }
  };

  return (
    <>
      <PageHead
        title="Validación, escenarios y auditoría"
        description={
          'Panel de conciliaciones, gestión de escenarios y períodos, y bitácora de cambios '
          + 'de cuentas, saldos y parámetros.'
        }
      >
        <ExportButtons module="validacion" />
      </PageHead>

      {message ? (
        <Alert level="ok" title="Listo">
          {message} <button className="ghost small" onClick={() => setMessage(null)}>Ocultar</button>
        </Alert>
      ) : null}
      {error ? (
        <Alert level="error" title="No se pudo completar">
          {error} <button className="ghost small" onClick={() => setError(null)}>Ocultar</button>
        </Alert>
      ) : null}

      {result ? <ValidationPanel validation={result.validation} /> : <Spinner />}

      <div className="card">
        <h2>Período {targetPeriod?.year}</h2>
        <div className="row">
          <button
            className="primary"
            onClick={markValidated}
            disabled={!targetPeriod || Boolean(result?.validation.provisional)}
            title={result?.validation.provisional
              ? 'Hay conciliaciones fallidas: no se puede marcar como validado.'
              : 'Marca el período como validado.'}
          >
            Marcar período como validado
          </button>
          <span className="muted" style={{ fontSize: 12 }}>
            {targetPeriod?.validated
              ? 'El período está marcado como validado.'
              : 'El período está en borrador. Los borradores descuadrados se guardan con '
                + 'alerta pero no se pueden validar ni emitir como reportes definitivos.'}
          </span>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2>Escenarios</h2>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Nombre</th>
                  <th style={{ width: 90 }}>Base</th>
                  <th style={{ width: 110 }}>Períodos</th>
                  <th style={{ width: 150 }} />
                </tr>
              </thead>
              <tbody>
                {scenarios.map((item) => (
                  <tr key={item.id}>
                    <td>{item.name}</td>
                    <td>{item.is_base ? 'Sí' : 'No'}</td>
                    <td>{item.periods.map((period) => period.year).join(', ')}</td>
                    <td>
                      <div className="row" style={{ gap: 6 }}>
                        <button className="small" onClick={() => selectScenario(item.id)}>
                          Usar
                        </button>
                        {item.is_base ? null : (
                          <button className="danger small" onClick={() => removeScenario(item.id)}>
                            Eliminar
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="footnote">
            El caso base se conserva siempre: duplíquelo desde la barra superior para hacer
            demostraciones con cambios aislados.
          </p>
        </div>

        <div className="card">
          <h2>Agregar un período nuevo</h2>
          <div className="row">
            <label>
              Año
              <input
                value={newYear}
                onChange={(event) => setNewYear(event.target.value)}
                style={{ width: 90, marginLeft: 6 }}
              />
            </label>
            <label>
              Tipo
              <select
                value={inputType}
                onChange={(event) => setInputType(event.target.value)}
                style={{ marginLeft: 6 }}
              >
                {Object.entries(meta?.input_types ?? {}).map(([key, label]) => (
                  <option key={key} value={key}>{label}</option>
                ))}
              </select>
            </label>
          </div>
          <div className="row" style={{ marginTop: 8 }}>
            <label>
              <input
                type="checkbox"
                checked={copyAccounts}
                onChange={(event) => setCopyAccounts(event.target.checked)}
              />{' '}
              Copiar las cuentas del año anterior sin importes
            </label>
            <label>
              <input
                type="checkbox"
                checked={loadRetained}
                onChange={(event) => setLoadRetained(event.target.checked)}
              />{' '}
              Cargar las utilidades retenidas del cierre anterior
            </label>
          </div>
          <div className="row" style={{ marginTop: 10 }}>
            <button className="primary" onClick={createPeriod} disabled={!scenario}>
              Crear período
            </button>
          </div>
        </div>
      </div>

      <div className="card">
        <h2>Bitácora de auditoría</h2>
        <p className="hint">
          Cambios de cuentas, saldos y parametrización, con valor anterior y nuevo.
        </p>
        <div className="table-wrap" style={{ maxHeight: 420 }}>
          <table>
            <thead>
              <tr>
                <th style={{ width: 170 }}>Fecha</th>
                <th style={{ width: 140 }}>Entidad</th>
                <th style={{ width: 120 }}>Acción</th>
                <th style={{ width: 100 }}>Campo</th>
                <th>Anterior → Nuevo</th>
                <th>Contexto</th>
              </tr>
            </thead>
            <tbody>
              {audit.map((row) => (
                <tr key={row.id}>
                  <td style={{ fontSize: 12 }}>{String(row.at).replace('T', ' ').slice(0, 19)}</td>
                  <td style={{ fontSize: 12 }}>{row.entity} {row.entity_id ?? ''}</td>
                  <td style={{ fontSize: 12 }}>{row.action}</td>
                  <td style={{ fontSize: 12 }}>{row.field ?? '—'}</td>
                  <td className="formula">
                    {row.old_value ?? '—'} → {row.new_value ?? '—'}
                  </td>
                  <td className="muted" style={{ fontSize: 12 }}>{row.context ?? ''}</td>
                </tr>
              ))}
              {!audit.length
                ? <tr><td colSpan={6} className="muted">Sin movimientos registrados.</td></tr>
                : null}
            </tbody>
          </table>
        </div>
      </div>

      {meta ? (
        <div className="card">
          <h2>Políticas de cálculo aplicadas</h2>
          <div className="table-scroll">
            <table>
              <tbody>
                {Object.entries(meta.politicas).map(([key, value]) => (
                  <tr key={key}>
                    <td style={{ width: 180 }}>{key}</td>
                    <td>{value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </>
  );
}

import { useCallback, useEffect, useState } from 'react';
import { ApiError, BalanceRow, BalancesPayload, RowError, api } from '../api';
import { AccountPicker } from '../components/AccountPicker';
import { DataGrid, GridRowPayload } from '../components/DataGrid';
import {
  Alert, CellLegend, ExportButtons, Kpi, PageHead, Spinner,
} from '../components/common';
import { ValidationPanel } from '../components/ValidationPanel';
import { formatIncomeMoney } from '../format';
import { useApp } from '../state';
import { Parameters } from './Parameters';

export function Capture() {
  const { targetPeriod, scenario, reload, reloadScenarios, reportSave, meta } = useApp();
  const [payload, setPayload] = useState<BalancesPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [showPicker, setShowPicker] = useState(false);

  const load = useCallback(async () => {
    if (!targetPeriod) { setPayload(null); setLoading(false); return; }
    setLoading(true);
    try {
      setPayload(await api.balances(targetPeriod.id));
      setError(null);
    } catch (exception) {
      setError(exception instanceof ApiError ? exception.message : String(exception));
    } finally {
      setLoading(false);
    }
  }, [targetPeriod]);

  useEffect(() => { void load(); }, [load]);

  const onSave = useCallback(async (
    rows: GridRowPayload[], context: string,
  ): Promise<RowError[]> => {
    if (!targetPeriod) return [{ message: 'No hay período seleccionado.' }];
    reportSave('guardando');
    try {
      await api.putBalances(targetPeriod.id, rows, context);
      reportSave('guardado');
      await Promise.all([load(), reload(), reloadScenarios()]);
      return [];
    } catch (exception) {
      if (exception instanceof ApiError) {
        reportSave('error', exception.message);
        return exception.rowErrors.length
          ? exception.rowErrors
          : [{ message: exception.message }];
      }
      reportSave('error', String(exception));
      return [{ message: String(exception) }];
    }
  }, [load, reload, reloadScenarios, reportSave, targetPeriod]);

  const onRemove = useCallback(async (row: BalanceRow) => {
    if (!targetPeriod) return;
    const ok = window.confirm(
      `Quitar la cuenta ${row.code} — ${row.display_name} del período `
      + `${targetPeriod.year}.\n\nSe recalcularán todos los módulos afectados. `
      + 'La cuenta permanece en el catálogo. ¿Confirmar?',
    );
    if (!ok) return;
    reportSave('guardando');
    try {
      await api.removeRow(targetPeriod.id, row.code);
      reportSave('guardado');
      setNotice(`Fila ${row.code} quitada del período y módulos recalculados.`);
      await Promise.all([load(), reload(), reloadScenarios()]);
    } catch (exception) {
      reportSave('error', exception instanceof ApiError
        ? exception.message : String(exception));
    }
  }, [load, reload, reloadScenarios, reportSave, targetPeriod]);

  if (!targetPeriod) {
    return (
      <>
        <PageHead title="Captura de datos" />
        <Alert level="aviso" title="Sin período">
          Seleccione un escenario y un período en la barra superior.
        </Alert>
      </>
    );
  }

  const trial = payload?.validation?.checks.find((check) => check.key === 'balanza');
  const effective = payload?.effective_totals;
  const totals = effective ?? payload?.totals;
  const isTrialBalance = targetPeriod.input_type === 'balanza_precierre';

  return (
    <>
      <PageHead
        title={`Captura de datos · ${targetPeriod.year}`}
        description={
          `${targetPeriod.input_type_label}. Cada edición válida se guarda automáticamente y `
          + 'recalcula todos los módulos. No hay botón Guardar: el estado de guardado se '
          + 'muestra en la barra superior.'
        }
      >
        <ExportButtons module="captura" />
      </PageHead>

      {error ? <Alert level="error" title="Error">{error}</Alert> : null}
      {notice ? (
        <Alert level="ok" title="Cambio aplicado">
          {notice} <button className="ghost small" onClick={() => setNotice(null)}>Ocultar</button>
        </Alert>
      ) : null}

      <div className="grid-3">
        <Kpi testId="kpi-cuentas" label="Cuentas en el período"
             value={String(payload?.totals.cuentas ?? 0)} />
        <Kpi testId="kpi-debe" label="Suma del Debe" value={formatIncomeMoney(totals?.debe)} />
        <Kpi testId="kpi-haber" label="Suma del Haber" value={formatIncomeMoney(totals?.haber)} />
        <Kpi testId="kpi-diferencia"
             label={isTrialBalance ? 'Diferencia Debe − Haber' : 'Diferencia (informativa)'}
             value={formatIncomeMoney(totals?.diferencia)}
             sub={isTrialBalance
               ? (trial?.status === 'ok' ? 'La balanza cuadra' : 'Debe = Haber no se cumple')
               : 'En períodos cerrados se valida Activos = Pasivos + Capital'} />
      </div>

      {isTrialBalance && effective && (Number(effective.isr_efectivo_debe) !== 0
        || Number(effective.isr_referencia_debe) !== 0 || Number(effective.isr_referencia_haber) !== 0) ? (
        <p className="hint">
          La balanza efectiva incluye un único débito de ISR calculado de{' '}
          {formatIncomeMoney(effective.isr_efectivo_debe)}. La fila histórica de ISR es
          de referencia. Registre la contrapartida del devengo o pago en la cuenta que corresponda.
        </p>
      ) : null}
      {isTrialBalance && trial?.status === 'error' ? (
        <Alert level="error" title="Balanza descuadrada">
          Diferencia de {formatIncomeMoney(totals?.diferencia)}. Los datos quedan guardados
          como borrador y los reportes se marcan como provisionales.
        </Alert>
      ) : null}

      <div className="card">
        <div className="row" style={{ justifyContent: 'space-between', marginBottom: 8 }}>
          <h2>Balanza editable</h2>
          <button className="primary" onClick={() => setShowPicker((current) => !current)}>
            + Agregar cuenta
          </button>
        </div>

        {showPicker ? (
          <AccountPicker
            periodId={targetPeriod.id}
            onClose={() => setShowPicker(false)}
            onDone={async (message) => {
              setNotice(message);
              await Promise.all([load(), reload(), reloadScenarios()]);
            }}
          />
        ) : null}

        {loading && !payload ? <Spinner /> : null}
        {payload ? (
          <DataGrid
            rows={payload.rows}
            buckets={meta?.report_buckets ?? payload.buckets}
            onSave={onSave}
            onRemove={onRemove}
          />
        ) : null}
        <CellLegend />
      </div>

      <Parameters onChanged={async (message) => {
        setNotice(message);
        await Promise.all([load(), reload(), reloadScenarios()]);
      }} />

      {payload?.validation ? <ValidationPanel validation={payload.validation} /> : null}

      <p className="footnote">
        Escenario activo: {scenario?.name}. Un dato faltante no es lo mismo que cero: una
        cuenta que no está en el período se considera no suministrada; una celda vacía se
        guarda como cero.
      </p>
    </>
  );
}

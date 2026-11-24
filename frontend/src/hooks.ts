import { useCallback, useEffect, useState } from 'react';
import { ApiError, BalanceRow, RowError, api } from './api';
import { toNumber } from './format';
import { useApp } from './state';

/** Índice de saldos del período objetivo, por código de cuenta. */
export function useBalanceIndex() {
  const { targetPeriod, result } = useApp();
  const [index, setIndex] = useState<Record<string, BalanceRow>>({});
  const [loaded, setLoaded] = useState(false);

  const load = useCallback(async (): Promise<Record<string, BalanceRow>> => {
    if (!targetPeriod) { setIndex({}); setLoaded(true); return {}; }
    const payload = await api.balances(targetPeriod.id);
    const next: Record<string, BalanceRow> = {};
    payload.rows.forEach((row) => { next[row.code] = row; });
    setIndex(next);
    setLoaded(true);
    return next;
  }, [targetPeriod]);

  // Se recarga cuando cambia el período o cuando el motor recalcula.
  useEffect(() => { void load(); }, [load, result?.meta.calculado_en]);

  return { index, loaded, reloadIndex: load };
}

/**
 * Edición directa de una partida del estado de resultados o del balance.
 * Convierte el importe de presentación al lado contable que corresponde y lo
 * guarda en el mismo registro de captura: nunca duplica datos.
 */
export function useStatementEdit() {
  const { meta, targetPeriod, reload, reportSave } = useApp();
  const { index, reloadIndex } = useBalanceIndex();

  const edit = useCallback(async (code: string, value: string): Promise<RowError[]> => {
    if (!targetPeriod) return [{ message: 'No hay período seleccionado.' }];
    // Si el índice aún no terminó de cargar, se consulta antes de rechazar.
    let row = index[code];
    if (!row) row = (await reloadIndex())[code];
    if (!row) {
      return [{ code, message: 'La cuenta no está agregada al período. Agréguela en Captura.' }];
    }
    if (row.readonly) {
      return [{ code, message: row.readonly_reason ?? 'La partida es calculada.' }];
    }
    const debitSide = (meta?.debit_side_buckets ?? []).includes(row.report_bucket ?? '');
    const amount = toNumber(value) ?? 0;
    const payload = debitSide
      ? (amount >= 0
          ? { code, debit: value, credit: '0' }
          : { code, debit: '0', credit: String(-amount) })
      : (amount >= 0
          ? { code, debit: '0', credit: value }
          : { code, debit: String(-amount), credit: '0' });

    reportSave('guardando');
    try {
      await api.putBalances(targetPeriod.id, [payload],
        'edición directa desde un estado financiero');
      reportSave('guardado');
      await Promise.all([reload(), reloadIndex()]);
      return [];
    } catch (exception) {
      if (exception instanceof ApiError) {
        reportSave('error', exception.message);
        const rowErrors = exception.rowErrors;
        return rowErrors.length ? rowErrors : [{ code, message: exception.message }];
      }
      reportSave('error', String(exception));
      return [{ code, message: String(exception) }];
    }
  }, [index, meta, reload, reloadIndex, reportSave, targetPeriod]);

  return { edit, index };
}

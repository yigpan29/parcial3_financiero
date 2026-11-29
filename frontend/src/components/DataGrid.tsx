import { useCallback, useMemo, useRef, useState } from 'react';
import { BalanceRow, RowError } from '../api';
import { formatMoney, isNumericInput, normalizeInput, toNumber } from '../format';

export type Field = 'debit' | 'credit';

export type GridRowPayload = {
  code: string;
  debit: string;
  credit: string;
};

interface Props {
  rows: BalanceRow[];
  onSave: (payload: GridRowPayload[], context: string) => Promise<RowError[]>;
  onRemove: (row: BalanceRow) => void;
  buckets: Record<string, string>;
}

const CODE_PATTERN = /^[1-6](\.\d{1,2})+$/;

function cellKey(code: string, field: Field) {
  return `${code}:${field}`;
}

export function DataGrid({ rows, onSave, onRemove, buckets }: Props) {
  const [query, setQuery] = useState('');
  const [groupFilter, setGroupFilter] = useState('');
  const [sort, setSort] = useState<{ key: string; dir: 1 | -1 }>({ key: 'code', dir: 1 });
  const [cursor, setCursor] = useState<{ row: number; field: Field } | null>(null);
  const [anchor, setAnchor] = useState<number | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [kept, setKept] = useState<Record<string, string>>({});
  const [saved, setSaved] = useState<Record<string, number>>({});
  const inputs = useRef<Record<string, HTMLInputElement | null>>({});

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const filtered = rows.filter((row) => {
      if (groupFilter && row.root !== groupFilter) return false;
      if (!needle) return true;
      // Se busca por código, nombre original y nombre usado en Altamira.
      return `${row.code} ${row.name} ${row.alias ?? ''}`.toLowerCase().includes(needle);
    });
    const direction = sort.dir;
    const sorted = [...filtered].sort((a, b) => {
      if (sort.key === 'name') return a.name.localeCompare(b.name, 'es') * direction;
      if (sort.key === 'debit' || sort.key === 'credit') {
        return ((toNumber(a[sort.key]) ?? 0) - (toNumber(b[sort.key]) ?? 0)) * direction;
      }
      const left = a.code.split('.').map(Number);
      const right = b.code.split('.').map(Number);
      for (let index = 0; index < Math.max(left.length, right.length); index += 1) {
        const diff = (left[index] ?? -1) - (right[index] ?? -1);
        if (diff !== 0) return diff * direction;
      }
      return 0;
    });
    return sorted;
  }, [rows, query, groupFilter, sort]);

  const totals = useMemo(() => {
    let debit = 0;
    let credit = 0;
    visible.forEach((row) => {
      debit += toNumber(row.debit) ?? 0;
      credit += toNumber(row.credit) ?? 0;
    });
    return { debit, credit, difference: debit - credit };
  }, [visible]);

  const focusCell = useCallback((rowIndex: number, field: Field) => {
    const row = visible[rowIndex];
    if (!row) return;
    const element = inputs.current[cellKey(row.code, field)];
    element?.focus();
    element?.select();
  }, [visible]);

  const applyErrors = useCallback((rowErrors: RowError[], fallbackField: Field) => {
    if (!rowErrors.length) return;
    const next: Record<string, string> = {};
    rowErrors.forEach((error) => {
      if (!error.code) return;
      const field = (error.field === 'credit' ? 'credit' : fallbackField) as Field;
      next[cellKey(error.code, field)] = error.message;
    });
    setErrors((current) => ({ ...current, ...next }));
  }, []);

  const save = useCallback(async (
    payload: GridRowPayload[], context: string, field: Field,
  ) => {
    const rowErrors = await onSave(payload, context);
    if (rowErrors.length) {
      applyErrors(rowErrors, field);
      const keep: Record<string, string> = {};
      payload.forEach((row) => { keep[cellKey(row.code, field)] = row[field]; });
      setKept((current) => ({ ...current, ...keep }));
      return false;
    }
    setErrors((current) => {
      const next = { ...current };
      payload.forEach((row) => {
        delete next[cellKey(row.code, 'debit')];
        delete next[cellKey(row.code, 'credit')];
      });
      return next;
    });
    setKept((current) => {
      const next = { ...current };
      payload.forEach((row) => {
        delete next[cellKey(row.code, 'debit')];
        delete next[cellKey(row.code, 'credit')];
      });
      return next;
    });
    const stamp = Date.now();
    setSaved((current) => {
      const next = { ...current };
      payload.forEach((row) => { next[cellKey(row.code, field)] = stamp; });
      return next;
    });
    return true;
  }, [applyErrors, onSave]);

  const commit = useCallback(async (rowIndex: number, field: Field, raw: string) => {
    const row = visible[rowIndex];
    if (!row) return;
    setEditing(false);
    if (!isNumericInput(raw)) {
      setErrors((current) => ({
        ...current,
        [cellKey(row.code, field)]: 'El valor debe ser numérico. Se conserva lo escrito.',
      }));
      setKept((current) => ({ ...current, [cellKey(row.code, field)]: raw }));
      return;
    }
    const value = normalizeInput(raw);
    if ((toNumber(value) ?? 0) === (toNumber(row[field]) ?? 0)) {
      setErrors((current) => {
        const next = { ...current };
        delete next[cellKey(row.code, field)];
        return next;
      });
      setKept((current) => {
        const next = { ...current };
        delete next[cellKey(row.code, field)];
        return next;
      });
      return;
    }
    const payload: GridRowPayload = {
      code: row.code,
      debit: field === 'debit' ? value : row.debit,
      credit: field === 'credit' ? value : row.credit,
    };
    await save([payload], `edicion de celda ${field} en ${row.code}`, field);
  }, [save, visible]);

  const handlePaste = useCallback(async (
    event: React.ClipboardEvent, rowIndex: number, field: Field,
  ) => {
    const text = event.clipboardData.getData('text/plain');
    if (!text || (!text.includes('\t') && !text.includes('\n'))) return;
    event.preventDefault();

    const matrix = text.replace(/\r/g, '').split('\n')
      .filter((line) => line.trim() !== '')
      .map((line) => line.split('\t'));
    if (!matrix.length) return;

    const byCode = CODE_PATTERN.test(matrix[0][0].trim());
    const payload: GridRowPayload[] = [];
    const invalid: RowError[] = [];

    matrix.forEach((cells, offset) => {
      if (byCode) {
        const code = cells[0].trim();
        const row = rows.find((candidate) => candidate.code === code);
        if (!row) {
          invalid.push({ row: offset + 1, code, message: 'La cuenta no está en el período.' });
          return;
        }
        const debit = cells[1] !== undefined && cells[1].trim() !== ''
          ? cells[1] : row.debit;
        const credit = cells[2] !== undefined && cells[2].trim() !== ''
          ? cells[2] : row.credit;
        if (!isNumericInput(String(debit)) || !isNumericInput(String(credit))) {
          invalid.push({ row: offset + 1, code, message: 'Importe no numérico en la fila pegada.' });
          return;
        }
        payload.push({
          code,
          debit: normalizeInput(String(debit)),
          credit: normalizeInput(String(credit)),
        });
        return;
      }
      const target = visible[rowIndex + offset];
      if (!target) {
        invalid.push({ row: offset + 1, message: 'El rango pegado excede las filas visibles.' });
        return;
      }
      const values: Record<Field, string> = { debit: target.debit, credit: target.credit };
      const order: Field[] = field === 'debit' ? ['debit', 'credit'] : ['credit'];
      cells.forEach((cell, columnOffset) => {
        const column = order[columnOffset];
        if (!column) return;
        if (!isNumericInput(cell)) {
          invalid.push({
            row: offset + 1, code: target.code,
            message: `Importe no numérico: "${cell.trim()}"`,
          });
          return;
        }
        values[column] = normalizeInput(cell);
      });
      if (target.readonly) {
        invalid.push({
          row: offset + 1, code: target.code,
          message: 'El ISR es calculado y no admite edición.',
        });
        return;
      }
      payload.push({ code: target.code, debit: values.debit, credit: values.credit });
    });

    if (invalid.length) {
      applyErrors(invalid, field);
      window.alert(
        `No se guardó ninguna fila del rango pegado. Errores:\n\n${
          invalid.map((error) => `· fila ${error.row ?? '?'} ${error.code ?? ''}: ${error.message}`)
            .join('\n')}`,
      );
      return;
    }
    await save(payload, `pegado de ${payload.length} filas`, field);
  }, [applyErrors, rows, save, visible]);

  const clearSelection = useCallback(async (field: Field) => {
    if (cursor === null) return;
    const from = Math.min(anchor ?? cursor.row, cursor.row);
    const to = Math.max(anchor ?? cursor.row, cursor.row);
    const payload: GridRowPayload[] = [];
    for (let index = from; index <= to; index += 1) {
      const row = visible[index];
      if (!row || row.readonly) continue;
      payload.push({
        code: row.code,
        debit: field === 'debit' ? '0' : row.debit,
        credit: field === 'credit' ? '0' : row.credit,
      });
    }
    if (!payload.length) return;
    await save(payload, `limpieza de ${payload.length} celdas`, field);
  }, [anchor, cursor, save, visible]);

  const onKeyDown = useCallback(async (
    event: React.KeyboardEvent<HTMLInputElement>, rowIndex: number, field: Field,
  ) => {
    const row = visible[rowIndex];
    if (!row) return;

    if (event.key === 'Escape') {
      event.preventDefault();
      setEditing(false);
      setDraft('');
      return;
    }
    if (event.key === 'Enter') {
      event.preventDefault();
      await commit(rowIndex, field, editing ? draft : String(row[field]));
      focusCell(Math.min(rowIndex + 1, visible.length - 1), field);
      return;
    }
    if (event.key === 'F2' && !editing) {
      event.preventDefault();
      setEditing(true);
      setDraft(String(row[field]));
      return;
    }
    if (event.key === 'Tab') {
      if (editing) await commit(rowIndex, field, draft);
      return;
    }
    if (!editing && (event.key === 'Delete' || event.key === 'Backspace')) {
      event.preventDefault();
      await clearSelection(field);
      return;
    }
    if (!editing && event.key.startsWith('Arrow')) {
      event.preventDefault();
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        const next = event.key === 'ArrowDown'
          ? Math.min(rowIndex + 1, visible.length - 1)
          : Math.max(rowIndex - 1, 0);
        if (event.shiftKey) setAnchor((current) => current ?? rowIndex);
        else setAnchor(next);
        focusCell(next, field);
      } else {
        const nextField: Field = event.key === 'ArrowRight' ? 'credit' : 'debit';
        setAnchor(rowIndex);
        focusCell(rowIndex, nextField);
      }
      return;
    }
    if (!editing && event.key.length === 1 && /[\d.,()-]/.test(event.key)) {
      setEditing(true);
      setDraft(event.key);
      event.preventDefault();
    }
  }, [clearSelection, commit, draft, editing, focusCell, visible]);

  const selection = cursor === null ? null : {
    from: Math.min(anchor ?? cursor.row, cursor.row),
    to: Math.max(anchor ?? cursor.row, cursor.row),
  };

  const renderCell = (row: BalanceRow, rowIndex: number, field: Field) => {
    const key = cellKey(row.code, field);
    const active = cursor?.row === rowIndex && cursor.field === field;
    const error = errors[key];
    const keptValue = kept[key];
    const value = active && editing
      ? draft
      : keptValue ?? formatMoney(row[field], '0.00');
    if (row.readonly) {
      return (
        <td className="num calc-cell" title={row.readonly_reason ?? undefined}>
          {formatMoney(row[field], '0.00')}
        </td>
      );
    }
    return (
      <td
        className={[
          'num', 'input-cell',
          error ? 'cell-error' : '',
          saved[key] ? 'cell-saved' : '',
        ].filter(Boolean).join(' ')}
      >
        <input
          className="cell-input"
          ref={(element) => { inputs.current[key] = element; }}
          value={value}
          aria-label={`${field === 'debit' ? 'Debe' : 'Haber'} de ${row.display_name}`}
          aria-invalid={Boolean(error)}
          onFocus={() => {
            setCursor({ row: rowIndex, field });
            setAnchor((current) => (current === null ? rowIndex : current));
          }}
          onDoubleClick={() => { setEditing(true); setDraft(String(row[field])); }}
          onChange={(event) => { setEditing(true); setDraft(event.target.value); }}
          onBlur={() => {
            if (editing) void commit(rowIndex, field, draft);
          }}
          onKeyDown={(event) => { void onKeyDown(event, rowIndex, field); }}
          onPaste={(event) => { void handlePaste(event, rowIndex, field); }}
        />
        {error ? <span className="cell-msg">{error}</span> : null}
      </td>
    );
  };

  const sortBy = (key: string) => setSort((current) => (
    current.key === key ? { key, dir: current.dir === 1 ? -1 : 1 } : { key, dir: 1 }
  ));

  return (
    <div>
      <div className="row" style={{ marginBottom: 10 }}>
        <input
          placeholder="Buscar por código, nombre original o nombre de Altamira"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          // Ancho suficiente para leer el texto de ayuda completo; se reduce en pantallas angostas.
          style={{ minWidth: 'min(360px, 100%)', flex: '0 1 380px' }}
          title="Buscar por código, nombre original o nombre de Altamira"
          aria-label="Buscar cuenta"
        />
        <select
          value={groupFilter}
          onChange={(event) => setGroupFilter(event.target.value)}
          aria-label="Filtrar por grupo"
        >
          <option value="">Todos los grupos</option>
          <option value="1">1 · Activos</option>
          <option value="2">2 · Pasivos</option>
          <option value="3">3 · Capital</option>
          <option value="4">4 · Ingresos</option>
          <option value="5">5 · Costos</option>
          <option value="6">6 · Gastos</option>
        </select>
        <span className="muted" style={{ fontSize: 12 }}>
          {visible.length} de {rows.length} cuentas
          {selection && selection.to > selection.from
            ? ` · ${selection.to - selection.from + 1} filas seleccionadas`
            : ''}
        </span>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th style={{ width: 92 }}>
                <button className="ghost small" onClick={() => sortBy('code')}>Código</button>
              </th>
              <th>
                <button className="ghost small" onClick={() => sortBy('name')}>Cuenta</button>
              </th>
              <th style={{ width: 150 }}>Rubro</th>
              <th className="num" style={{ width: 150 }}>
                <button className="ghost small" onClick={() => sortBy('debit')}>Debe</button>
              </th>
              <th className="num" style={{ width: 150 }}>
                <button className="ghost small" onClick={() => sortBy('credit')}>Haber</button>
              </th>
              <th className="num" style={{ width: 140 }}>Saldo neto</th>
              <th style={{ width: 130 }}>Estado</th>
              <th style={{ width: 60 }} />
            </tr>
          </thead>
          <tbody>
            {visible.map((row, rowIndex) => {
              const inSelection = selection
                && rowIndex >= selection.from && rowIndex <= selection.to
                && selection.to > selection.from;
              return (
                <tr
                  key={row.code}
                  data-testid={`row-${row.code}`}
                  className={inSelection ? 'selected' : ''}
                >
                  <td className="code">{row.code}</td>
                  <td>
                    {row.name}
                    {/* Nombre usado en Altamira: misma cuenta, segunda línea. */}
                    {row.secondary_name
                      ? <div className="alt-name">{row.secondary_name}</div>
                      : null}
                    {row.generales_con_saldo?.length
                      ? (
                        <div className="cell-msg">
                          {`La cuenta general ${row.generales_con_saldo.join(', ')} también `
                            + 'tiene saldo: revise que el importe no se cuente dos veces.'}
                        </div>
                      )
                      : null}
                    {row.subcuentas_con_saldo?.length
                      ? (
                        <div className="muted" style={{ fontSize: 11 }}>
                          {`Subcuentas con saldo: ${row.subcuentas_con_saldo.join(', ')}`}
                          {row.balance_scope === 'incluye_subcuentas'
                            ? ' · ya incluidas en este saldo, no se vuelven a sumar'
                            : row.balance_scope === 'indeterminado'
                              ? ' · indique el alcance del saldo general'
                              : ' · el saldo general no las incluye'}
                        </div>
                      )
                      : null}
                  </td>
                  <td className="muted" style={{ fontSize: 12 }}>
                    {buckets[row.report_bucket ?? ''] ?? row.report_bucket ?? '—'}
                  </td>
                  {renderCell(row, rowIndex, 'debit')}
                  {renderCell(row, rowIndex, 'credit')}
                  <td className="num calc-cell">{formatMoney(row.net)}</td>
                  <td style={{ fontSize: 12 }}>
                    {!row.mapping_confirmed
                      ? <span className="badge error">Mapeo pendiente</span>
                      : row.readonly
                        ? <span className="badge no_aplica">Calculado</span>
                        : row.kind === 'general'
                          ? <span className="badge aviso">Cuenta general</span>
                          : <span className="badge ok">Válida</span>}
                  </td>
                  <td>
                    <button
                      className="ghost small"
                      title="Quitar la fila del período"
                      onClick={() => onRemove(row)}
                    >
                      Quitar
                    </button>
                  </td>
                </tr>
              );
            })}
            <tr className="total" data-testid="grid-totales">
              <td />
              <td>Totales de lo mostrado</td>
              <td />
              <td className="num">{formatMoney(totals.debit)}</td>
              <td className="num">{formatMoney(totals.credit)}</td>
              <td className={`num ${totals.difference !== 0 ? 'neg' : ''}`}>
                {formatMoney(totals.difference)}
              </td>
              <td colSpan={2} style={{ fontSize: 12 }}>
                {totals.difference === 0 ? 'Debe = Haber' : 'Diferencia exacta mostrada'}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div className="legend">
        <span>Doble clic o F2 para editar · Enter baja · Tab avanza · flechas navegan</span>
        <span>Pegue rangos desde Excel (acepta código + Debe + Haber)</span>
        <span>Shift + flechas selecciona varias filas · Supr limpia la selección</span>
      </div>
    </div>
  );
}

import { Fragment, useMemo, useRef, useState } from 'react';
import type { CSSProperties } from 'react';
import { ReportLine, RowError } from '../api';
import {
  formatMoney, formatSubstitution, isNumericInput, normalizeInput,
} from '../format';

interface Props {
  lines: ReportLine[];
  year: number;
  baseLines?: ReportLine[] | null;
  baseYear?: number | null;
  editable?: boolean;
  onEdit?: (accountCode: string, value: string) => Promise<RowError[]>;
  amountLabel?: string;
  formatAmount?: (amount: ReportLine['amount'], key: string, fallback?: string) => string;
  exactTrace?: boolean;
  formal?: boolean;
}

export function ReportTable({
  lines, year, baseLines, baseYear, editable = false, onEdit, amountLabel,
  formatAmount = (amount, _key, fallback) => formatMoney(amount, fallback), exactTrace = false,
  formal = false,
}: Props) {
  const [selectedKey, setSelectedKey] = useState<string | null>(null);
  const selected = lines.find((line) => line.key === selectedKey);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [savedKey, setSavedKey] = useState<string | null>(null);
  const inputs = useRef<Record<string, HTMLInputElement | null>>({});

  const baseByKey = useMemo(() => {
    const map = new Map<string, ReportLine>();
    (baseLines ?? []).forEach((line) => map.set(line.key, line));
    return map;
  }, [baseLines]);
  const selectedBase = selectedKey ? baseByKey.get(selectedKey) : undefined;
  // Reserve room for the longest displayed amount before placing editable inputs.
  const amountWidth = (rows: ReportLine[]) => Math.max(11, ...rows.map((line) =>
    formatAmount(line.amount, line.key, '0.00').length));
  const statementWidths = formal ? {
    '--target-width': `${amountWidth(lines)}ch`,
    '--base-width': baseLines ? `${amountWidth(baseLines)}ch` : '0ch',
  } as CSSProperties : undefined;

  const editableKeys = useMemo(
    () => lines.filter((line) => line.editable && line.account_code).map((line) => line.key),
    [lines],
  );

  const commit = async (line: ReportLine, raw: string) => {
    if (!onEdit || !line.account_code) return;
    const key = line.key;
    if (!isNumericInput(raw)) {
      setErrors((current) => ({
        ...current, [key]: 'El valor debe ser numérico. Se conserva lo escrito.',
      }));
      return;
    }
    const value = normalizeInput(raw);
    if (value === normalizeInput(formatAmount(line.amount, key, '0.00'))
        || value === String(line.amount ?? '0')) {
      setErrors((current) => { const next = { ...current }; delete next[key]; return next; });
      setDrafts((current) => { const next = { ...current }; delete next[key]; return next; });
      return;
    }
    const rowErrors = await onEdit(line.account_code, value);
    if (rowErrors.length) {
      setErrors((current) => ({
        ...current, [key]: rowErrors.map((error) => error.message).join(' · '),
      }));
      return;
    }
    setErrors((current) => { const next = { ...current }; delete next[key]; return next; });
    setDrafts((current) => { const next = { ...current }; delete next[key]; return next; });
    setSavedKey(key);
  };

  const moveTo = (fromKey: string, delta: number) => {
    const index = editableKeys.indexOf(fromKey);
    const next = editableKeys[index + delta];
    if (!next) return;
    inputs.current[next]?.focus();
    inputs.current[next]?.select();
  };

  const trace = selected ? (
    <div className="trace" data-testid="trace">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <strong>{selected.label}</strong>
        <button className="ghost small" onClick={() => setSelectedKey(null)}>Cerrar</button>
      </div>
      <div>Importe: {selected.amount === null ? 'N/D' : formatAmount(selected.amount, selected.key)}</div>
      {selected.formula ? <div className="formula">Fórmula: {selected.formula}</div> : null}
      {selected.substitution ? (
        <div className="formula">
          Sustitución: {formatSubstitution(selected.substitution, selected.amount, exactTrace)}
        </div>
      ) : null}
      {selected.sources.length ? <div className="formula">Cuentas fuente: {selected.sources.join(', ')}</div> : null}
      {selected.note ? <div className="muted">{selected.note}</div> : null}
      {formal && selectedBase?.substitution && (
        <div className="formula">
          Sustitución {baseYear}: {formatSubstitution(selectedBase.substitution, selectedBase.amount, exactTrace)}
        </div>
      )}
      <div className="muted" style={{ fontSize: 11 }}>
        {selected.editable
          ? 'Celda de entrada: se guarda en el registro de captura del período.'
          : 'Resultado derivado: solo lectura.'}
      </div>
    </div>
  ) : null;

  return (
    <div>
      <div className={formal ? 'statement-table' : 'table-wrap'}>
        <table style={statementWidths}>
          <thead>
            <tr>
              <th scope="col">Concepto</th>
              {baseLines ? <th scope="col" className="num prior-period" style={formal ? undefined : { width: 160 }}>{baseYear}</th> : null}
              <th scope="col" className="num" style={formal ? undefined : { width: 170 }}>{amountLabel ?? year}</th>
              <th scope="col" className="statement-actions" style={formal ? undefined : { width: 54 }} />
            </tr>
          </thead>
          <tbody>
            {lines.map((line) => {
              const base = baseByKey.get(line.key);
              const isEditable = editable && line.editable && Boolean(line.account_code);
              const draft = drafts[line.key];
              const error = errors[line.key];
              return (
                <Fragment key={line.key}>
                <tr
                  data-testid={`line-${line.key}`}
                  data-kind={line.kind}
                  className={line.kind === 'grupo' ? 'grupo'
                    : line.kind === 'total' ? 'total'
                    : line.kind === 'subtotal' ? 'subtotal' : ''}
                >
                  <td className={formal && line.level > 0 ? 'statement-indent' : undefined}
                      style={formal ? undefined : { paddingLeft: 10 + line.level * 16 }}>
                    {line.label}
                    {/* Nombre usado en Altamira: misma cuenta, segunda línea. */}
                    {line.secondary_label
                      ? <div className="alt-name">{line.secondary_label}</div>
                      : null}
                    {line.note && !formal
                      ? <div className="muted" style={{ fontSize: 11 }}>{line.note}</div>
                      : null}
                    {error ? <div className="cell-msg">{error}</div> : null}
                  </td>
                  {baseLines ? (
                    <td className="num calc-cell">
                      {base && base.amount !== null
                        ? formatAmount(base.amount, line.key)
                        : line.kind === 'grupo' ? '' : <span className="nd">N/D</span>}
                    </td>
                  ) : null}
                  {isEditable ? (
                    <td
                      data-testid="line-amount"
                      className={`num input-cell ${error ? 'cell-error' : ''} ${
                        savedKey === line.key ? 'cell-saved' : ''}`}
                    >
                      <input
                        className="cell-input"
                        ref={(element) => { inputs.current[line.key] = element; }}
                        aria-label={`Importe de ${line.label}`}
                        title={formal ? formatAmount(line.amount, line.key, '0.00') : undefined}
                        value={draft ?? formatAmount(line.amount, line.key, '0.00')}
                        onChange={(event) => setDrafts((current) => ({
                          ...current, [line.key]: event.target.value,
                        }))}
                        onBlur={() => {
                          if (drafts[line.key] !== undefined) {
                            void commit(line, drafts[line.key]);
                          }
                        }}
                        onKeyDown={(event) => {
                          if (event.key === 'Enter') {
                            event.preventDefault();
                            void commit(line, drafts[line.key] ?? String(line.amount ?? '0'));
                            moveTo(line.key, 1);
                          }
                          if (event.key === 'Escape') {
                            setDrafts((current) => {
                              const next = { ...current };
                              delete next[line.key];
                              return next;
                            });
                          }
                          if (event.key === 'ArrowDown') { event.preventDefault(); moveTo(line.key, 1); }
                          if (event.key === 'ArrowUp') { event.preventDefault(); moveTo(line.key, -1); }
                        }}
                      />
                    </td>
                  ) : (
                    <td
                      data-testid="line-amount"
                      className={`num ${line.kind === 'grupo' ? '' : 'calc-cell'}`}
                    >
                      {line.amount === null
                        ? (line.kind === 'grupo' ? '' : <span className="nd">N/D</span>)
                        : formatAmount(line.amount, line.key)}
                    </td>
                  )}
                  <td className="statement-actions">
                    {line.kind !== 'grupo' ? (
                      <button
                        className="ghost small"
                        title="Ver fórmula y origen de los datos"
                        aria-expanded={formal ? selectedKey === line.key : undefined}
                        onClick={() => setSelectedKey(selectedKey === line.key ? null : line.key)}
                      >
                        ƒ
                      </button>
                    ) : null}
                  </td>
                </tr>
                {formal && selectedKey === line.key ? (
                  <tr className="statement-trace"><td colSpan={baseLines ? 4 : 3}>{trace}</td></tr>
                ) : null}
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>

      {!formal && trace ? <div style={{ marginTop: 10 }}>{trace}</div> : null}
    </div>
  );
}

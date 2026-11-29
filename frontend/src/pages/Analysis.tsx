import { useMemo, useState } from 'react';
import { AnalysisRow } from '../api';
import { CompositionChart, SalesProfitChart, VariationsChart } from '../components/Charts';
import { Alert, ExportButtons, PageHead, ProvisionalBanner, Spinner } from '../components/common';
import { filterAnalysisRows } from '../analysisFilter';
import { formatMoney, formatPercent, toneClass } from '../format';
import { useApp } from '../state';

// Grupos del catálogo (primer dígito del código de cuenta).
const FILTER_GROUPS = [
  { value: '1', label: 'Activos' },
  { value: '2', label: 'Pasivos' },
  { value: '3', label: 'Capital' },
  { value: '4', label: 'Ingresos' },
  { value: '5', label: 'Costos' },
  { value: '6', label: 'Gastos' },
];

function VerticalCell({ value, row }: { value: string | null | undefined; row: AnalysisRow }) {
  if (row.vertical_aplica === false) {
    return <td className="num" title={row.vertical_reason ?? undefined}><span className="nd">N/A</span></td>;
  }
  if (value === null || value === undefined) {
    return <td className="num" title={row.vertical_reason ?? undefined}><span className="nd">N/D</span></td>;
  }
  return <td className="num">{formatPercent(value)}</td>;
}

function AmountCell({ value }: { value: string | null | undefined }) {
  if (value === null || value === undefined) {
    return <td className="num"><span className="nd">N/D</span></td>;
  }
  return <td className="num">{formatMoney(value)}</td>;
}

function AnalysisRowView(
  { row, baseYear, targetYear, testPrefix }:
  { row: AnalysisRow; baseYear: number | null; targetYear: number; testPrefix: string },
) {
  const tone = toneClass(row.tono);
  return (
    <tr
      data-testid={`${testPrefix}-${row.key}`}
      data-tono={row.tono ?? undefined}
      className={row.kind === 'grupo' ? 'grupo'
        : row.kind === 'total' ? 'total'
        : row.kind === 'subtotal' ? 'subtotal'
        : row.kind === 'info' ? 'info-row' : ''}
    >
      <td style={{ paddingLeft: 10 + row.level * 16 }}>
        {row.label}
        {/* Nombre usado en el PDF de Altamira o cuenta del catálogo. */}
        {row.secondary_label || row.catalog_label
          ? <div className="alt-name">{row.secondary_label || row.catalog_label}</div>
          : null}
        {row.solo_en ? (
          <span className="badge aviso" style={{ marginLeft: 6 }}>
            solo en {row.solo_en === 'base' ? baseYear : targetYear}
          </span>
        ) : null}
        {row.variacion_nota ? (
          <div className="muted" style={{ fontSize: 11 }}>{row.variacion_nota}</div>
        ) : row.variacion_reason ? (
          <div className="muted" style={{ fontSize: 11 }}>{row.variacion_reason}</div>
        ) : null}
      </td>
      {row.kind === 'grupo' ? <td colSpan={6} /> : (
        <>
          <AmountCell value={row.amount_base} />
          <AmountCell value={row.amount_target} />
          <td className={`num ${tone}`}>
            {row.variacion_absoluta === null || row.variacion_absoluta === undefined
              ? <span className="nd">N/D</span>
              : formatMoney(row.variacion_absoluta)}
          </td>
          <td className={`num ${tone}`}>
            {row.variacion_relativa === null || row.variacion_relativa === undefined
              ? <span className="nd">N/D</span>
              : formatPercent(row.variacion_relativa)}
          </td>
          <VerticalCell value={row.vertical_base} row={row} />
          <VerticalCell value={row.vertical_target} row={row} />
        </>
      )}
    </tr>
  );
}

function TableHead({ baseYear, targetYear }: { baseYear: number | null; targetYear: number }) {
  return (
    <thead>
      <tr>
        <th>Concepto</th>
        <th className="num" style={{ width: 130 }}>{baseYear}</th>
        <th className="num" style={{ width: 130 }}>{targetYear}</th>
        <th className="num" style={{ width: 130 }}>Variación absoluta</th>
        <th className="num" style={{ width: 110 }}>Variación %</th>
        <th className="num" style={{ width: 110 }}>Vertical {baseYear}</th>
        <th className="num" style={{ width: 110 }}>Vertical {targetYear}</th>
      </tr>
    </thead>
  );
}

function RowsTable(
  { rows, baseYear, targetYear, filter, filterLabel, testId }:
  {
    rows: AnalysisRow[]; baseYear: number | null; targetYear: number; filter: string;
    filterLabel: string; testId: string;
  },
) {
  // El filtro solo decide qué filas se ven; los importes no se recalculan.
  const filtered = useMemo(() => filterAnalysisRows(rows, filter), [rows, filter]);

  if (!filtered.hasMatches) {
    return (
      <p className="muted" data-testid={`${testId}-sin-cuentas`}>
        Este estado no tiene cuentas del grupo «{filterLabel}». Seleccione «Todas las cuentas»
        para verlo completo.
      </p>
    );
  }

  return (
    <>
      <div className="table-wrap" data-testid={testId}>
        <table>
          <TableHead baseYear={baseYear} targetYear={targetYear} />
          <tbody>
            {filtered.rows.map((row) => (
              <AnalysisRowView key={row.key} row={row} baseYear={baseYear}
                               targetYear={targetYear} testPrefix="arow" />
            ))}
          </tbody>
        </table>
      </div>
      {filtered.generalTotals.length ? (
        <div className="general-totals" data-testid={`${testId}-totales`}>
          <h3>Totales generales del estado</h3>
          <p className="hint">
            Calculados con todas las cuentas, no solo con las del grupo «{filterLabel}».
          </p>
          <div className="table-wrap">
            <table>
              <TableHead baseYear={baseYear} targetYear={targetYear} />
              <tbody>
                {filtered.generalTotals.map((row) => (
                  <AnalysisRowView key={row.key} row={row} baseYear={baseYear}
                                   targetYear={targetYear} testPrefix="atotal" />
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </>
  );
}

export function Analysis() {
  const { result, loading, targetYear, baseYear } = useApp();
  const [filter, setFilter] = useState('');

  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Análisis horizontal y vertical" />;

  if (!result.analysis) {
    return (
      <>
        <PageHead title="Análisis horizontal y vertical" />
        <Alert level="aviso" title="Falta el período comparativo">
          Seleccione un período de comparación en la barra superior.
        </Alert>
      </>
    );
  }

  const { income_rows, balance_rows, charts, legend } = result.analysis;
  const missing = result.analysis.datos_disponibles?.mensaje;
  const filterLabel = FILTER_GROUPS.find((group) => group.value === filter)?.label ?? '';

  return (
    <>
      <PageHead
        title="Análisis horizontal y vertical"
        description={`${legend.horizontal} ${legend.vertical}`}
      >
        <ExportButtons module="analisis" />
      </PageHead>

      <ProvisionalBanner validation={result.validation} />

      {missing ? (
        <Alert level="aviso" title="Datos insuficientes">{missing}</Alert>
      ) : null}

      <Alert level="aviso" title="Convenciones">
        <ul className="alert-list">
          <li>{legend.base_cero} {legend.base_negativa}</li>
          <li>{legend.contracuentas}</li>
          <li>{legend.colores}</li>
          <li>{legend.upa} {legend.signos}</li>
        </ul>
      </Alert>

      <div className="row" style={{ marginBottom: 12 }}>
        <label>
          Filtrar por grupo
          <select
            id="filtro-grupo"
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
            style={{ marginLeft: 6 }}
          >
            <option value="">Todas las cuentas</option>
            {FILTER_GROUPS.map((group) => (
              <option key={group.value} value={group.value}>{group.value} · {group.label}</option>
            ))}
          </select>
        </label>
        <span className="muted" style={{ fontSize: 12 }}>
          {filter
            ? 'Se muestran solo las cuentas del grupo y los subtotales que las suman; los totales '
              + 'generales del estado aparecen aparte, calculados con todas las cuentas.'
            : 'Se muestran todas las cuentas, subtotales y totales.'}
        </span>
      </div>

      <div className="card">
        <h2>Estado de resultados</h2>
        <RowsTable rows={income_rows} baseYear={baseYear} targetYear={targetYear}
                   filter={filter} filterLabel={filterLabel} testId="tabla-resultados" />
      </div>

      <div className="card">
        <h2>Balance general</h2>
        <RowsTable rows={balance_rows} baseYear={baseYear} targetYear={targetYear}
                   filter={filter} filterLabel={filterLabel} testId="tabla-balance" />
      </div>

      <div className="grid-2">
        <SalesProfitChart data={charts.ventas_utilidad} />
        <CompositionChart data={charts.composicion} baseYear={baseYear}
                          targetYear={targetYear} />
      </div>
      <VariationsChart data={charts.variaciones_relevantes} />
      <p className="footnote">
        Los gráficos usan exactamente los mismos datos que las tablas anteriores. Las variaciones
        relevantes solo incluyen cuentas con datos en ambos años.
      </p>
    </>
  );
}

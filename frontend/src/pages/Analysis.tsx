import { useMemo, useState } from 'react';
import { AnalysisRow } from '../api';
import { CompositionChart, SalesProfitChart, VariationsChart } from '../components/Charts';
import { Alert, ExportButtons, PageHead, ProvisionalBanner, Spinner } from '../components/common';
import { formatMoney, formatPercent } from '../format';
import { useApp } from '../state';

function RowsTable(
  { rows, baseYear, targetYear, filter }:
  { rows: AnalysisRow[]; baseYear: number | null; targetYear: number; filter: string },
) {
  const visible = useMemo(() => {
    if (!filter) return rows;
    return rows.filter((row) => (row.account_code ?? '').startsWith(filter)
      || row.kind !== 'detalle');
  }, [rows, filter]);

  return (
    <div className="table-wrap">
      <table>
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
        <tbody>
          {visible.map((row) => (
            <tr
              key={row.key}
              data-testid={`arow-${row.key}`}
              className={row.kind === 'grupo' ? 'grupo'
                : row.kind === 'total' ? 'total'
                : row.kind === 'subtotal' ? 'subtotal' : ''}
            >
              <td style={{ paddingLeft: 10 + row.level * 16 }}>
                {row.label}
                {/* Nombre usado en Altamira: misma cuenta, segunda línea. */}
                {row.secondary_label
                  ? <div className="alt-name">{row.secondary_label}</div>
                  : null}
                {row.solo_en ? (
                  <span className="badge aviso" style={{ marginLeft: 6 }}>
                    solo en {row.solo_en === 'base' ? baseYear : targetYear}
                  </span>
                ) : null}
                {row.variacion_reason ? (
                  <div className="muted" style={{ fontSize: 11 }}>{row.variacion_reason}</div>
                ) : null}
              </td>
              {row.kind === 'grupo' ? <td colSpan={6} /> : (
                <>
                  <td className="num">{formatMoney(row.amount_base)}</td>
                  <td className="num">{formatMoney(row.amount_target)}</td>
                  <td className={`num ${
                    row.variacion_absoluta && Number(row.variacion_absoluta) < 0 ? 'neg' : ''}`}
                  >
                    {formatMoney(row.variacion_absoluta)}
                  </td>
                  <td className="num">
                    {row.variacion_relativa === null || row.variacion_relativa === undefined
                      ? <span className="nd">N/D</span>
                      : formatPercent(row.variacion_relativa)}
                  </td>
                  <td className="num">{formatPercent(row.vertical_base)}</td>
                  <td className="num">{formatPercent(row.vertical_target)}</td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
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

  return (
    <>
      <PageHead
        title="Análisis horizontal y vertical"
        description={`${legend.horizontal} ${legend.vertical}`}
      >
        <ExportButtons module="analisis" />
      </PageHead>

      <ProvisionalBanner validation={result.validation} />

      <Alert level="aviso" title="Convenciones">
        {legend.base_cero} {legend.base_negativa} {legend.signos}
      </Alert>

      <div className="row" style={{ marginBottom: 12 }}>
        <label>
          Filtrar por grupo
          <select
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
            style={{ marginLeft: 6 }}
          >
            <option value="">Todas las cuentas</option>
            <option value="1">1 · Activos</option>
            <option value="2">2 · Pasivos</option>
            <option value="3">3 · Capital</option>
            <option value="4">4 · Ingresos</option>
            <option value="5">5 · Costos</option>
            <option value="6">6 · Gastos</option>
          </select>
        </label>
        <span className="muted" style={{ fontSize: 12 }}>
          Los subtotales siempre se muestran para no sumar cuentas y subtotales a la vez.
        </span>
      </div>

      <div className="card">
        <h2>Estado de resultados</h2>
        <RowsTable rows={income_rows} baseYear={baseYear} targetYear={targetYear}
                   filter={filter} />
      </div>

      <div className="card">
        <h2>Balance general</h2>
        <RowsTable rows={balance_rows} baseYear={baseYear} targetYear={targetYear}
                   filter={filter} />
      </div>

      <div className="grid-2">
        <SalesProfitChart data={charts.ventas_utilidad} />
        <CompositionChart data={charts.composicion} baseYear={baseYear}
                          targetYear={targetYear} />
      </div>
      <VariationsChart data={charts.variaciones_relevantes} />
      <p className="footnote">
        Los gráficos usan exactamente los mismos datos que las tablas anteriores.
      </p>
    </>
  );
}

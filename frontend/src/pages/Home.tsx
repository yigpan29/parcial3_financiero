import { Badge, EmptyState, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner, WarningList } from '../components/common';
import { SalesProfitChart } from '../components/Charts';
import { Blossom } from '../components/ThemeOrnaments';
import { ValidationPanel } from '../components/ValidationPanel';
import { formatByUnit, formatMoney } from '../format';
import { useApp } from '../state';

// Mismas etiquetas del semáforo que en el módulo de razones.
const STATUS_LABELS: Record<string, string> = {
  favorable: 'Favorable',
  aceptable: 'Aceptable',
  desfavorable: 'Desfavorable',
  no_calculable: 'N/D',
};

export function Home() {
  const { result, loading, targetYear, baseYear, scenario } = useApp();

  if (loading && !result) return <Spinner />;
  if (!result) {
    return (
      <>
        <PageHead title="Inicio" />
        <EmptyState>Aún no hay datos calculados. Verifique el escenario y el período.</EmptyState>
      </>
    );
  }

  const income = result.income.totals;
  const balance = result.balance.totals;
  const cashflow = result.cashflow?.totals;
  const ratios = result.ratios?.ratios ?? [];

  return (
    <>
      <div className="overview-heading">
        <div className="overview-flowers" aria-hidden="true"><Blossom /><Blossom /><Blossom /></div>
        <PageHead
          title={`Inicio · ${scenario?.name ?? ''}`}
          description={
            `Período ${targetYear}${baseYear ? ` comparado con ${baseYear}` : ''}. `
            + `Origen de los datos: ${result.meta.input_type_label}. `
            + 'Todos los valores se calculan a partir de los datos capturados.'
          }
        >
          <ExportButtons module="completo" />
        </PageHead>
      </div>

      <ProvisionalBanner validation={result.validation} />

      <div className="grid-3 overview-kpis">
        <Kpi testId="kpi-ventas-netas" label="Ventas netas"
             value={formatMoney(income.ventas_netas)}
             sub="ventas brutas − devoluciones" />
        <Kpi testId="kpi-utilidad-neta" label="Utilidad neta"
             value={formatMoney(income.utilidad_neta)}
             sub={`UPA ${formatMoney(income.upa)}`} />
        <Kpi label="UAII" value={formatMoney(income.uaii)}
             sub="utilidad bruta − gastos de operación" />
        <Kpi testId="kpi-activos-totales" label="Activos totales"
             value={formatMoney(balance.activos_totales)}
             sub={`Pasivos ${formatMoney(balance.pasivos_totales)}`} />
        <Kpi label="Capital contable" value={formatMoney(balance.patrimonio)}
             sub={`Retenidas al cierre ${formatMoney(balance.retenidas_cierre)}`} />
        <Kpi testId="kpi-flujo-operacion" label="Flujo de operación"
             value={formatMoney(cashflow?.flujo_operacion)}
             sub={`FCL ${formatMoney(cashflow?.fcl)}`} />
        <Kpi label="Caja y bancos al final"
             value={formatMoney(cashflow?.caja_final_registrada ?? null)}
             sub={`Cambio ${formatMoney(cashflow?.cambio_caja)}`} />
        <Kpi label="ISR calculado" value={formatMoney(income.isr)}
             sub={`Tasa ${formatByUnit(result.income.isr_detail.tasa, 'porcentaje')}`} />
      </div>

      <WarningList warnings={result.warnings} />

      <div className="grid-2" style={{ marginTop: 16 }}>
        {result.analysis
          ? <SalesProfitChart data={result.analysis.charts.ventas_utilidad} />
          : null}
        <div className="card">
          <h2>Semáforo de las 13 razones</h2>
          {/* Altura suficiente para ver las 13 razones sin desplazarse. */}
          <div className="table-wrap" style={{ maxHeight: 480 }}>
            <table>
              <thead>
                <tr>
                  <th>Razón</th>
                  <th className="num">Valor</th>
                  <th className="num">Industria</th>
                  <th style={{ width: 120 }}>Estado</th>
                </tr>
              </thead>
              <tbody>
                {ratios.map((ratio) => (
                  <tr key={ratio.key}>
                    <td>{ratio.label}</td>
                    <td className="num">{formatByUnit(ratio.value, ratio.unit)}</td>
                    <td className="num">{formatByUnit(ratio.industry, ratio.unit)}</td>
                    <td><Badge status={ratio.status}>{STATUS_LABELS[ratio.status] ?? ratio.status}</Badge></td>
                  </tr>
                ))}
                {!ratios.length ? (
                  <tr><td colSpan={4} className="muted">
                    Se requiere un período comparativo para calcular las razones.
                  </td></tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <ValidationPanel validation={result.validation} compact />
    </>
  );
}

import {
  Alert, CellLegend, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner, WarningList,
} from '../components/common';
import { ReportTable } from '../components/ReportTable';
import { hideRedundantSubtotals } from '../reportLines';
import { formatEarningsPerShare, formatIncomeMoney, formatPercent } from '../format';
import { useStatementEdit } from '../hooks';
import { useApp } from '../state';

export function Income() {
  const { result, loading, targetYear, baseYear, scenario } = useApp();
  const { edit } = useStatementEdit();

  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Estado de resultados" />;
  if (result.scenario?.id !== scenario?.id || result.meta.year !== targetYear
      || (baseYear !== null && result.meta.base_year !== baseYear)) return <Spinner />;

  if (!result.income.available) {
    return (
      <>
        <PageHead title="Estado de resultados"><ExportButtons module="resultados" /></PageHead>
        <WarningList warnings={result.income.warnings} />
      </>
    );
  }

  const totals = result.income.totals;
  const isr = result.income.isr_detail;
  const comparative = baseYear === null ? null : result.income_base?.lines ?? null;

  return (
    <>
      <PageHead
        title="Estado de resultados"
        description={
          'Las partidas individuales son editables y se guardan en el mismo registro de '
          + 'captura del período. Los subtotales, el ISR y la UPA son resultados derivados '
          + 'de solo lectura.'
        }
      >
        <ExportButtons module="resultados" />
      </PageHead>

      <ProvisionalBanner validation={result.validation} />
      <WarningList warnings={result.income.warnings} />

      <div className="grid-3">
        <Kpi label="Ventas netas" value={formatIncomeMoney(totals.ventas_netas)} />
        <Kpi label="Utilidad bruta" value={formatIncomeMoney(totals.utilidad_bruta)} />
        <Kpi testId="kpi-uaii" label="UAII" value={formatIncomeMoney(totals.uaii)} />
        <Kpi testId="kpi-uai" label="UAI" value={formatIncomeMoney(totals.uai)} />
        <Kpi testId="kpi-isr" label={`ISR (${formatPercent(isr.tasa)})`}
             value={formatIncomeMoney(totals.isr)} sub="calculado, no editable" />
        <Kpi testId="kpi-utilidad-neta" label="Utilidad neta"
             value={formatIncomeMoney(totals.utilidad_neta)}
             sub={`UPA ${formatEarningsPerShare(totals.upa)}`} />
      </div>

      <Alert level={isr.diferencia && Number(isr.diferencia) !== 0 ? 'aviso' : 'ok'}
             title="Impuesto sobre la renta">
        {isr.referencia === null
          ? `ISR calculado automáticamente: ${formatIncomeMoney(isr.calculado)} `
            + `(${formatPercent(isr.tasa)} sobre la UAI positiva). Registre la contrapartida en Captura.`
          : `Referencia original ${formatIncomeMoney(isr.referencia)} · calculado `
            + `${formatIncomeMoney(isr.calculado)} · diferencia ${formatIncomeMoney(isr.diferencia)}. `
            + 'Todos los módulos usan el ISR calculado; la referencia se conserva como dato '
            + 'histórico inmutable.'}
      </Alert>

      <div className="card">
        <h2>
          Detalle {baseYear ? `comparativo ${baseYear} — ${targetYear}` : targetYear}
        </h2>
        <ReportTable
          // Sin subtotales que solo repiten una cuenta (presentación; los totales no cambian).
          lines={hideRedundantSubtotals(result.income.lines, comparative)}
          baseLines={comparative}
          year={targetYear}
          baseYear={baseYear}
          formatAmount={(amount, key, fallback) => key === 'upa'
            ? formatEarningsPerShare(amount) : formatIncomeMoney(amount, fallback)}
          exactTrace
          editable
          onEdit={edit}
        />
        <CellLegend />
      </div>
    </>
  );
}

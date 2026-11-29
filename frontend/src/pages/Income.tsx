import {
  Alert, CellLegend, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner, WarningList,
} from '../components/common';
import { ReportTable } from '../components/ReportTable';
import { hideRedundantSubtotals } from '../reportLines';
import { formatMoney, formatPercent } from '../format';
import { useStatementEdit } from '../hooks';
import { useApp } from '../state';

export function Income() {
  const { result, loading, targetYear, baseYear } = useApp();
  const { edit } = useStatementEdit();

  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Estado de resultados" />;

  const totals = result.income.totals;
  const isr = result.income.isr_detail;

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
        <Kpi label="Ventas netas" value={formatMoney(totals.ventas_netas)} />
        <Kpi label="Utilidad bruta" value={formatMoney(totals.utilidad_bruta)} />
        <Kpi testId="kpi-uaii" label="UAII" value={formatMoney(totals.uaii)} />
        <Kpi testId="kpi-uai" label="UAI" value={formatMoney(totals.uai)} />
        <Kpi testId="kpi-isr" label={`ISR (${formatPercent(isr.tasa)})`}
             value={formatMoney(totals.isr)} sub="calculado, no editable" />
        <Kpi testId="kpi-utilidad-neta" label="Utilidad neta"
             value={formatMoney(totals.utilidad_neta)}
             sub={`UPA ${formatMoney(totals.upa)}`} />
      </div>

      <Alert level={isr.diferencia && Number(isr.diferencia) !== 0 ? 'aviso' : 'ok'}
             title="Impuesto sobre la renta">
        {isr.referencia === null
          ? `ISR calculado automáticamente: ${formatMoney(isr.calculado)} `
            + `(${formatPercent(isr.tasa)} sobre la UAI positiva). No admite edición.`
          : `Referencia original ${formatMoney(isr.referencia)} · calculado `
            + `${formatMoney(isr.calculado)} · diferencia ${formatMoney(isr.diferencia)}. `
            + 'Todos los módulos usan el ISR calculado; la referencia se conserva como dato '
            + 'histórico inmutable.'}
      </Alert>

      <div className="card">
        <h2>
          Detalle {baseYear ? `comparativo ${baseYear} — ${targetYear}` : targetYear}
        </h2>
        <ReportTable
          // Sin subtotales que solo repiten una cuenta (presentación; los totales no cambian).
          lines={hideRedundantSubtotals(result.income.lines, result.income_base?.lines ?? null)}
          baseLines={result.income_base?.lines ?? null}
          year={targetYear}
          baseYear={baseYear}
          editable
          onEdit={edit}
        />
        <CellLegend />
      </div>
    </>
  );
}

import { useState } from 'react';
import {
  CellLegend, EmptyState, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner, WarningList,
} from '../components/common';
import {
  FinancialStatement, StatementComparison, financialAmount, includeBaseDetails,
} from '../components/FinancialStatement';
import { ReportTable } from '../components/ReportTable';
import { hideRedundantSubtotals } from '../reportLines';
import { formatIncomeMoney, formatPercent } from '../format';
import { useStatementEdit } from '../hooks';
import { useApp } from '../state';

export function Income() {
  const { result, loading, targetYear, baseYear, scenario } = useApp();
  const { edit } = useStatementEdit();
  const [showComparison, setShowComparison] = useState(false);

  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Estado de resultados" />;
  if (result.scenario?.id !== scenario?.id || result.meta.year !== targetYear
      || (baseYear !== null && result.meta.base_year !== baseYear)) return <Spinner />;

  if (!result.income.available) {
    return (
      <>
        <PageHead title="Estado de resultados"><ExportButtons module="resultados" comparative={false} /></PageHead>
        <FinancialStatement title="Estado de resultados" year={targetYear}>
          <EmptyState><WarningList warnings={result.income.warnings} /></EmptyState>
        </FinancialStatement>
      </>
    );
  }

  const totals = result.income.totals;
  const isr = result.income.isr_detail;
  const view = result.statements;
  const compareYear = showComparison ? result.meta.base_year : null;
  const comparative = compareYear ? view?.income_base ?? result.income_base?.lines ?? [] : null;
  const lines = hideRedundantSubtotals(view?.income ?? result.income.lines, comparative);

  return (
    <div className="statement-page">
      <PageHead title="Estado de resultados">
        {result.meta.base_year ? (
          <StatementComparison checked={showComparison} onChange={setShowComparison} />
        ) : null}
        <ExportButtons module="resultados" comparative={Boolean(compareYear)} />
      </PageHead>

      <ProvisionalBanner validation={result.validation} />
      <WarningList warnings={result.income.warnings} />

      <div className="statement-kpis">
        <Kpi label="Ventas netas" value={formatIncomeMoney(totals.ventas_netas)} />
        <Kpi label="Utilidad bruta" value={formatIncomeMoney(totals.utilidad_bruta)} />
        <Kpi testId="kpi-uaii" label="UAII" value={formatIncomeMoney(totals.uaii)} />
        <Kpi testId="kpi-uai" label="UAI" value={formatIncomeMoney(totals.uai)} />
        <Kpi testId="kpi-isr" label={`ISR (${formatPercent(isr.tasa)})`}
             value={formatIncomeMoney(totals.isr)} sub="calculado, no editable" />
        <Kpi testId="kpi-utilidad-neta" label="Utilidad neta"
             value={formatIncomeMoney(totals.utilidad_neta)} />
      </div>

      <FinancialStatement title="Estado de resultados" year={targetYear} base={compareYear}>
        <ReportTable
          key={`${scenario?.id}-${targetYear}`}
          lines={includeBaseDetails(lines, comparative)}
          baseLines={comparative}
          year={targetYear}
          amountLabel={compareYear ? undefined : 'USD'}
          baseYear={compareYear}
          formatAmount={financialAmount}
          formal exactTrace editable onEdit={edit}
        />
        <details className="statement-notes">
          <summary>Detalle del impuesto sobre la renta</summary>
          <p>Gasto calculado {formatIncomeMoney(isr.calculado)} al {formatPercent(isr.tasa)} sobre la UAI positiva.</p>
          {isr.referencia === null ? <p>No hay referencia histórica para el período.</p> : (
            <p>Referencia original {formatIncomeMoney(isr.referencia)} · diferencia {formatIncomeMoney(isr.diferencia)}.</p>
          )}
          <p>Registre la contrapartida del devengo o pago en Captura.</p>
        </details>
        <CellLegend />
      </FinancialStatement>
    </div>
  );
}

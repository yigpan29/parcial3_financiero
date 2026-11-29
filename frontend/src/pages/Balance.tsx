import { Alert, CellLegend, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner, WarningList } from '../components/common';
import { FinancialStatement, financialAmount, includeBaseDetails } from '../components/FinancialStatement';
import { ReportTable } from '../components/ReportTable';
import { formatMoney } from '../format';
import { useStatementEdit } from '../hooks';
import { useApp } from '../state';

export function Balance() {
  const { result, loading, targetYear, baseYear, scenario } = useApp();
  const { edit } = useStatementEdit();
  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Balance general" />;
  if (result.scenario?.id !== scenario?.id || result.meta.year !== targetYear
      || (baseYear !== null && result.meta.base_year !== baseYear)) return <Spinner />;

  const { cuadre, retenidas } = result.balance.checks;
  const totals = result.balance.totals;
  const compareYear = result.meta.base_year;
  const base = compareYear ? result.statements?.balance_base ?? result.balance_base?.lines ?? [] : null;
  const lines = result.statements?.balance ?? result.balance.lines;

  return (
    <div className="statement-page">
      <PageHead title="Balance general">
        <ExportButtons module="balance" comparative={Boolean(compareYear)} />
      </PageHead>
      <ProvisionalBanner validation={result.validation} />
      <WarningList warnings={result.balance.warnings} />
      <div className="statement-kpis">
        <Kpi label="Total de activos" value={financialAmount(totals.activos_totales, 'activos_totales')} />
        <Kpi label="Total de pasivos" value={financialAmount(totals.pasivos_totales, 'pasivos_totales')} />
        <Kpi label="Capital contable" value={financialAmount(totals.patrimonio, 'patrimonio')} />
      </div>
      <FinancialStatement title="Balance general" year={targetYear} base={compareYear} pointInTime>
        <ReportTable lines={includeBaseDetails(lines, base)} baseLines={base}
          year={targetYear} baseYear={compareYear} amountLabel={compareYear ? undefined : 'USD'}
          formal exactTrace formatAmount={financialAmount} editable onEdit={edit} />
        <Alert level={cuadre.conciliado ? 'ok' : 'error'} title="Cuadre del balance">
          {cuadre.formula} = {formatMoney(cuadre.diferencia)}
          {cuadre.conciliado
            ? ' · Activos igualan pasivos más capital.'
            : ' · Descuadre: los resultados se muestran como provisionales.'}
        </Alert>
        <CellLegend />
      </FinancialStatement>
      {result.statements && (
        <FinancialStatement title="Estado de utilidades retenidas" year={targetYear}>
          <ReportTable lines={result.statements.retained} year={targetYear} amountLabel="USD"
            formal exactTrace formatAmount={financialAmount} editable onEdit={edit} />
          {retenidas ? (
            <Alert level={retenidas.conciliado ? 'ok' : 'aviso'} title="Conciliación de utilidades retenidas">
              {retenidas.label}. Esperado {formatMoney(retenidas.esperado)} · registrado {formatMoney(retenidas.registrado)}
              {' · '}diferencia {formatMoney(retenidas.diferencia)} (base {retenidas.base_year}).
            </Alert>
          ) : (
            <Alert level="aviso" title="Conciliación de utilidades retenidas">
              Conciliación no disponible con los datos de cierre del ejercicio seleccionado.
            </Alert>
          )}
        </FinancialStatement>
      )}
    </div>
  );
}

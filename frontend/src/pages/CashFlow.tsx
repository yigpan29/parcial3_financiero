import { useEffect, useState } from 'react';
import { api, type AnalysisResult } from '../api';
import { Alert, EmptyState, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner, WarningList } from '../components/common';
import {
  FinancialStatement, StatementComparison, financialAmount, includeBaseDetails,
} from '../components/FinancialStatement';
import { ReportTable } from '../components/ReportTable';
import { formatMoney } from '../format';
import { useApp } from '../state';

export function CashFlow() {
  const { result, loading, targetYear, baseYear, scenario } = useApp();
  const [showComparison, setShowComparison] = useState(false);
  const [comparison, setComparison] = useState<{
    key: string; result?: AnalysisResult; error?: boolean;
  } | null>(null);
  const current = result && result.scenario?.id === scenario?.id && result.meta.year === targetYear
    && (baseYear === null || result.meta.base_year === baseYear) ? result : null;
  const compareYear = showComparison ? current?.meta.base_year ?? null : null;
  const scenarioId = scenario?.id;
  const comparisonKey = compareYear && scenarioId ? `${scenarioId}/${compareYear}` : null;

  useEffect(() => {
    if (!comparisonKey || !compareYear || !scenarioId) return;
    let active = true;
    api.analysis(scenarioId, compareYear).then(
      (payload) => { if (active) setComparison({ key: comparisonKey, result: payload }); },
      () => { if (active) setComparison({ key: comparisonKey, error: true }); },
    );
    return () => { active = false; };
  }, [comparisonKey, compareYear, scenarioId, current?.meta.calculado_en]);

  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Flujo de efectivo" />;
  if (!current) return <Spinner />;

  const flow = current.cashflow;
  const view = current.statements;
  const compared = comparison?.key === comparisonKey ? comparison : null;
  const base = compareYear ? compared?.result?.statements?.cashflow ?? [] : null;
  const free = view?.free_cash;
  const baseFree = compared?.result?.statements?.free_cash;
  const accumulated = (flow?.checks.acumuladas ?? []) as {
    concepto: string; variacion_acumulada: string; gasto_del_periodo: string;
    diferencia: string; conciliado: boolean;
  }[];

  return (
    <div className="statement-page">
      <PageHead title="Flujo de efectivo (método indirecto)">
        {current.meta.base_year ? (
          <StatementComparison checked={showComparison} onChange={setShowComparison} />
        ) : null}
        <ExportButtons module="flujo" comparative={Boolean(compareYear)} />
      </PageHead>
      <ProvisionalBanner validation={current.validation} />
      {flow && <WarningList warnings={flow.warnings} />}
      {flow && (
        <div className="statement-kpis">
          <Kpi label="Flujo de operación" value={financialAmount(flow.totals.flujo_operacion, 'flujo_operacion')} />
          <Kpi label="Flujo de inversión" value={financialAmount(flow.totals.flujo_inversion, 'flujo_inversion')} />
          <Kpi label="Flujo de financiamiento" value={financialAmount(flow.totals.flujo_financiamiento, 'flujo_financiamiento')} />
        </div>
      )}
      <FinancialStatement title="Estado de flujo de efectivo" year={targetYear} base={compareYear}
        method="Método indirecto">
        {flow ? (
          <>
            {compareYear && !compared && <p role="status">Cargando comparativo…</p>}
            {compared?.error && <Alert level="error" title="Error al cargar el comparativo">
              Vuelva a seleccionar el comparativo.
            </Alert>}
            {compared?.result && !compared.result.cashflow && (
              <Alert level="aviso" title={`Comparativo ${compareYear} sin datos suficientes`}>
                Se muestran como N/D los importes de ese ejercicio.
              </Alert>
            )}
            <ReportTable lines={includeBaseDetails(view?.cashflow ?? flow.lines, base)} baseLines={base}
              year={targetYear} baseYear={compareYear} amountLabel={compareYear ? undefined : 'USD'}
              formal exactTrace formatAmount={financialAmount} />
            <Alert level={flow.checks.conciliacion.conciliado ? 'ok' : 'error'}
              title="Conciliación del efectivo">
              {flow.checks.conciliacion.formula} = {formatMoney(flow.checks.conciliacion.diferencia)}
              {flow.checks.conciliacion.conciliado
                ? ' · El flujo concilia exactamente con Caja y bancos.'
                : ' · Revise movimientos faltantes o cuentas sin clasificación de flujo.'}
            </Alert>
            {accumulated.length > 0 && (
              <details className="statement-notes">
                <summary>Coherencia de las cuentas acumuladas</summary>
                <ul>{accumulated.map((row) => (
                  <li key={row.concepto}>
                    {row.concepto} · Variación {formatMoney(row.variacion_acumulada)}
                    {' · '}gasto {formatMoney(row.gasto_del_periodo)}
                    {' · '}diferencia {formatMoney(row.diferencia)}
                  </li>
                ))}</ul>
              </details>
            )}
          </>
        ) : (
          <EmptyState>
            <Alert level="aviso" title="Flujo de efectivo no disponible">
              {current.validation.checks.find((check) => check.key === 'caja')?.message}
            </Alert>
          </EmptyState>
        )}
      </FinancialStatement>
      {free && (
        <section className="financial-statement" aria-label="Flujo de efectivo libre">
          <h2>Flujo de efectivo libre</h2>
          <p className="muted">FEL = Flujo de operación − Compra de activos fijos − Dividendos pagados.</p>
          <ReportTable lines={[free]} baseLines={compareYear ? baseFree ? [baseFree] : [] : null}
            year={targetYear} baseYear={compareYear} amountLabel={compareYear ? undefined : 'USD'}
            formal exactTrace formatAmount={financialAmount} />
        </section>
      )}
    </div>
  );
}

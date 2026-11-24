import {
  Alert, CellLegend, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner, WarningList,
} from '../components/common';
import { ReportTable } from '../components/ReportTable';
import { formatMoney } from '../format';
import { useStatementEdit } from '../hooks';
import { useApp } from '../state';

export function Balance() {
  const { result, loading, targetYear, baseYear } = useApp();
  const { edit } = useStatementEdit();

  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Balance general" />;

  const totals = result.balance.totals;
  const checks = result.balance.checks;
  const retained = checks.retenidas as null | {
    label: string; esperado: string; registrado: string; diferencia: string;
    conciliado: boolean; base_year: number;
  };
  const isTrialBalance = result.meta.input_type === 'balanza_precierre';

  return (
    <>
      <PageHead
        title="Balance general"
        description={
          'Las contracuentas restan dentro de su rubro. '
          + (isTrialBalance
            ? 'El período proviene de una balanza antes del cierre: el patrimonio de cierre '
              + 'se calcula sin alterar la balanza.'
            : 'El período ya está cerrado: no se repite el cierre.')
        }
      >
        <ExportButtons module="balance" />
      </PageHead>

      <ProvisionalBanner validation={result.validation} />
      <WarningList warnings={result.balance.warnings} />

      <div className="grid-3">
        <Kpi label="Activos circulantes" value={formatMoney(totals.activos_corrientes)} />
        <Kpi label="Activos fijos netos" value={formatMoney(totals.activos_fijos_netos)} />
        <Kpi label="Otros activos" value={formatMoney(totals.otros_activos)} />
        <Kpi testId="kpi-activos-totales" label="Activos totales"
             value={formatMoney(totals.activos_totales)} />
        <Kpi label="Pasivos totales" value={formatMoney(totals.pasivos_totales)}
             sub={`Circulantes ${formatMoney(totals.pasivos_corrientes)}`} />
        <Kpi testId="kpi-patrimonio" label="Capital contable"
             value={formatMoney(totals.patrimonio)}
             sub={`Pasivos + capital ${formatMoney(totals.pasivo_patrimonio)}`} />
      </div>

      <Alert level={checks.cuadre.conciliado ? 'ok' : 'error'} title="Cuadre del balance">
        {checks.cuadre.formula} = {formatMoney(checks.cuadre.diferencia)}
        {checks.cuadre.conciliado
          ? ' · Activos igualan pasivos más capital.'
          : ' · Descuadre: los resultados se muestran como provisionales.'}
      </Alert>

      {retained ? (
        <Alert level={retained.conciliado ? 'ok' : 'aviso'}
               title="Conciliación de utilidades retenidas">
          {retained.label}. Esperado {formatMoney(retained.esperado)} · registrado{' '}
          {formatMoney(retained.registrado)} · diferencia {formatMoney(retained.diferencia)}{' '}
          (base {retained.base_year}).
        </Alert>
      ) : null}

      <div className="card">
        <h2>
          Balance {baseYear ? `comparativo ${baseYear} — ${targetYear}` : targetYear}
        </h2>
        <ReportTable
          lines={result.balance.lines}
          baseLines={result.balance_base?.lines ?? null}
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

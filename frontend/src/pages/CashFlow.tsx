import {
  Alert, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner, WarningList,
} from '../components/common';
import { ReportTable } from '../components/ReportTable';
import { formatMoney } from '../format';
import { useApp } from '../state';

export function CashFlow() {
  const { result, loading, targetYear, baseYear } = useApp();

  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Flujo de efectivo" />;

  if (!result.cashflow) {
    return (
      <>
        <PageHead title="Flujo de efectivo" />
        <Alert level="aviso" title="Falta el período comparativo">
          El flujo de efectivo por el método indirecto requiere los saldos del período
          anterior. Seleccione un período de comparación en la barra superior.
        </Alert>
      </>
    );
  }

  const flow = result.cashflow;
  const totals = flow.totals;
  const accumulated = (flow.checks.acumuladas ?? []) as {
    concepto: string; variacion_acumulada: string; gasto_del_periodo: string;
    diferencia: string; conciliado: boolean;
  }[];

  return (
    <>
      <PageHead
        title="Flujo de efectivo (método indirecto)"
        description={
          `Período ${targetYear} contra ${baseYear}. El efectivo considera solo Caja y bancos. `
          + 'No se crean ajustes artificiales para cuadrar la conciliación.'
        }
      >
        <ExportButtons module="flujo" />
      </PageHead>

      <ProvisionalBanner validation={result.validation} />
      <WarningList warnings={flow.warnings} />

      <div className="grid-3">
        <Kpi testId="kpi-flujo-operacion" label="Flujo de operación"
             value={formatMoney(totals.flujo_operacion)} />
        <Kpi label="Flujo de inversión" value={formatMoney(totals.flujo_inversion)} />
        <Kpi label="Flujo de financiamiento" value={formatMoney(totals.flujo_financiamiento)} />
        <Kpi label="Cambio neto de efectivo" value={formatMoney(totals.cambio_caja)} />
        <Kpi testId="kpi-caja-final" label="Caja final registrada"
             value={formatMoney(totals.caja_final_registrada)}
             sub={`Calculada ${formatMoney(totals.caja_final_calculada)}`} />
        <Kpi testId="kpi-fcl" label="Flujo de caja libre (FCL)" value={formatMoney(totals.fcl)}
             sub={flow.fcl_detail.formula} />
      </div>

      <Alert level={flow.checks.conciliacion.conciliado ? 'ok' : 'error'}
             title="Conciliación del efectivo">
        {flow.checks.conciliacion.formula} = {formatMoney(flow.checks.conciliacion.diferencia)}
        {flow.checks.conciliacion.conciliado
          ? ' · El flujo concilia exactamente con Caja y bancos.'
          : ' · Revise movimientos faltantes o cuentas sin clasificación de flujo.'}
      </Alert>

      <div className="card">
        <h2>Detalle del flujo {targetYear}</h2>
        <ReportTable lines={flow.lines} year={targetYear} />
      </div>

      <div className="grid-2">
        <div className="card">
          <h2>Cambios en el capital de trabajo</h2>
          <div className="table-wrap" style={{ maxHeight: 360 }}>
            <table>
              <thead>
                <tr>
                  <th style={{ width: 90 }}>Código</th>
                  <th>Cuenta</th>
                  <th className="num">Variación</th>
                  <th className="num">Efecto</th>
                </tr>
              </thead>
              <tbody>
                {flow.working_capital.map((row: Record<string, string>) => (
                  <tr key={row.code}>
                    <td className="code">{row.code}</td>
                    <td>
                      {row.name}
                      {row.secondary_name
                        ? <div className="alt-name">{row.secondary_name}</div>
                        : null}
                    </td>
                    <td className="num">{formatMoney(row.variacion)}</td>
                    <td className="num">{formatMoney(row.efecto)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <h2>Coherencia de las cuentas acumuladas</h2>
          {accumulated.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Concepto</th>
                    <th className="num">Variación acumulada</th>
                    <th className="num">Gasto del período</th>
                    <th className="num">Diferencia</th>
                  </tr>
                </thead>
                <tbody>
                  {accumulated.map((row) => (
                    <tr key={row.concepto}>
                      <td>{row.concepto}</td>
                      <td className="num">{formatMoney(row.variacion_acumulada)}</td>
                      <td className="num">{formatMoney(row.gasto_del_periodo)}</td>
                      <td className={`num ${row.conciliado ? '' : 'neg'}`}>
                        {formatMoney(row.diferencia)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <p className="muted">Sin depreciación ni amortización en el período.</p>}
          <p className="footnote">
            Si la variación de una cuenta acumulada no coincide con el gasto del período,
            puede haber bajas de activos sin registrar: declare los movimientos
            complementarios en Captura de datos.
          </p>
        </div>
      </div>
    </>
  );
}

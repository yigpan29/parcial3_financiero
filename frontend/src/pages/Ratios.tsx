import { Fragment, useState } from 'react';
import {
  Alert, Badge, ExportButtons, PageHead, ProvisionalBanner, Spinner,
} from '../components/common';
import type { RatioRow } from '../api';
import {
  differenceTone, formatByUnit, formatDifference, formatPercent, formatPoints, formatRatio,
  formatResult,
} from '../format';
import { useApp } from '../state';

const TREND: Record<string, string> = {
  mejora: '▲ mejora',
  deterioro: '▼ deterioro',
  estable: '= estable',
  no_calculable: 'N/D',
};

const STATUS: Record<string, string> = {
  favorable: 'Favorable',
  aceptable: 'Aceptable',
  desfavorable: 'Desfavorable',
  no_calculable: 'N/D',
};

// "N/D — datos insuficientes" -> "datos insuficientes"
function shortReason(reason: string | null | undefined): string {
  if (!reason) return '';
  return reason.replace(/^N\/D\s*[—:-]\s*/, '');
}

function ValueCell(
  { value, unit, reason, provisional }:
  { value: string | null; unit: string; reason: string | null | undefined; provisional?: boolean },
) {
  if (value === null || value === undefined) {
    return (
      <td className="num calc-cell" title={reason ?? undefined}>
        N/D
        {reason ? <div className="muted nd-reason">{shortReason(reason)}</div> : null}
      </td>
    );
  }
  return (
    <td className={`num calc-cell${provisional ? ' provisional-cell' : ''}`}
        title={provisional ? 'Valor provisional: el balance o alguna conciliación no cuadra' : undefined}>
      {formatByUnit(value, unit)}
    </td>
  );
}

function StatusCell(
  { status, deviation }: { status: string | undefined; deviation: string | null | undefined },
) {
  const current = status ?? 'no_calculable';
  return (
    <td>
      <Badge status={current}>{STATUS[current] ?? current}</Badge>
      {deviation && current !== 'favorable' && current !== 'no_calculable'
        ? <div className="muted" style={{ fontSize: 11 }}>desviación {formatPercent(deviation)}</div>
        : null}
    </td>
  );
}

function DifferenceCell({ ratio, value }: { ratio: RatioRow; value: string | null | undefined }) {
  return (
    <td className={`num ${differenceTone(value, ratio.direction)}`}>
      {formatDifference(value, ratio.unit)}
    </td>
  );
}

function Trace({ year, substitution, value, unit, reason }: {
  year: number | null; substitution: string; value: string | null; unit: string;
  reason: string | null | undefined;
}) {
  return (
    <div className="formula">
      {year}: {substitution || '—'}
      {value !== null ? ` = ${formatResult(value, unit)}` : ` → ${reason ?? 'N/D'}`}
    </div>
  );
}

export function Ratios() {
  const { result, loading, targetYear, baseYear } = useApp();
  const [open, setOpen] = useState<string | null>(null);

  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Razones financieras" />;

  if (!result.ratios) {
    return (
      <>
        <PageHead title="Razones financieras" />
        <Alert level="aviso" title="Falta el período comparativo">
          Seleccione un período de comparación para calcular las 13 razones de ambos años.
        </Alert>
      </>
    );
  }

  const { ratios, dupont, comments } = result.ratios;
  const alerts = result.ratios.alertas ?? [];
  const categories = [...new Set(ratios.map((ratio) => ratio.category))];
  const conciliation = dupont.conciliacion as { valida: boolean; mensaje: string } | undefined;

  return (
    <>
      <PageHead
        title="Las 13 razones financieras"
        description={
          'Saldos finales, cuentas por cobrar netas de estimación, ventas netas y año '
          + 'comercial de 360 días. La rotación de inventarios usa ventas netas por '
          + 'instrucción expresa del enunciado.'
        }
      >
        <ExportButtons module="razones" />
      </PageHead>

      <ProvisionalBanner validation={result.validation} />

      {result.ratios.provisional ? (
        <Alert level="error" title="Razones provisionales">
          <ul className="alert-list">
            {alerts.map((alert) => <li key={alert.code}>{alert.message}</li>)}
          </ul>
          Las razones que pueden calcularse se muestran marcadas como provisionales.
        </Alert>
      ) : alerts.length ? (
        <Alert level="aviso" title="Datos a considerar">
          <ul className="alert-list">
            {alerts.map((alert) => <li key={alert.code}>{alert.message}</li>)}
          </ul>
        </Alert>
      ) : null}

      <p className="hint">{result.ratios.criterio_semaforo}</p>

      {categories.map((category) => (
        <div className="card" key={category}>
          <h2>{category}</h2>
          <div className="table-wrap" style={{ maxHeight: 'none' }}>
            <table>
              <thead>
                <tr>
                  <th>Razón</th>
                  <th className="num" style={{ width: 100 }}>{baseYear}</th>
                  <th className="num" style={{ width: 100 }}>{targetYear}</th>
                  <th className="num" style={{ width: 90 }}>Industria</th>
                  <th className="num" style={{ width: 100 }}>Diferencia {baseYear}</th>
                  <th className="num" style={{ width: 100 }}>Diferencia {targetYear}</th>
                  <th style={{ width: 120 }}>Semáforo {baseYear}</th>
                  <th style={{ width: 120 }}>Semáforo {targetYear}</th>
                  <th style={{ width: 110 }}>Tendencia</th>
                  <th style={{ width: 50 }} />
                </tr>
              </thead>
              <tbody>
                {ratios.filter((ratio) => ratio.category === category).map((ratio) => (
                  <Fragment key={ratio.key}>
                    <tr data-testid={`ratio-${ratio.key}`} data-status={ratio.status}
                        data-status-base={ratio.status_base}>
                      <td>
                        {ratio.label}
                        {ratio.provisional || ratio.provisional_base
                          ? <> <Badge status="aviso">provisional</Badge></>
                          : null}
                        <div className="formula">{ratio.formula}</div>
                      </td>
                      <ValueCell value={ratio.value_base} unit={ratio.unit}
                                 reason={ratio.reason_base} provisional={ratio.provisional_base} />
                      <ValueCell value={ratio.value} unit={ratio.unit}
                                 reason={ratio.reason} provisional={ratio.provisional} />
                      <td className="num">{formatByUnit(ratio.industry, ratio.unit)}</td>
                      <DifferenceCell ratio={ratio} value={ratio.difference_base} />
                      <DifferenceCell ratio={ratio} value={ratio.difference} />
                      <StatusCell status={ratio.status_base} deviation={ratio.deviation_base} />
                      <StatusCell status={ratio.status} deviation={ratio.deviation} />
                      <td style={{ fontSize: 12 }}>
                        {TREND[ratio.trend]}
                        <div className="muted" style={{ fontSize: 11 }}>
                          {ratio.direction === 'menor' ? 'menor es favorable' : 'mayor es favorable'}
                        </div>
                      </td>
                      <td>
                        <button
                          className="ghost small"
                          title="Ver la sustitución de la fórmula"
                          onClick={() => setOpen(open === ratio.key ? null : ratio.key)}
                        >
                          ƒ
                        </button>
                      </td>
                    </tr>
                    {open === ratio.key ? (
                      <tr>
                        <td colSpan={10}>
                          <div className="trace">
                            <Trace year={targetYear}
                                   substitution={ratio.substitution_display ?? ratio.substitution}
                                   value={ratio.value} unit={ratio.unit} reason={ratio.reason} />
                            <Trace year={baseYear}
                                   substitution={ratio.substitution_base_display
                                     ?? ratio.substitution_base}
                                   value={ratio.value_base} unit={ratio.unit}
                                   reason={ratio.reason_base} />
                            <div className="muted" style={{ fontSize: 11 }}>
                              Unidad: {ratio.unit === 'dias' ? 'días' : ratio.unit}. Los
                              porcentajes se guardan como fracciones y se multiplican por 100 al
                              presentar; las diferencias entre porcentajes se expresan en puntos
                              porcentuales (pp).
                            </div>
                          </div>
                        </td>
                      </tr>
                    ) : null}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}

      <div className="grid-2 ratios-bottom">
        <div className="card" data-testid="dupont-card">
          <h2>Análisis Du Pont</h2>
          <p className="hint">{dupont.formula_roa} · {dupont.formula_roe}</p>
          <div className="dupont-scroll" data-testid="dupont-scroll">
          <table>
            <thead>
              <tr>
                <th>Período</th>
                <th className="num">Margen</th>
                <th className="num">Rotación de activos</th>
                <th className="num">Multiplicador</th>
                <th className="num">ROA</th>
                <th className="num">ROE</th>
                <th className="num">ROE directo</th>
                <th>Concilia</th>
              </tr>
            </thead>
            <tbody>
              {dupont.series.map((row: Record<string, string | boolean | null>) => (
                <tr key={String(row.serie)} data-testid={`dupont-${row.year}`}
                    data-concilia={row.concilia === null || row.concilia === undefined
                      ? 'nd' : String(row.concilia)}>
                  <td>{row.year}</td>
                  <td className="num">{formatPercent(row.margen as string | null)}</td>
                  <td className="num">{formatRatio(row.rotacion_activos as string | null)}</td>
                  <td className="num">{formatRatio(row.multiplicador as string | null)}</td>
                  <td className="num">{formatPercent(row.roa as string | null)}</td>
                  <td className="num" title={(row.reason as string | null) ?? undefined}>
                    {formatPercent(row.roe as string | null)}
                    {row.roe === null && row.reason
                      ? <div className="muted nd-reason">{shortReason(row.reason as string)}</div>
                      : null}
                  </td>
                  <td className="num">{formatPercent(row.roe_directo as string | null)}</td>
                  <td>
                    {row.concilia === null || row.concilia === undefined
                      ? <Badge status="no_calculable">N/D</Badge>
                      : row.concilia
                        ? <Badge status="favorable">Sí</Badge>
                        : <>
                            <Badge status="desfavorable">No válida</Badge>
                            <div className="muted nd-reason">
                              {row.balance_cuadra === false
                                ? row.motivo_conciliacion
                                : `Diferencia ${formatPoints(row.diferencia_roe as string | null)}`}
                            </div>
                          </>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
          {conciliation && !conciliation.valida && conciliation.mensaje ? (
            <Alert level="error" title="Conciliación Du Pont no válida">
              {conciliation.mensaje}
            </Alert>
          ) : null}
        </div>

        <div className="card">
          <h2>Comentario automático por categoría</h2>
          <p className="hint">
            Interpretación generada por reglas a partir de los datos actuales (sin IA): cambia si
            cambian los saldos.
          </p>
          {comments.map((comment) => (
            <div key={comment.category} style={{ marginBottom: 12 }}
                 data-testid={`comentario-${comment.category}`}>
              <strong>{comment.category}</strong>
              {comment.puntos && comment.puntos.length ? (
                <ul className="comment-list">
                  {comment.puntos.map((point, index) => <li key={index}>{point}</li>)}
                </ul>
              ) : (
                <div style={{ fontSize: 12.5 }}>{comment.text}</div>
              )}
            </div>
          ))}
        </div>
      </div>
    </>
  );
}

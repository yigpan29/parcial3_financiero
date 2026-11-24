import { Fragment, useState } from 'react';
import {
  Alert, Badge, ExportButtons, PageHead, ProvisionalBanner, Spinner,
} from '../components/common';
import { formatByUnit, formatPercent, formatRatio, unitSuffix } from '../format';
import { useApp } from '../state';

const TREND: Record<string, string> = {
  mejora: '▲ mejora',
  deterioro: '▼ deterioro',
  estable: '= estable',
  no_calculable: 'N/D',
};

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
  const categories = [...new Set(ratios.map((ratio) => ratio.category))];

  return (
    <>
      <PageHead
        title="Las 13 razones financieras"
        description={
          'Saldos finales, cuentas por cobrar netas de estimación, ventas netas y año '
          + 'comercial de 360 días. La rotación de inventarios usa ventas netas por '
          + 'instrucción expresa del enunciado. Semáforo: verde si iguala o mejora la '
          + 'referencia, amarillo hasta 10% de desviación desfavorable, rojo si la supera.'
        }
      >
        <ExportButtons module="razones" />
      </PageHead>

      <ProvisionalBanner validation={result.validation} />

      {categories.map((category) => (
        <div className="card" key={category}>
          <h2>{category}</h2>
          <div className="table-wrap" style={{ maxHeight: 'none' }}>
            <table>
              <thead>
                <tr>
                  <th>Razón</th>
                  <th className="num" style={{ width: 120 }}>{baseYear}</th>
                  <th className="num" style={{ width: 120 }}>{targetYear}</th>
                  <th className="num" style={{ width: 110 }}>Industria</th>
                  <th className="num" style={{ width: 120 }}>Diferencia</th>
                  <th style={{ width: 130 }}>Semáforo</th>
                  <th style={{ width: 120 }}>Tendencia</th>
                  <th style={{ width: 70 }} />
                </tr>
              </thead>
              <tbody>
                {ratios.filter((ratio) => ratio.category === category).map((ratio) => (
                  <Fragment key={ratio.key}>
                    <tr data-testid={`ratio-${ratio.key}`} data-status={ratio.status}>
                      <td>
                        {ratio.label}
                        <div className="formula">{ratio.formula}</div>
                      </td>
                      <td className="num calc-cell">
                        {formatByUnit(ratio.value_base, ratio.unit)}
                      </td>
                      <td className="num calc-cell">
                        {formatByUnit(ratio.value, ratio.unit)}
                      </td>
                      <td className="num">{formatByUnit(ratio.industry, ratio.unit)}</td>
                      <td className={`num ${
                        ratio.difference && Number(ratio.difference) < 0 ? 'neg' : ''}`}
                      >
                        {formatByUnit(ratio.difference, ratio.unit)}
                      </td>
                      <td>
                        <Badge status={ratio.status}>
                          {ratio.status === 'no_calculable' ? 'N/D' : ratio.status}
                        </Badge>
                        {ratio.deviation && ratio.status !== 'favorable'
                          ? <div className="muted" style={{ fontSize: 11 }}>
                              desviación {formatPercent(ratio.deviation)}
                            </div>
                          : null}
                      </td>
                      <td style={{ fontSize: 12 }}>
                        {TREND[ratio.trend]}
                        <div className="muted" style={{ fontSize: 11 }}>
                          {ratio.direction === 'menor' ? 'menor es favorable' : 'mayor es favorable'}
                        </div>
                      </td>
                      <td>
                        <button
                          className="ghost small"
                          onClick={() => setOpen(open === ratio.key ? null : ratio.key)}
                        >
                          ƒ
                        </button>
                      </td>
                    </tr>
                    {open === ratio.key ? (
                      <tr>
                        <td colSpan={8}>
                          <div className="trace">
                            <div className="formula">
                              {targetYear}: {ratio.substitution || '—'}
                              {ratio.value !== null
                                ? ` = ${formatByUnit(ratio.value, ratio.unit)} ${unitSuffix(ratio.unit)}`
                                : ` → ${ratio.reason}`}
                            </div>
                            <div className="formula">
                              {baseYear}: {ratio.substitution_base || '—'}
                              {ratio.value_base !== null
                                ? ` = ${formatByUnit(ratio.value_base, ratio.unit)} ${unitSuffix(ratio.unit)}`
                                : ` → ${ratio.reason_base}`}
                            </div>
                            <div className="muted" style={{ fontSize: 11 }}>
                              Unidad: {ratio.unit}. Los porcentajes se guardan como fracciones
                              y se multiplican por 100 al presentar.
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

      <div className="grid-2">
        <div className="card">
          <h2>Análisis Du Pont</h2>
          <p className="hint">{dupont.formula_roa} · {dupont.formula_roe}</p>
          <table>
            <thead>
              <tr>
                <th>Período</th>
                <th className="num">Margen</th>
                <th className="num">Rotación de activos</th>
                <th className="num">Multiplicador</th>
                <th className="num">ROA</th>
                <th className="num">ROE</th>
              </tr>
            </thead>
            <tbody>
              {dupont.series.map((row: Record<string, string>) => (
                <tr key={row.serie}>
                  <td>{row.year}</td>
                  <td className="num">{formatPercent(row.margen)}</td>
                  <td className="num">{formatRatio(row.rotacion_activos)}</td>
                  <td className="num">{formatRatio(row.multiplicador)}</td>
                  <td className="num">{formatPercent(row.roa)}</td>
                  <td className="num">{formatPercent(row.roe)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h2>Comentario automático por categoría</h2>
          <p className="hint">Generado por reglas a partir de los resultados, sin IA.</p>
          {comments.map((comment) => (
            <div key={comment.category} style={{ marginBottom: 10 }}>
              <strong>{comment.category}</strong>
              <div style={{ fontSize: 12.5 }}>{comment.text}</div>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}

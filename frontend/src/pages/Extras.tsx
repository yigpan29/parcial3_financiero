import { Alert, Badge, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner } from '../components/common';
import { formatMoney, formatPercent, formatPoints, formatRatio, formatUnits } from '../format';
import { useApp } from '../state';

type Row = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

// "N/D — datos insuficientes: ..." -> texto corto para mostrar bajo el N/D.
function shortReason(reason: string | null | undefined): string {
  if (!reason) return '';
  return reason.replace(/^N\/D\s*[—:-]\s*/, '');
}

function MoneyOrNd({ value, reason }: { value: string | null | undefined; reason?: string | null }) {
  if (value === null || value === undefined) {
    return (
      <td className="num" title={reason ?? undefined}>
        <span className="nd">N/D</span>
        {reason ? <div className="muted nd-reason">{shortReason(reason)}</div> : null}
      </td>
    );
  }
  return <td className="num">{formatMoney(value)}</td>;
}

// Efecto en el flujo: se describe con palabras (libera / consume efectivo) en
// lugar de pintar en rojo todo número negativo.
function CashEffect({ value }: { value: string | null | undefined }) {
  const number = value === null || value === undefined ? null : Number(value);
  return (
    <>
      <td className="num">{formatMoney(value)}</td>
      <td className="muted" style={{ fontSize: 12 }}>
        {number === null ? '' : number > 0 ? 'libera efectivo' : number < 0 ? 'consume efectivo' : 'sin efecto'}
      </td>
    </>
  );
}

export function Extras() {
  const { result, loading, targetYear, baseYear } = useApp();

  if (loading && !result) return <Spinner />;
  if (!result || !targetYear) return <PageHead title="Indicadores complementarios" />;

  if (!result.extras) {
    return (
      <>
        <PageHead title="Indicadores complementarios" />
        <Alert level="aviso" title="Falta el período comparativo">
          Seleccione un período de comparación en la barra superior.
        </Alert>
      </>
    );
  }

  const extras = result.extras;
  const shield = extras.escudo_fiscal;
  const cost = extras.costo_despues_impuestos;
  const book = extras.valor_libros_pu;
  const products = extras.ventas_por_producto;
  const bridge = extras.utilidad_vs_flujo;
  const dupont = extras.dupont_descompuesto;
  const credit = extras.costo_politica_credito;
  const bookRows: Row[] = book.comparativo ?? [];
  const accountDetail: Row[] = bridge.desglose_por_cuenta?.[String(targetYear)] ?? [];

  return (
    <>
      <PageHead
        title="Indicadores complementarios"
        description="Siete indicadores calculados y trazables a partir de los datos capturados."
      >
        <ExportButtons module="indicadores" />
      </PageHead>

      <ProvisionalBanner validation={result.validation} />

      {/* 1 */}
      <div className="card" data-testid="ind-escudo">
        <h2>1 · Escudo fiscal de depreciación y amortización</h2>
        <p className="hint">{shield.formula}: {shield.substitution_display ?? shield.substitution}</p>
        <div className="grid-3">
          <Kpi label="Depreciación + amortización" value={formatMoney(shield.base)}
               sub={`${formatMoney(shield.depreciacion)} + ${formatMoney(shield.amortizacion)}`} />
          <Kpi testId="kpi-escudo-fiscal" label="Escudo fiscal teórico"
               value={formatMoney(shield.teorico ?? shield.valor)}
               sub="gasto no en efectivo × tasa de ISR" />
          <Kpi testId="kpi-ahorro-efectivo" label="Ahorro fiscal efectivo del período"
               value={formatMoney(shield.ahorro_efectivo)}
               sub={shield.ahorro_efectivo_display ?? shield.ahorro_efectivo_formula} />
        </div>
        {shield.advertencia ? (
          <Alert level="aviso" title="Escudo no aprovechado por completo">{shield.advertencia}</Alert>
        ) : null}
        <div className="table-scroll">
          <table style={{ marginTop: 10 }}>
            <thead>
              <tr>
                <th>Escenario</th>
                <th className="num">UAI</th>
                <th className="num">ISR</th>
                <th className="num">Utilidad neta</th>
                <th className="num">Flujo de operación</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Con depreciación y amortización (actual)</td>
                <td className="num">{formatMoney(shield.escenario_actual.uai)}</td>
                <td className="num">{formatMoney(shield.escenario_actual.isr)}</td>
                <td className="num">{formatMoney(shield.escenario_actual.utilidad_neta)}</td>
                <td className="num">{formatMoney(shield.escenario_actual.flujo_operacion)}</td>
              </tr>
              <tr data-testid="escudo-sin-gastos">
                <td>Sin esos gastos</td>
                <td className="num">{formatMoney(shield.escenario_sin_gastos.uai)}</td>
                <td className="num">{formatMoney(shield.escenario_sin_gastos.isr)}</td>
                <td className="num">{formatMoney(shield.escenario_sin_gastos.utilidad_neta)}</td>
                <td className="num">{formatMoney(shield.escenario_sin_gastos.flujo_operacion)}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className="footnote">{shield.escenario_sin_gastos.nota}</p>
      </div>

      {/* 2 */}
      <div className="card">
        <h2>2 · Costo después de impuestos</h2>
        <p className="hint">
          Teórico: {cost.formula}. Efectivo: {cost.formula_efectiva}.
        </p>
        {cost.advertencia ? (
          <Alert level="aviso" title="Ahorro fiscal limitado por pérdidas">{cost.advertencia}</Alert>
        ) : null}
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Concepto</th>
                <th className="num">Gasto</th>
                <th className="num">Ahorro fiscal teórico</th>
                <th className="num">Costo neto teórico</th>
                <th className="num">Ahorro fiscal efectivo</th>
                <th className="num">Costo neto efectivo</th>
                <th>Sustitución</th>
              </tr>
            </thead>
            <tbody>
              {cost.items.map((item: Row) => (
                <tr key={item.concepto}>
                  <td>{item.concepto}</td>
                  <td className="num">{formatMoney(item.gasto)}</td>
                  <td className="num">{formatMoney(item.ahorro_fiscal)}</td>
                  <td className="num">{formatMoney(item.costo_neto)}</td>
                  <td className="num">{formatMoney(item.ahorro_efectivo)}</td>
                  <td className="num">{formatMoney(item.costo_neto_efectivo)}</td>
                  <td className="formula">{item.substitution_display ?? item.substitution}</td>
                </tr>
              ))}
              <tr className="total">
                <td>Total</td>
                <td className="num">{formatMoney(cost.total.gasto)}</td>
                <td className="num">{formatMoney(cost.total.ahorro_fiscal)}</td>
                <td className="num">{formatMoney(cost.total.costo_neto)}</td>
                <td className="num">{formatMoney(cost.total.ahorro_efectivo)}</td>
                <td className="num">{formatMoney(cost.total.costo_neto_efectivo)}</td>
                <td />
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* 3 */}
      <div className="card" data-testid="ind-valor-libros">
        <h2>3 · Valor en libros, UPA, DPA y precio/utilidad</h2>
        <p className="hint">
          {book.valor_libros_formula} · {book.upa_formula} · {book.dpa_formula} · {book.pu_formula}
        </p>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Concepto</th>
                {bookRows.map((row) => <th key={row.year} className="num">{row.year}</th>)}
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Patrimonio común</td>
                {bookRows.map((row) => <td key={row.year} className="num">{formatMoney(row.patrimonio_comun)}</td>)}
              </tr>
              <tr>
                <td>Acciones en circulación</td>
                {bookRows.map((row) => <td key={row.year} className="num">{formatUnits(row.acciones)}</td>)}
              </tr>
              <tr className="subtotal" data-testid="fila-valor-libros">
                <td>Valor en libros por acción</td>
                {bookRows.map((row) => (
                  <td key={row.year} className="num" title={row.valor_libros_reason ?? undefined}>
                    {formatMoney(row.valor_libros)}
                    {row.valor_libros_reason
                      ? <div className="muted nd-reason">{shortReason(row.valor_libros_reason)}</div>
                      : null}
                  </td>
                ))}
              </tr>
              <tr>
                <td>Utilidad por acción (UPA)</td>
                {bookRows.map((row) => <MoneyOrNd key={row.year} value={row.upa} reason={row.upa_reason} />)}
              </tr>
              <tr>
                <td>Dividendo por acción (DPA)</td>
                {bookRows.map((row) => <MoneyOrNd key={row.year} value={row.dpa} reason={row.dpa_reason} />)}
              </tr>
              <tr>
                <td>Pago de dividendos (DPA / UPA)</td>
                {bookRows.map((row) => (
                  <td key={row.year} className="num" title={row.pago_dividendos_reason ?? undefined}>
                    {row.pago_dividendos === null ? <span className="nd">N/D</span> : formatPercent(row.pago_dividendos)}
                  </td>
                ))}
              </tr>
              <tr>
                <td>Precio de mercado</td>
                {bookRows.map((row) => (
                  <td key={row.year} className="num">
                    {row.precio_mercado === null ? <span className="nd">N/D</span> : formatMoney(row.precio_mercado)}
                  </td>
                ))}
              </tr>
              <tr>
                <td>Razón precio / utilidad (P/U)</td>
                {bookRows.map((row) => (
                  <td key={row.year} className="num" title={row.pu_reason ?? undefined}>
                    {row.pu === null ? <span className="nd">N/D</span> : formatRatio(row.pu)}
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
        <div className="grid-3" style={{ marginTop: 10 }}>
          <Kpi testId="kpi-pu" label={`Razón precio / utilidad (P/U) ${targetYear}`}
               value={book.pu === null ? 'N/D' : formatRatio(book.pu)}
               sub={book.pu_reason ?? book.pu_formula} />
          <Kpi label="Valor nominal (referencia)"
               value={formatMoney(book.valor_nominal)}
               sub="no se usa como precio de mercado" />
        </div>
        <p className="footnote">{book.precio_mercado_nota}</p>
      </div>

      {/* 4 */}
      <div className="card">
        <h2>4 · Ventas por producto</h2>
        <p className="hint">{products.formula}</p>
        {products.sin_datos ? (
          <Alert level="aviso" title="Sin datos por producto">{products.mensaje}</Alert>
        ) : (
          <>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Producto</th>
                    <th className="num">Unidades</th>
                    <th className="num">Precio unitario</th>
                    <th className="num">Importe</th>
                    <th className="num">Participación</th>
                  </tr>
                </thead>
                <tbody>
                  {products.items.map((item: Row) => (
                    <tr key={item.producto}>
                      <td>{item.producto}</td>
                      <td className="num">{formatUnits(item.unidades)}</td>
                      <td className="num">{formatMoney(item.precio_unitario)}</td>
                      <td className="num">{formatMoney(item.importe)}</td>
                      <td className="num">{formatPercent(item.participacion)}</td>
                    </tr>
                  ))}
                  <tr className="subtotal">
                    <td>Total de productos</td>
                    <td colSpan={2} />
                    <td className="num">{formatMoney(products.total_productos)}</td>
                    <td />
                  </tr>
                  <tr>
                    <td>Ventas brutas contables</td>
                    <td colSpan={2} />
                    <td className="num">{formatMoney(products.ventas_brutas_contables)}</td>
                    <td />
                  </tr>
                  <tr className="total">
                    <td>Diferencia</td>
                    <td colSpan={2} />
                    <td className={`num ${products.conciliado ? '' : 'neg'}`}>
                      {formatMoney(products.diferencia)}
                    </td>
                    <td>{products.conciliado ? 'Conciliado' : 'Revisar'}</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p className="footnote">{products.nota}</p>
          </>
        )}
      </div>

      {/* 5 */}
      <div className="card" data-testid="ind-utilidad-flujo">
        <h2>5 · Utilidad neta frente al flujo de operación</h2>
        <p className="hint">{bridge.formula}</p>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Período</th>
                <th className="num">Utilidad neta</th>
                <th className="num">Flujo de operación</th>
                <th className="num">Diferencia</th>
                <th>Tres grupos de capital de trabajo que más la explican</th>
              </tr>
            </thead>
            <tbody>
              {bridge.series.map((row: Row) => (
                <tr key={row.year} data-testid={`flujo-${row.year}`}>
                  <td>{row.year}</td>
                  <MoneyOrNd value={row.utilidad_neta} reason={row.reason} />
                  <MoneyOrNd value={row.flujo_operacion} reason={row.utilidad_neta === null ? null : row.reason} />
                  <td className="num">{formatMoney(row.diferencia)}</td>
                  <td style={{ fontSize: 12 }}>
                    {row.principales_grupos?.length ? (
                      <ul className="comment-list" style={{ margin: 0 }}>
                        {row.principales_grupos.map((group: Row) => (
                          <li key={group.grupo}>
                            {group.nombre}: <strong>{formatMoney(group.efecto)}</strong>{' '}
                            <span className="muted">({group.sentido})</span>
                          </li>
                        ))}
                      </ul>
                    ) : <span className="muted">{row.reason ?? 'N/D'}</span>}
                    {row.verificacion_agrupamiento?.cuadra === false ? (
                      <div className="neg">El agrupamiento no coincide con el total.</div>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="footnote">{bridge.nota}</p>
        <div className="grid-2" style={{ marginTop: 12 }}>
          <div>
            <h3>Puente completo {targetYear}</h3>
            <div className="table-scroll">
              <table>
                <tbody>
                  {bridge.puente.map((row: Row) => (
                    <tr key={row.concepto}>
                      <td>{row.concepto}</td>
                      <td className="num">{formatMoney(row.valor)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          <div>
            <h3>Desglose por cuenta {targetYear}</h3>
            <div className="table-scroll">
              <table>
                <tbody>
                  {accountDetail.map((row: Row) => (
                    <tr key={row.code}>
                      <td className="code">{row.code}</td>
                      <td>
                        {row.name}
                        {row.secondary_name ? <div className="alt-name">{row.secondary_name}</div> : null}
                      </td>
                      <CashEffect value={row.efecto} />
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      {/* 6 */}
      <div className="card" data-testid="ind-dupont">
        <h2>6 · Du Pont descompuesto por sustitución secuencial</h2>
        <p className="hint">{dupont.formula} · Orden: {dupont.orden}</p>
        {dupont.conciliado ? null : (
          <Alert level={dupont.suma_efectos === null ? 'aviso' : 'error'}
                 title={dupont.suma_efectos === null ? 'Descomposición no calculable'
                   : 'Conciliación financiera no válida'}>
            {dupont.conciliacion_mensaje}
          </Alert>
        )}
        <div className="grid-2">
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Paso</th>
                  <th>Descripción</th>
                  <th className="num">ROE</th>
                </tr>
              </thead>
              <tbody>
                {dupont.pasos.map((row: Row) => (
                  <tr key={row.paso}>
                    <td>{row.paso}</td>
                    <td>{row.descripcion}</td>
                    <td className="num">{formatPercent(row.valor)}</td>
                  </tr>
                ))}
                <tr>
                  <td />
                  <td className="muted">ROE directo {baseYear} / {targetYear}</td>
                  <td className="num muted">
                    {formatPercent(dupont.roe_directo_base)} / {formatPercent(dupont.roe_directo_objetivo)}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Factor</th>
                  <th>Cálculo</th>
                  <th className="num">Efecto</th>
                </tr>
              </thead>
              <tbody>
                {dupont.efectos.map((row: Row) => (
                  <tr key={row.factor}>
                    <td>{row.factor}</td>
                    <td className="formula">{row.detalle}</td>
                    <td className="num">{formatPoints(row.efecto)}</td>
                  </tr>
                ))}
                <tr className="subtotal">
                  <td>Suma de efectos</td>
                  <td className="formula">R3 − R0</td>
                  <td className="num">{formatPoints(dupont.suma_efectos)}</td>
                </tr>
                <tr className="total">
                  <td>Cambio del ROE Du Pont</td>
                  <td className="formula">ROE {targetYear} − ROE {baseYear}</td>
                  <td className="num">{formatPoints(dupont.cambio_roe)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <p className="footnote">
          <strong>Suma matemática:</strong>{' '}
          {dupont.suma_cuadra === null ? 'no calculable.'
            : 'la suma de los efectos iguala R3 − R0 (se cumple siempre por construcción).'}{' '}
          <strong>Conciliación financiera:</strong>{' '}
          <Badge status={dupont.conciliado ? 'favorable' : 'desfavorable'}>
            {dupont.conciliado ? 'válida' : 'no válida'}
          </Badge>{' '}
          {dupont.conciliado ? dupont.conciliacion_mensaje : null}
        </p>
        <p className="footnote">{dupont.nota_orden} {dupont.nota}</p>
      </div>

      {/* 7 */}
      <div className="card">
        <h2>7 · Costo de la política de crédito</h2>
        <p className="hint">{credit.formula}</p>
        <div className="grid-3">
          <Kpi label="PPC real (días)" value={formatRatio(credit.ppc_real)}
               sub={credit.ppc_substitution_display ?? undefined} />
          <Kpi label="PPC industria (días)" value={formatRatio(credit.ppc_industria)} />
          <Kpi label="Ventas diarias a crédito"
               value={formatMoney(credit.ventas_diarias_credito)} />
        </div>
        <Alert level={credit.valor === null ? 'aviso' : Number(credit.valor) > 0 ? 'aviso' : 'ok'}
               title={credit.valor === null ? 'No calculable' : 'Resultado'}>
          {credit.valor === null
            ? credit.reason
            : <>
                {credit.substitution_display ?? credit.substitution}.{' '}
                {credit.interpretacion}
              </>}
        </Alert>
      </div>
    </>
  );
}

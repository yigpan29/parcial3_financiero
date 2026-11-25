import { Alert, ExportButtons, Kpi, PageHead, ProvisionalBanner, Spinner } from '../components/common';
import { formatMoney, formatPercent, formatPoints, formatRatio, formatUnits } from '../format';
import { useApp } from '../state';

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
      <div className="card">
        <h2>1 · Escudo fiscal de depreciación y amortización</h2>
        <p className="hint">{shield.formula} = {shield.substitution}</p>
        <div className="grid-3">
          <Kpi label="Depreciación" value={formatMoney(shield.depreciacion)} />
          <Kpi label="Amortización" value={formatMoney(shield.amortizacion)} />
          <Kpi testId="kpi-escudo-fiscal" label="Escudo fiscal"
               value={formatMoney(shield.valor)}
               sub="ahorro de efectivo por deducibilidad" />
        </div>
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
            <tr>
              <td>Sin esos gastos</td>
              <td className="num">{formatMoney(shield.escenario_sin_gastos.uai)}</td>
              <td className="num">{formatMoney(shield.escenario_sin_gastos.isr)}</td>
              <td className="num">{formatMoney(shield.escenario_sin_gastos.utilidad_neta)}</td>
              <td className="num">{formatMoney(shield.escenario_sin_gastos.flujo_operacion)}</td>
            </tr>
          </tbody>
        </table>
        <p className="footnote">{shield.escenario_sin_gastos.nota}</p>
      </div>

      {/* 2 */}
      <div className="card">
        <h2>2 · Costo después de impuestos</h2>
        <p className="hint">{cost.formula}</p>
        <table>
          <thead>
            <tr>
              <th>Concepto</th>
              <th className="num">Gasto</th>
              <th className="num">Ahorro fiscal</th>
              <th className="num">Costo neto</th>
              <th>Sustitución</th>
            </tr>
          </thead>
          <tbody>
            {cost.items.map((item: Record<string, string>) => (
              <tr key={item.concepto}>
                <td>{item.concepto}</td>
                <td className="num">{formatMoney(item.gasto)}</td>
                <td className="num">{formatMoney(item.ahorro_fiscal)}</td>
                <td className="num">{formatMoney(item.costo_neto)}</td>
                <td className="formula">{item.substitution}</td>
              </tr>
            ))}
            <tr className="total">
              <td>Total</td>
              <td className="num">{formatMoney(cost.total.gasto)}</td>
              <td className="num">{formatMoney(cost.total.ahorro_fiscal)}</td>
              <td className="num">{formatMoney(cost.total.costo_neto)}</td>
              <td />
            </tr>
          </tbody>
        </table>
      </div>

      {/* 3 */}
      <div className="card">
        <h2>3 · Valor en libros, UPA, DPA y precio/utilidad</h2>
        <div className="grid-3">
          <Kpi label="Valor en libros por acción" value={formatMoney(book.valor_libros)}
               sub={book.valor_libros_substitution} />
          <Kpi label="UPA" value={formatMoney(book.upa)} sub={book.upa_formula} />
          <Kpi label="DPA" value={formatMoney(book.dpa)} sub={book.dpa_substitution} />
          <Kpi label="Precio de mercado"
               value={book.precio_mercado === null ? 'N/D' : formatMoney(book.precio_mercado)}
               sub="capturable en los parámetros del período" />
          <Kpi testId="kpi-pu" label="Razón precio / utilidad (P/U)"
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
            {products.items.map((item: Record<string, string>) => (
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
        <p className="footnote">{products.nota}</p>
      </div>

      {/* 5 */}
      <div className="card">
        <h2>5 · Utilidad neta frente al flujo de operación</h2>
        <p className="hint">{bridge.formula}</p>
        <table>
          <thead>
            <tr>
              <th>Período</th>
              <th className="num">Utilidad neta</th>
              <th className="num">Flujo de operación</th>
              <th className="num">Diferencia</th>
              <th>Nota</th>
            </tr>
          </thead>
          <tbody>
            {bridge.series.map((row: Record<string, string>) => (
              <tr key={row.year}>
                <td>{row.year}</td>
                <td className="num">{formatMoney(row.utilidad_neta)}</td>
                <td className="num">{formatMoney(row.flujo_operacion)}</td>
                <td className="num">{formatMoney(row.diferencia)}</td>
                <td className="muted" style={{ fontSize: 12 }}>{row.reason ?? ''}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="grid-2" style={{ marginTop: 12 }}>
          <div>
            <h3>Puente completo {targetYear}</h3>
            <table>
              <tbody>
                {bridge.puente.map((row: Record<string, string>) => (
                  <tr key={row.concepto}>
                    <td>{row.concepto}</td>
                    <td className="num">{formatMoney(row.valor)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div>
            <h3>Tres ajustes de capital de trabajo de mayor magnitud</h3>
            <table>
              <tbody>
                {bridge.principales_ajustes_capital_trabajo.map(
                  (row: Record<string, string>) => (
                    <tr key={row.code}>
                      <td className="code">{row.code}</td>
                      <td>
                        {row.name}
                        {row.secondary_name
                          ? <div className="alt-name">{row.secondary_name}</div>
                          : null}
                      </td>
                      <td className={`num ${Number(row.efecto) < 0 ? 'neg' : ''}`}>
                        {formatMoney(row.efecto)}
                      </td>
                    </tr>
                  ),
                )}
              </tbody>
            </table>
            <p className="footnote">{bridge.nota}</p>
          </div>
        </div>
      </div>

      {/* 6 */}
      <div className="card">
        <h2>6 · Du Pont descompuesto por sustitución secuencial</h2>
        <p className="hint">{dupont.formula} · Orden: {dupont.orden}</p>
        <div className="grid-2">
          <table>
            <thead>
              <tr>
                <th>Paso</th>
                <th>Descripción</th>
                <th className="num">ROE</th>
              </tr>
            </thead>
            <tbody>
              {dupont.pasos.map((row: Record<string, string>) => (
                <tr key={row.paso}>
                  <td>{row.paso}</td>
                  <td>{row.descripcion}</td>
                  <td className="num">{formatPercent(row.valor)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <table>
            <thead>
              <tr>
                <th>Factor</th>
                <th>Cálculo</th>
                <th className="num">Efecto</th>
              </tr>
            </thead>
            <tbody>
              {dupont.efectos.map((row: Record<string, string>) => (
                <tr key={row.factor}>
                  <td>{row.factor}</td>
                  <td className="formula">{row.detalle}</td>
                  <td className={`num ${Number(row.efecto) < 0 ? 'neg' : ''}`}>
                    {formatPoints(row.efecto)}
                  </td>
                </tr>
              ))}
              <tr className="subtotal">
                <td>Suma de efectos</td>
                <td className="formula">R3 − R0</td>
                <td className="num">{formatPoints(dupont.suma_efectos)}</td>
              </tr>
              <tr className="total">
                <td>Cambio del ROE</td>
                <td className="formula">ROE {targetYear} − ROE {baseYear}</td>
                <td className="num">{formatPoints(dupont.cambio_roe)}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className="footnote">
          {dupont.conciliado
            ? 'La suma de los efectos iguala exactamente el cambio del ROE.'
            : 'Atención: la suma de los efectos no iguala el cambio del ROE.'}{' '}
          {dupont.nota}
        </p>
      </div>

      {/* 7 */}
      <div className="card">
        <h2>7 · Costo de la política de crédito</h2>
        <p className="hint">{credit.formula}</p>
        <div className="grid-3">
          <Kpi label="PPC real (días)" value={formatRatio(credit.ppc_real)} />
          <Kpi label="PPC industria (días)" value={formatRatio(credit.ppc_industria)} />
          <Kpi label="Ventas diarias a crédito"
               value={formatMoney(credit.ventas_diarias_credito)} />
        </div>
        <Alert level={credit.valor === null ? 'aviso' : Number(credit.valor) > 0 ? 'aviso' : 'ok'}
               title={credit.valor === null ? 'No calculable' : 'Resultado'}>
          {credit.valor === null
            ? credit.reason
            : <>
                {credit.substitution} = {formatMoney(credit.valor)}.{' '}
                {credit.interpretacion}
              </>}
        </Alert>
      </div>
    </>
  );
}

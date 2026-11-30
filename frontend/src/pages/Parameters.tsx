import { useCallback, useEffect, useState } from 'react';
import { ApiError, api } from '../api';
import { Alert } from '../components/common';
import { formatMoney, formatPercent, unitSuffix } from '../format';
import { useApp } from '../state';

interface Props {
  onChanged: (message: string) => Promise<void> | void;
}

type ProductRow = {
  product: string;
  quantity: string;
  unit_price: string;
};

/** La fraccion se guarda como tal; la interfaz la muestra en por ciento. */
function percentValue(fraction: string | null): string {
  if (fraction === null || fraction === '') return '';
  const value = Number(fraction);
  if (!Number.isFinite(value)) return '';
  return String(Number((value * 100).toFixed(6)));
}

function fractionFromPercent(percent: string): string {
  const value = Number(percent);
  if (!Number.isFinite(value)) return percent;
  return String(Number((value / 100).toFixed(8)));
}

export function Parameters({ onChanged }: Props) {
  const { targetPeriod, scenario, meta, result, reportSave } = useApp();
  const [error, setError] = useState<string | null>(null);
  const [products, setProducts] = useState<ProductRow[]>([]);
  const [industry, setIndustry] = useState<{ ratio_key: string; value: string; unit: string }[]>([]);

  const load = useCallback(async () => {
    if (!targetPeriod) return;
    try {
      const [productPayload, industryPayload] = await Promise.all([
        api.products(targetPeriod.id),
        api.industry(targetPeriod.id),
      ]);
      setProducts(productPayload.items.map((item) => ({
        product: item.product, quantity: item.quantity, unit_price: item.unit_price,
      })));
      setIndustry(industryPayload.items);
    } catch (exception) {
      setError(exception instanceof ApiError ? exception.message : String(exception));
    }
  }, [targetPeriod]);

  useEffect(() => { void load(); }, [load]);

  if (!targetPeriod) return null;
  const isBase = Boolean(scenario?.is_base);

  // El motor toma los dividendos de la cuenta de la balanza cuando existe y
  // recurre al parametro solo si no hay ninguna. La interfaz refleja ese orden.
  const balanceOfPeriod = result?.meta.year === targetPeriod.year ? result.balance : null;
  const dividendsOrigin = balanceOfPeriod?.dividendos_origen ?? '';
  const dividendsFromLedger = dividendsOrigin.startsWith('cuenta');
  const dividendsAmount = balanceOfPeriod?.totals.dividendos_decretados ?? null;

  const saveParameter = async (field: string, value: unknown) => {
    reportSave('guardando');
    try {
      await api.putParameters(targetPeriod.id, { [field]: value });
      reportSave('guardado');
      await onChanged(`Parámetro ${field} actualizado.`);
    } catch (exception) {
      const message = exception instanceof ApiError ? exception.message : String(exception);
      reportSave('error', message);
      setError(message);
    }
  };

  const saveProducts = async () => {
    reportSave('guardando');
    try {
      await api.putProducts(targetPeriod.id, products.filter((row) => row.product.trim()));
      reportSave('guardado');
      await onChanged('Unidades y precios por producto actualizados.');
      await load();
    } catch (exception) {
      const message = exception instanceof ApiError ? exception.message : String(exception);
      reportSave('error', message);
      setError(message);
    }
  };

  const saveIndustry = async () => {
    reportSave('guardando');
    try {
      await api.putIndustry(targetPeriod.id, industry);
      reportSave('guardado');
      await onChanged('Referencias de industria actualizadas.');
      await load();
    } catch (exception) {
      const message = exception instanceof ApiError ? exception.message : String(exception);
      reportSave('error', message);
      setError(message);
    }
  };

  return (
    <>
      {error ? <Alert level="error" title="No se pudo guardar">{error}</Alert> : null}

      <div className="card">
        <h2>Parámetros del período {targetPeriod.year}</h2>
        <p className="hint">
          El impuesto sobre la renta no aparece aquí: siempre es calculado por el motor
          ({formatPercent(targetPeriod.tax_rate)} sobre la UAI positiva) y no admite edición.
        </p>
        <div className="grid-3">
          <label>
            Tasa de ISR (fracción)
            <input
              defaultValue={targetPeriod.tax_rate}
              readOnly={isBase}
              title={isBase
                ? 'La tasa queda fija en 25% para el caso Altamira.'
                : 'Editable en escenarios derivados.'}
              onBlur={(event) => {
                if (!isBase) void saveParameter('tax_rate', event.target.value);
              }}
              className="w-100"
            />
          </label>
          <label>
            Acciones comunes en circulación
            <input
              defaultValue={String(targetPeriod.shares)}
              onBlur={(event) => void saveParameter('shares', Number(event.target.value))}
              className="w-100"
            />
          </label>
          <label>
            Valor nominal por acción
            <input
              defaultValue={targetPeriod.par_value ?? ''}
              onBlur={(event) => void saveParameter('par_value', event.target.value || null)}
              className="w-100"
            />
          </label>
          <label>
            Días comerciales del año
            <input
              defaultValue={String(targetPeriod.commercial_days)}
              onBlur={(event) => void saveParameter(
                'commercial_days', Number(event.target.value))}
              className="w-100"
            />
          </label>
          <label>
            Ventas a crédito (%)
            <input
              key={`credito-${targetPeriod.id}`}
              defaultValue={percentValue(targetPeriod.credit_sales_fraction)}
              onBlur={(event) => void saveParameter(
                'credit_sales_fraction', fractionFromPercent(event.target.value))}
              className="w-100"
            />
          </label>
          <label>
            Dividendos declarados
            <input
              key={`dividendos-${targetPeriod.id}-${dividendsFromLedger ? 'balanza' : 'parametro'}`}
              defaultValue={dividendsFromLedger
                ? formatMoney(dividendsAmount ?? 0)
                : targetPeriod.dividends_declared ?? ''}
              readOnly={dividendsFromLedger}
              title={dividendsFromLedger
                ? `Tomados de la balanza (${dividendsOrigin}).`
                : 'Se usa solo si la balanza no registra los dividendos.'}
              placeholder="se toma de la balanza"
              onBlur={(event) => {
                if (!dividendsFromLedger) {
                  void saveParameter('dividends_declared', event.target.value || null);
                }
              }}
              className="w-100"
            />
          </label>
          <label>
            Precio de mercado por acción (para P/U)
            <input
              placeholder="no suministrado"
              defaultValue={targetPeriod.market_price ?? ''}
              onBlur={(event) => void saveParameter('market_price', event.target.value || null)}
              className="w-100"
            />
          </label>
        </div>
        <p className="footnote">
          Si no se captura el precio de mercado, la razón precio/utilidad queda en N/D: el
          valor nominal no se usa como precio. Los dividendos se toman de la balanza cuando
          están registrados en ella; el parámetro solo cubre su ausencia. El enunciado no
          registra ventas ni bajas de activos, así que las compras se derivan del cambio de
          saldo bruto sin declarar nada.
        </p>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <h2>Unidades y precios por producto</h2>
            <div className="row" style={{ gap: 6 }}>
              <button
                className="small"
                onClick={() => setProducts((current) => [
                  ...current, { product: '', quantity: '0', unit_price: '0' },
                ])}
              >
                + Producto
              </button>
              <button className="primary small" onClick={saveProducts}>Guardar productos</button>
            </div>
          </div>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Producto</th>
                  <th className="num" style={{ width: 120 }}>Unidades</th>
                  <th className="num" style={{ width: 120 }}>Precio</th>
                  <th className="num" style={{ width: 130 }}>Importe</th>
                  <th style={{ width: 60 }} />
                </tr>
              </thead>
              <tbody>
                {products.map((row, index) => (
                  <tr key={index}>
                    <td>
                      <input
                        value={row.product}
                        className="w-100"
                        onChange={(event) => setProducts((current) => current.map(
                          (item, position) => (position === index
                            ? { ...item, product: event.target.value } : item),
                        ))}
                      />
                    </td>
                    <td className="num input-cell">
                      <input
                        className="cell-input"
                        value={row.quantity}
                        onChange={(event) => setProducts((current) => current.map(
                          (item, position) => (position === index
                            ? { ...item, quantity: event.target.value } : item),
                        ))}
                      />
                    </td>
                    <td className="num input-cell">
                      <input
                        className="cell-input"
                        value={row.unit_price}
                        onChange={(event) => setProducts((current) => current.map(
                          (item, position) => (position === index
                            ? { ...item, unit_price: event.target.value } : item),
                        ))}
                      />
                    </td>
                    <td className="num calc-cell">
                      {formatMoney(Number(row.quantity) * Number(row.unit_price))}
                    </td>
                    <td>
                      <button
                        className="ghost small"
                        onClick={() => setProducts((current) => current.filter(
                          (_item, position) => position !== index,
                        ))}
                      >
                        Quitar
                      </button>
                    </td>
                  </tr>
                ))}
                {!products.length ? (
                  <tr><td colSpan={5} className="muted">Sin productos capturados.</td></tr>
                ) : null}
              </tbody>
            </table>
          </div>
          <p className="footnote">
            La suma se compara con las ventas brutas contables en Indicadores
            complementarios; la diferencia se muestra siempre.
          </p>
        </div>

        <div className="card">
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <h2>Referencias de industria</h2>
            <button className="primary small" onClick={saveIndustry}>Guardar referencias</button>
          </div>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Razón</th>
                  <th className="num" style={{ width: 130 }}>Valor</th>
                  <th style={{ width: 110 }}>Unidad</th>
                </tr>
              </thead>
              <tbody>
                {industry.map((row, index) => {
                  const definition = meta?.ratios.find((item) => item.key === row.ratio_key);
                  return (
                    <tr key={row.ratio_key}>
                      <td>
                        {definition?.label ?? row.ratio_key}
                        <div className="formula">{definition?.formula ?? ''}</div>
                      </td>
                      <td className="num input-cell">
                        <input
                          className="cell-input"
                          value={row.value}
                          onChange={(event) => setIndustry((current) => current.map(
                            (item, position) => (position === index
                              ? { ...item, value: event.target.value } : item),
                          ))}
                        />
                      </td>
                      <td className="muted">{unitSuffix(row.unit) || row.unit}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="footnote">
            Los porcentajes se guardan como fracción (0.045 = 4.50%).
          </p>
        </div>
      </div>
    </>
  );
}

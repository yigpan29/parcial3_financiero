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

export function Parameters({ onChanged }: Props) {
  const { targetPeriod, scenario, meta, reportSave } = useApp();
  const [error, setError] = useState<string | null>(null);
  const [products, setProducts] = useState<ProductRow[]>([]);
  const [industry, setIndustry] = useState<{ ratio_key: string; value: string; unit: string }[]>([]);
  const [movements, setMovements] = useState<{
    id: number; account_code: string; account_name: string; section: string;
    movement_type: string; amount: string; non_cash: boolean; note: string | null;
  }[]>([]);
  const [movementDraft, setMovementDraft] = useState({
    account_code: '', section: 'inversion', movement_type: 'compra', amount: '', note: '', non_cash: false,
  });

  const load = useCallback(async () => {
    if (!targetPeriod) return;
    try {
      const [productPayload, industryPayload, movementPayload] = await Promise.all([
        api.products(targetPeriod.id),
        api.industry(targetPeriod.id),
        api.movements(targetPeriod.id),
      ]);
      setProducts(productPayload.items.map((item) => ({
        product: item.product, quantity: item.quantity, unit_price: item.unit_price,
      })));
      setIndustry(industryPayload.items);
      setMovements(movementPayload.items as typeof movements);
    } catch (exception) {
      setError(exception instanceof ApiError ? exception.message : String(exception));
    }
  }, [targetPeriod]);

  useEffect(() => { void load(); }, [load]);

  if (!targetPeriod) return null;
  const isBase = Boolean(scenario?.is_base);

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

  const addMovement = async () => {
    reportSave('guardando');
    try {
      await api.addMovement(targetPeriod.id, movementDraft);
      reportSave('guardado');
      setMovementDraft({ ...movementDraft, amount: '', note: '' });
      await onChanged('Movimiento complementario registrado.');
      await load();
    } catch (exception) {
      const message = exception instanceof ApiError ? exception.message : String(exception);
      reportSave('error', message);
      setError(message);
    }
  };

  const removeMovement = async (id: number) => {
    reportSave('guardando');
    try {
      await api.deleteMovement(targetPeriod.id, id);
      reportSave('guardado');
      await onChanged('Movimiento eliminado.');
      await load();
    } catch (exception) {
      reportSave('error', String(exception));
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
            Fracción de ventas a crédito
            <input
              defaultValue={targetPeriod.credit_sales_fraction}
              onBlur={(event) => void saveParameter(
                'credit_sales_fraction', event.target.value)}
              className="w-100"
            />
          </label>
          <label>
            Dividendos declarados
            <input
              defaultValue={targetPeriod.dividends_declared ?? ''}
              onBlur={(event) => void saveParameter(
                'dividends_declared', event.target.value || null)}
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
          <label>
            Tipo de período
            <input value={targetPeriod.input_type_label} readOnly className="w-100" />
          </label>
          <label style={{ alignSelf: 'end' }}>
            <input
              type="checkbox"
              defaultChecked={targetPeriod.no_asset_disposals}
              onChange={(event) => void saveParameter(
                'no_asset_disposals', event.target.checked)}
            />{' '}
            Sin ventas ni bajas de activos en el período
          </label>
        </div>
        <p className="footnote">
          Si no se captura el precio de mercado, la razón precio/utilidad queda en N/D: el
          valor nominal no se usa como precio.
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

      <div className="card">
        <h2>Movimientos complementarios de flujo de efectivo</h2>
        <p className="hint">
          Declare todos los cobros y pagos de una cuenta cuando su variación no los represente.
          En ventas o bajas, registre la contraprestación y el valor en libros por separado.
          Para una operación sin efectivo, registre las cuentas afectadas.
        </p>
        <div className="row" style={{ marginBottom: 10 }}>
          <input
            placeholder="Código de cuenta"
            value={movementDraft.account_code}
            onChange={(event) => setMovementDraft(
              { ...movementDraft, account_code: event.target.value })}
            style={{ width: 150 }}
          />
          <select
            value={movementDraft.section}
            onChange={(event) => setMovementDraft(
              { ...movementDraft, section: event.target.value })}
          >
            <option value="operacion">Operación</option>
            <option value="inversion">Inversión</option>
            <option value="financiamiento">Financiamiento</option>
          </select>
          <select
            value={movementDraft.movement_type}
            onChange={(event) => setMovementDraft({
              ...movementDraft, movement_type: event.target.value,
              ...(event.target.value === 'valor_en_libros_baja' ? { section: 'inversion', non_cash: true } : {}),
              ...(event.target.value === 'reclasificacion' ? { non_cash: true } : {}),
            })}
          >
            <option value="compra">Compra</option>
            <option value="venta">Venta</option>
            <option value="baja">Baja</option>
            <option value="prestamo">Préstamo recibido</option>
            <option value="pago_deuda">Pago de deuda</option>
            <option value="aporte">Aporte de capital</option>
            <option value="dividendo">Dividendo pagado</option>
            <option value="reclasificacion">Reclasificación</option>
            <option value="ajuste">Ajuste</option>
            <option value="valor_en_libros_baja">Valor en libros de la baja</option>
          </select>
          <input
            placeholder={movementDraft.movement_type === 'valor_en_libros_baja'
              ? 'Valor en libros de la baja' : 'Importe con signo de efectivo'}
            value={movementDraft.amount}
            onChange={(event) => setMovementDraft(
              { ...movementDraft, amount: event.target.value })}
            style={{ width: 190 }}
          />
          <input
            placeholder="Nota"
            value={movementDraft.note}
            onChange={(event) => setMovementDraft({ ...movementDraft, note: event.target.value })}
            style={{ flex: 1, minWidth: 160 }}
          />
          <label className="row">
            <input type="checkbox" checked={movementDraft.non_cash}
              disabled={['valor_en_libros_baja', 'reclasificacion'].includes(movementDraft.movement_type)}
              onChange={(event) => setMovementDraft({ ...movementDraft, non_cash: event.target.checked })} />
            Sin efectivo
          </label>
          <button
            className="primary"
            disabled={!movementDraft.account_code || !movementDraft.amount}
            onClick={addMovement}
          >
            Registrar
          </button>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th style={{ width: 100 }}>Cuenta</th>
                <th>Descripción</th>
                <th style={{ width: 130 }}>Sección</th>
                <th style={{ width: 120 }}>Tipo</th>
                <th className="num" style={{ width: 140 }}>Importe</th>
                <th style={{ width: 70 }} />
              </tr>
            </thead>
            <tbody>
              {movements.map((row) => (
                <tr key={String(row.id)}>
                  <td className="code">{row.account_code}</td>
                  <td>{row.account_name}{row.note ? ` · ${row.note}` : ''}</td>
                  <td>{row.section}</td>
                  <td>{row.movement_type}{row.non_cash ? ' · Sin efectivo' : ''}</td>
                  <td className="num">{formatMoney(row.amount)}</td>
                  <td>
                    <button
                      className="ghost small"
                      onClick={() => void removeMovement(Number(row.id))}
                    >
                      Quitar
                    </button>
                  </td>
                </tr>
              ))}
              {!movements.length ? (
                <tr><td colSpan={6} className="muted">
                  Sin movimientos declarados: las compras se infieren del cambio de saldo bruto.
                </td></tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}

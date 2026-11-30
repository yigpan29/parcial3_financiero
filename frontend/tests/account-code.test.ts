import assert from 'node:assert/strict';
import { test } from 'node:test';
import { canonicalPart, codePrefix, compatibleCashflows, editSegment, splitCode } from '../src/accountCode.ts';

test('las etiquetas limitan el flujo sin que su orden elija un concepto incorrecto', () => {
  const buckets = { activo_corriente: ['operacion', 'inversion', 'conciliacion_caja'],
    gasto_operativo: ['utilidad_neta', 'ajuste_no_monetario'] };
  const tags = { caja: ['conciliacion_caja'], inventario: ['operacion'],
    depreciacion_amortizacion: ['ajuste_no_monetario'] };
  assert.deepEqual(compatibleCashflows('activo_corriente', ['inventario'], buckets, tags), ['operacion']);
  assert.deepEqual(compatibleCashflows('activo_corriente', ['caja', 'inventario'], buckets, tags), []);
  assert.deepEqual(compatibleCashflows('activo_corriente', ['inventario', 'caja'], buckets, tags), []);
  assert.deepEqual(compatibleCashflows('gasto_operativo', ['depreciacion_amortizacion'], buckets, tags), ['ajuste_no_monetario']);
  assert.deepEqual(compatibleCashflows('gasto_operativo', ['sueldos'], buckets, tags), buckets.gasto_operativo);
  assert.deepEqual(compatibleCashflows('', [], buckets, tags), []);
});

test('los cuatro segmentos mantienen ceros y una sola identidad', () => {
  assert.equal(codePrefix(['1', '01', '2', '5'], 4), '1.1.02.05');
  assert.equal(codePrefix(['1', '1', '02', ''], 4), '');
  assert.deepEqual(splitCode('1.1.02.05'), ['1', '1', '02', '05']);
});

test('no admite raiz fuera de 1–6 ni segmentos cero o mayores a 99', () => {
  for (const value of ['0', '7', 'a']) assert.equal(canonicalPart(value, 0), '');
  for (const value of ['00', '0', '100', '-1', '1.2']) assert.equal(canonicalPart(value, 3), '');
  assert.equal(canonicalPart('99', 3), '99');
});

test('cambiar un padre limpia los segmentos que dependen de el', () => {
  assert.deepEqual(editSegment(['1', '1', '02', '05'], 0, '6'), ['6', '', '', '']);
  assert.deepEqual(editSegment(['1', '1', '02', '05'], 1, '2'), ['1', '2', '', '']);
  assert.deepEqual(editSegment(['1', '1', '02', '05'], 2, '03'), ['1', '1', '03', '']);
});

test('cambiar formato o cuarto segmento conserva los niveles anteriores', () => {
  assert.deepEqual(editSegment(['1', '1', '2', '05'], 2, '02'), ['1', '1', '02', '05']);
  assert.deepEqual(editSegment(['1', '1', '02', '05'], 3, '06'), ['1', '1', '02', '06']);
});

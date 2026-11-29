// Presentación de los estados: subtotales redundantes y fórmulas desplegables (ƒ).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { formatSubstitution } from '../src/format.ts';
import { hideRedundantSubtotals, redundantSubtotalKeys } from '../src/reportLines.ts';

type Line = { key: string; kind: string; sources: string[]; account_code: string | null };
const line = (key: string, kind: string, sources: string[] = [], account_code: string | null = null): Line =>
  ({ key, kind, sources, account_code });

// Estructura real del estado de resultados 2025 (claves y códigos del catálogo).
const INCOME: Line[] = [
  line('h_ingresos', 'grupo'),
  line('ing:4.4.01', 'detalle', ['4.4.01'], '4.4.01'),
  line('ventas_brutas', 'subtotal', ['4.4.01']),
  line('dev:4.4.02', 'detalle', ['4.4.02'], '4.4.02'),
  line('devoluciones', 'subtotal', ['4.4.02']),
  line('ventas_netas', 'total', ['4.4.01', '4.4.02']),
  line('h_costos', 'grupo'),
  line('cos:5.4.01', 'detalle', ['5.4.01'], '5.4.01'),
  line('cos:5.4.02', 'detalle', ['5.4.02'], '5.4.02'),
  line('costo_ventas', 'subtotal', ['5.4.01', '5.4.02']),
  line('h_nooper', 'grupo'),
  line('ino:4.3.04', 'detalle', ['4.3.04'], '4.3.04'),
  line('int:6.3.01', 'detalle', ['6.3.01'], '6.3.01'),
  line('ono:6.7.01', 'detalle', ['6.7.01'], '6.7.01'),
  line('ingresos_no_operativos', 'subtotal', ['4.3.04']),
  line('intereses', 'subtotal', ['6.3.01']),
  line('otros_no_operativos', 'subtotal', ['6.7.01']),
  line('uai', 'total'),
  line('isr', 'subtotal'),
  line('utilidad_neta', 'total'),
];

test('se ocultan solo los subtotales que repiten una única cuenta visible', () => {
  assert.deepEqual([...redundantSubtotalKeys(INCOME, INCOME)].sort(), [
    'devoluciones', 'ingresos_no_operativos', 'intereses', 'otros_no_operativos', 'ventas_brutas',
  ]);
  const shown = hideRedundantSubtotals(INCOME, INCOME).map((item) => item.key);
  // Las cuentas reales, el subtotal de varias cuentas, el ISR y los totales se conservan.
  for (const key of ['ing:4.4.01', 'dev:4.4.02', 'int:6.3.01', 'ono:6.7.01', 'ino:4.3.04',
    'costo_ventas', 'ventas_netas', 'uai', 'isr', 'utilidad_neta']) {
    assert.ok(shown.includes(key), key);
  }
  // Se mantiene el orden contable.
  assert.deepEqual(shown, INCOME.map((item) => item.key).filter((key) => shown.includes(key)));
});

test('un subtotal de una cuenta se conserva si el año base agrupa otra cuenta', () => {
  const base: Line[] = [
    line('int:6.3.01', 'detalle', ['6.3.01'], '6.3.01'),
    line('int:6.3.02', 'detalle', ['6.3.02'], '6.3.02'),
    line('intereses', 'subtotal', ['6.3.01', '6.3.02']),
  ];
  assert.ok(!redundantSubtotalKeys(INCOME, base).has('intereses'));
});

test('un subtotal sin su cuenta visible no se oculta', () => {
  const lines: Line[] = [line('intereses', 'subtotal', ['6.3.01'])];
  assert.deepEqual(hideRedundantSubtotals(lines), lines);
});

test('fórmulas desplegables con separador de miles, signo menos y resultado', () => {
  assert.equal(formatSubstitution('9311000.00 - 6271000.00', '3040000.00'),
    '9,311,000 − 6,271,000 = 3,040,000');
  assert.equal(formatSubstitution('518000.00 + 12000.00 - 214000.00 - 38000.00', '278000'),
    '518,000 + 12,000 − 214,000 − 38,000 = 278,000');
  assert.equal(formatSubstitution('278000.00 x 0.250000', '69500'), '278,000 × 0.25 = 69,500');
  assert.equal(formatSubstitution('208500.00000000 / 200000', '1.0425'), '208,500 / 200,000 = 1.04');
});

test('se conservan los signos negativos y los decimales necesarios', () => {
  assert.equal(formatSubstitution('-40000.00 - -32000.00', '-8000'), '−40,000 − −32,000 = −8,000');
  assert.equal(formatSubstitution('-(60000.00 - 120000.00)', '60000'), '−(60,000 − 120,000) = 60,000');
  assert.equal(formatSubstitution('208500.00000000 + 426000.00 + -440000.00', '194500'),
    '208,500 + 426,000 + −440,000 = 194,500');
  assert.equal(formatSubstitution('1234.56 + 0.5'), '1,234.56 + 0.5');
  assert.equal(formatSubstitution(''), '');
});

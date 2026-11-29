// Filtro por grupo del análisis horizontal y vertical. Las filas reproducen la
// estructura real que entrega el backend (claves, tipos y códigos del catálogo).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { filterAnalysisRows } from '../src/analysisFilter.ts';

type Row = { key: string; kind: string; account_code: string | null };
const r = (key: string, kind: string, account_code: string | null = null): Row => ({ key, kind, account_code });

const BALANCE: Row[] = [
  r('h_activo_corriente', 'grupo'),
  r('activo_corriente:1.1.01.03', 'detalle', '1.1.01.03'),
  r('activo_corriente:1.1.03', 'detalle', '1.1.03'),
  r('activo_corriente:1.1.10', 'detalle', '1.1.10'),
  r('activo_corriente', 'subtotal'),
  r('h_activo_fijo', 'grupo'),
  r('activo_fijo:1.2.13', 'detalle', '1.2.13'),
  r('activo_fijo:1.2.11.05', 'detalle', '1.2.11.05'),
  r('activo_fijo', 'subtotal'),
  r('activos_totales', 'total'),
  r('h_pasivo_corriente', 'grupo'),
  r('pasivo_corriente:2.1.02.02', 'detalle', '2.1.02.02'),
  r('pasivo_corriente', 'subtotal'),
  r('h_pasivo_largo', 'grupo'),
  r('pasivo_largo:2.2.01', 'detalle', '2.2.01'),
  r('pasivo_largo', 'subtotal'),
  r('pasivos_totales', 'subtotal'),
  r('h_patrimonio', 'grupo'),
  r('patrimonio:3.1.01', 'detalle', '3.1.01'),
  r('ret_inicial', 'info'),
  r('ret_utilidad', 'info'),
  r('ret_dividendos', 'info'),
  r('retenidas_cierre', 'detalle', '3.4.01.01'),
  r('patrimonio', 'subtotal'),
  r('pasivo_patrimonio', 'total'),
];

const INCOME: Row[] = [
  r('h_ingresos', 'grupo'),
  r('ing:4.4.01', 'detalle', '4.4.01'),
  r('dev:4.4.02', 'detalle', '4.4.02'),
  r('ventas_netas', 'total'),
  r('h_costos', 'grupo'),
  r('cos:5.4.01', 'detalle', '5.4.01'),
  r('costo_ventas', 'subtotal'),
  r('utilidad_bruta', 'total'),
  r('h_opex', 'grupo'),
  r('gop:6.1.01', 'detalle', '6.1.01'),
  r('gastos_operativos', 'subtotal'),
  r('uaii', 'total'),
  r('h_nooper', 'grupo'),
  r('ino:4.3.04', 'detalle', '4.3.04'),
  r('int:6.3.01', 'detalle', '6.3.01'),
  r('ono:6.7.01', 'detalle', '6.7.01'),
  r('uai', 'total'),
  r('isr', 'subtotal'),
  r('utilidad_neta', 'total'),
  r('upa', 'total'),
];

const keys = (rows: Row[]) => rows.map((row) => row.key);

test('sin filtro se muestran todas las filas, sin duplicar ni reordenar', () => {
  const result = filterAnalysisRows(BALANCE, '');
  assert.deepEqual(keys(result.rows), keys(BALANCE));
  assert.deepEqual(result.generalTotals, []);
});

test('Activos: solo cuentas de activo y sus subtotales; totales generales aparte', () => {
  const result = filterAnalysisRows(BALANCE, '1');
  assert.deepEqual(keys(result.rows), [
    'h_activo_corriente', 'activo_corriente:1.1.01.03', 'activo_corriente:1.1.03',
    'activo_corriente:1.1.10', 'activo_corriente',
    'h_activo_fijo', 'activo_fijo:1.2.13', 'activo_fijo:1.2.11.05', 'activo_fijo',
  ]);
  // Ningún subtotal ni encabezado de pasivos o capital.
  assert.ok(!keys(result.rows).some((key) => /pasivo|patrimonio|retenidas/.test(key)));
  assert.deepEqual(keys(result.generalTotals), ['activos_totales', 'pasivos_totales', 'pasivo_patrimonio']);
});

test('Pasivos: secciones de pasivo; Total pasivos va con los totales generales', () => {
  const result = filterAnalysisRows(BALANCE, '2');
  assert.deepEqual(keys(result.rows), [
    'h_pasivo_corriente', 'pasivo_corriente:2.1.02.02', 'pasivo_corriente',
    'h_pasivo_largo', 'pasivo_largo:2.2.01', 'pasivo_largo',
  ]);
  assert.ok(keys(result.generalTotals).includes('pasivos_totales'));
});

test('Capital: incluye el desglose informativo de utilidades retenidas', () => {
  const result = filterAnalysisRows(BALANCE, '3');
  assert.deepEqual(keys(result.rows), [
    'h_patrimonio', 'patrimonio:3.1.01', 'ret_inicial', 'ret_utilidad', 'ret_dividendos',
    'retenidas_cierre', 'patrimonio',
  ]);
});

test('Ingresos: ventas y devoluciones, y el ingreso financiero sin pérdidas ni intereses', () => {
  const result = filterAnalysisRows(INCOME, '4');
  assert.deepEqual(keys(result.rows), [
    'h_ingresos', 'ing:4.4.01', 'dev:4.4.02', 'h_nooper', 'ino:4.3.04',
  ]);
  assert.deepEqual(keys(result.generalTotals),
    ['ventas_netas', 'utilidad_bruta', 'uaii', 'uai', 'isr', 'utilidad_neta', 'upa']);
});

test('Costos y gastos: sin categorías vacías', () => {
  assert.deepEqual(keys(filterAnalysisRows(INCOME, '5').rows), ['h_costos', 'cos:5.4.01', 'costo_ventas']);
  assert.deepEqual(keys(filterAnalysisRows(INCOME, '6').rows),
    ['h_opex', 'gop:6.1.01', 'gastos_operativos', 'h_nooper', 'int:6.3.01', 'ono:6.7.01']);
});

test('un subtotal con cuentas de otro grupo no se muestra junto a cuentas parciales', () => {
  const mixed: Row[] = [
    r('h_x', 'grupo'), r('x:1.1', 'detalle', '1.1'), r('x:2.1', 'detalle', '2.1'), r('x', 'subtotal'),
  ];
  const result = filterAnalysisRows(mixed, '1');
  assert.deepEqual(keys(result.rows), ['h_x', 'x:1.1']);
});

test('grupo sin cuentas en el estado: tabla vacía y sin totales', () => {
  const result = filterAnalysisRows(INCOME, '1');
  assert.equal(result.hasMatches, false);
  assert.deepEqual(result.rows, []);
  assert.deepEqual(result.generalTotals, []);
});

test('el prefijo respeta los niveles del código (1 no incluye 10.x)', () => {
  const rows: Row[] = [r('h', 'grupo'), r('a', 'detalle', '1.1'), r('b', 'detalle', '10.1'), r('s', 'subtotal')];
  assert.deepEqual(keys(filterAnalysisRows(rows, '1').rows), ['h', 'a']);
});

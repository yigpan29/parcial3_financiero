// Pruebas de presentación del módulo de razones (sin dependencias extra):
//   npm test   ->   node --experimental-strip-types --test tests/*.test.ts
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  differenceTone, formatByUnit, formatDifference, formatEarningsPerShare,
  formatIncomeMoney, formatResult, formatSubstitution, toneClass,
} from '../src/format.ts';

test('resultados muestra centavos exactos y hasta seis decimales en la UPA', () => {
  assert.equal(formatIncomeMoney('9007199254740992.01'), '9,007,199,254,740,992.01');
  assert.equal(formatIncomeMoney('-69.825'), '(69.83)');
  assert.equal(formatIncomeMoney('-0.0001'), '0.00');
  assert.equal(formatEarningsPerShare('2.291250'), '2.29125');
  assert.equal(formatEarningsPerShare('1.0425'), '1.0425');
  assert.equal(formatEarningsPerShare(null), 'N/D');
  assert.equal(formatSubstitution('208500 / 200000', '1.0425', true), '208,500 / 200,000 = 1.0425');
});

test('análisis horizontal: el color sigue el efecto calificado, no el signo', () => {
  assert.equal(toneClass('favorable'), 'pos');
  assert.equal(toneClass('desfavorable'), 'neg');
  assert.equal(toneClass('neutral'), '');     // partidas de balance y contracuentas
  assert.equal(toneClass(undefined), '');
});

test('las diferencias de razones en porcentaje se muestran en puntos porcentuales', () => {
  assert.equal(formatDifference('-0.02260713', 'porcentaje'), '-2.26 pp');
  assert.equal(formatDifference('0.0506977', 'porcentaje'), '5.07 pp');
  assert.equal(formatDifference('-0.81', 'veces'), '-0.81');
  assert.equal(formatDifference(null, 'porcentaje'), 'N/D');
});

test('el color de la diferencia depende de la dirección favorable, no del signo', () => {
  // Margen (mayor es favorable)
  assert.equal(differenceTone('-0.0226', 'mayor'), 'neg');
  assert.equal(differenceTone('0.01', 'mayor'), 'pos');
  // PPC y deudas/activos (menor es favorable): positivo es desfavorable
  assert.equal(differenceTone('5.07', 'menor'), 'neg');
  assert.equal(differenceTone('-1.84', 'menor'), 'pos');
  assert.equal(differenceTone('0', 'menor'), '');
  assert.equal(differenceTone(null, 'mayor'), '');
});

test('el resultado de una fórmula en porcentaje no duplica el símbolo %', () => {
  assert.equal(formatResult('0.0223929', 'porcentaje'), '2.24%');
  assert.equal(formatResult('2.4205607', 'veces'), '2.42 veces');
  assert.equal(formatResult('50.0698', 'dias'), '50.07 días');
  assert.equal(formatResult(null, 'veces'), 'N/D');
});

test('los valores usan separador de miles y dos decimales', () => {
  assert.equal(formatByUnit('0.5506977', 'porcentaje'), '55.07%');
  assert.equal(formatByUnit('1234.5', 'veces'), '1,234.50');
});

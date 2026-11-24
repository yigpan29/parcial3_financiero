// Formato de presentacion: dos decimales, separador de miles y negativos entre
// parentesis. Los calculos se hacen en el backend con Decimal; aqui solo se
// muestra lo que llega.

export type Num = string | number | null | undefined;

export const ND = 'N/D';

export function toNumber(value: Num): number | null {
  if (value === null || value === undefined || value === '') return null;
  const parsed = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

const money = new Intl.NumberFormat('es-PA', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const plain = new Intl.NumberFormat('es-PA', { maximumFractionDigits: 0 });

export function formatMoney(value: Num, fallback = ND): string {
  const number = toNumber(value);
  if (number === null) return fallback;
  const text = money.format(Math.abs(number));
  return number < 0 ? `(${text})` : text;
}

export function formatPercent(value: Num, fallback = ND): string {
  const number = toNumber(value);
  if (number === null) return fallback;
  return `${money.format(number * 100)}%`;
}

export function formatPoints(value: Num, fallback = ND): string {
  const number = toNumber(value);
  if (number === null) return fallback;
  const text = money.format(Math.abs(number * 100));
  return `${number < 0 ? '-' : ''}${text} pp`;
}

export function formatRatio(value: Num, fallback = ND): string {
  const number = toNumber(value);
  if (number === null) return fallback;
  return money.format(number);
}

export function formatUnits(value: Num, fallback = ND): string {
  const number = toNumber(value);
  if (number === null) return fallback;
  return Number.isInteger(number) ? plain.format(number) : money.format(number);
}

export function formatByUnit(value: Num, unit: string, fallback = ND): string {
  if (unit === 'porcentaje') return formatPercent(value, fallback);
  if (unit === 'veces' || unit === 'dias') return formatRatio(value, fallback);
  return formatMoney(value, fallback);
}

export function unitSuffix(unit: string): string {
  if (unit === 'veces') return 'veces';
  if (unit === 'dias') return 'días';
  if (unit === 'porcentaje') return '%';
  return '';
}

export function isNegative(value: Num): boolean {
  const number = toNumber(value);
  return number !== null && number < 0;
}

// Entrada del usuario -> texto normalizado que entiende el backend.
export function normalizeInput(raw: string): string {
  const text = raw.trim().replace(/\s/g, '').replace(/\$/g, '');
  if (text === '') return '0';
  const negative = text.startsWith('(') && text.endsWith(')');
  const body = (negative ? text.slice(1, -1) : text).replace(/,/g, '');
  return negative ? `-${body}` : body;
}

export function isNumericInput(raw: string): boolean {
  const text = normalizeInput(raw);
  return /^-?\d*(\.\d*)?$/.test(text) && text !== '-' && text !== '';
}

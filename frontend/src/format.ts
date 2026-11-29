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

const perShare = new Intl.NumberFormat('es-PA', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 6,
});
const traceDecimal = new Intl.NumberFormat('en-US', { maximumFractionDigits: 20 });

// Intl admite cadenas decimales exactas aunque TypeScript solo declare números y BigInt.
function decimalText(value: Num, formatter: Intl.NumberFormat, fallback: string): string {
  if (value == null || !/^[+-]?\d+(?:\.\d+)?(?:e[+-]?\d+)?$/i.test(String(value))) return fallback;
  const raw = String(value);
  const format = formatter.format as unknown as (amount: string) => string;
  const amount = format(raw.replace(/^-/, ''));
  return raw.startsWith('-') && amount !== format('0') ? `(${amount})` : amount;
}

export function formatIncomeMoney(value: Num, fallback = ND): string {
  return decimalText(value, money, fallback);
}

export function formatEarningsPerShare(value: Num): string {
  return decimalText(value, perShare, ND);
}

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

// Diferencia contra la industria: las razones en porcentaje se restan en
// puntos porcentuales (pp); las demás conservan su unidad (veces o días).
export function formatDifference(value: Num, unit: string, fallback = ND): string {
  if (unit === 'porcentaje') return formatPoints(value, fallback);
  return formatRatio(value, fallback);
}

// Tono de una diferencia según la dirección favorable de la razón, no según su
// signo: en el PPC o en deudas/activos una diferencia positiva es desfavorable.
export function differenceTone(value: Num, direction: string): 'pos' | 'neg' | '' {
  const number = toNumber(value);
  if (number === null || number === 0) return '';
  const favorable = direction === 'menor' ? number < 0 : number > 0;
  return favorable ? 'pos' : 'neg';
}

// Clase de color para una variación ya calificada por el backend según la
// naturaleza de la partida: favorable (verde), desfavorable (rojo) o neutral.
export function toneClass(tone: string | null | undefined): 'pos' | 'neg' | '' {
  if (tone === 'favorable') return 'pos';
  if (tone === 'desfavorable') return 'neg';
  return '';
}

// Resultado de una sustitución: el porcentaje ya lleva su símbolo, así que no
// se le agrega la unidad otra vez.
export function formatResult(value: Num, unit: string): string {
  const text = formatByUnit(value, unit);
  if (unit === 'porcentaje' || text === ND) return text;
  return `${text} ${unitSuffix(unit)}`.trim();
}

// Importe de una sustitución: separador de miles; sin decimales si es entero y
// con hasta dos decimales si no lo es (0.250000 -> 0.25; 1.0425 -> 1.04).
function formatTraceNumber(raw: string): string {
  const number = Number(raw);
  if (!Number.isFinite(number)) return raw;
  return number.toLocaleString('en-US', {
    minimumFractionDigits: 0,
    maximumFractionDigits: Number.isInteger(number) ? 0 : 2,
  });
}

// Sustitución legible de una fórmula: "9311000.00 - 6271000.00" ->
// "9,311,000 − 6,271,000". Solo cambia la presentación: los números, los signos
// y el orden de la operación son los mismos que calculó el backend.
export function formatSubstitution(text: string, result?: Num, exact = false): string {
  if (!text) return text;
  const show = exact
    ? (value: string) => decimalText(value, traceDecimal, value)
    : formatTraceNumber;
  const pretty = text
    // Signo negativo de un número o de un paréntesis: -40000 -> −40000.
    .replace(/(^|[\s(])-(?=[\d(])/g, '$1−')
    // Resta entre términos.
    .replace(/ - /g, ' − ')
    .replace(/ x /g, ' × ')
    .replace(/\d+(?:\.\d+)?(?:e[+-]?\d+)?/gi, show);
  if (exact) {
    if (result == null) return pretty;
    const raw = String(result);
    return `${pretty} = ${raw.startsWith('-') ? '−' : ''}${show(raw.replace(/^-/, ''))}`;
  }
  const value = toNumber(result);
  if (value === null) return pretty;
  const shown = formatTraceNumber(String(Math.abs(value)));
  return `${pretty} = ${value < 0 ? '−' : ''}${shown}`;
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

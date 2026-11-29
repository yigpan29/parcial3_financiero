// Presentación del estado de resultados: oculta los subtotales que solo repiten
// una única cuenta ya visible (por ejemplo, "Gastos por intereses" debajo de la
// cuenta "Intereses por préstamos bancarios" con el mismo importe). No cambia
// ningún importe: los totales del estado se calculan en el backend.

export interface SummableLine {
  key: string;
  kind: string;
  sources: string[];
  account_code: string | null;
}

function detailCodes(lines: SummableLine[]): Set<string> {
  return new Set(lines.filter((line) => line.kind === 'detalle' && line.account_code)
    .map((line) => line.account_code as string));
}

/** Claves de los subtotales que solo repiten una cuenta, en ambos años. */
export function redundantSubtotalKeys(
  lines: SummableLine[], baseLines: SummableLine[] | null = null,
): Set<string> {
  const codes = detailCodes(lines);
  const baseCodes = detailCodes(baseLines ?? []);
  const baseByKey = new Map((baseLines ?? []).map((line) => [line.key, line]));
  const redundant = new Set<string>();
  for (const line of lines) {
    // Solo subtotales; los totales del estado (Ventas netas, UAII…) siempre se ven.
    if (line.kind !== 'subtotal' || line.sources.length !== 1) continue;
    const code = line.sources[0];
    if (!codes.has(code)) continue;
    // Si en el año comparativo el subtotal agrupa otra cuenta, se conserva.
    const base = baseByKey.get(line.key);
    if (base && (base.sources.length > 1 || (base.sources.length === 1
        && (base.sources[0] !== code || !baseCodes.has(code))))) continue;
    redundant.add(line.key);
  }
  return redundant;
}

export function hideRedundantSubtotals<T extends SummableLine>(
  lines: T[], baseLines: SummableLine[] | null = null,
): T[] {
  const redundant = redundantSubtotalKeys(lines, baseLines);
  return redundant.size ? lines.filter((line) => !redundant.has(line.key)) : lines;
}

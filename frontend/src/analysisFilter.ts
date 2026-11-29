// Filtro por grupo del análisis horizontal y vertical. Solo cambia qué filas se
// muestran: los importes y los totales siguen calculados con todas las cuentas.
//
// Las filas llegan en orden contable y forman secciones:
//   grupo (encabezado) → cuentas (detalle) e informativas (info) → subtotal propio.
// Los totales del estado (Ventas netas, UAII, TOTAL ACTIVOS…) y los subtotales que
// no cierran una sección (Total pasivos, ISR) son "totales generales".

export interface FilterableRow {
  key: string;
  kind: string;
  account_code: string | null;
}

export interface FilteredRows<T extends FilterableRow> {
  rows: T[];            // filas visibles en la tabla, en el orden original
  generalTotals: T[];   // totales generales del estado (todas las cuentas)
  hasMatches: boolean;  // si el estado tiene al menos una cuenta del grupo
}

interface Section<T> {
  header: T;
  body: T[];            // detalle e info, en orden
  subtotal: T | null;
}

function matches(row: FilterableRow, prefix: string): boolean {
  const code = row.account_code ?? '';
  return code === prefix || code.startsWith(`${prefix}.`);
}

export function splitSections<T extends FilterableRow>(rows: T[]): { sections: Section<T>[]; general: T[] } {
  const sections: Section<T>[] = [];
  const general: T[] = [];
  let current: Section<T> | null = null;
  for (const row of rows) {
    if (row.kind === 'grupo') {
      current = { header: row, body: [], subtotal: null };
      sections.push(current);
    } else if (current && (row.kind === 'detalle' || row.kind === 'info')) {
      current.body.push(row);
    } else if (current && row.kind === 'subtotal' && current.subtotal === null
               && current.body.length > 0) {
      // El primer subtotal después de las cuentas cierra la sección.
      current.subtotal = row;
      current = null;
    } else {
      // Totales y subtotales que no cierran una sección.
      general.push(row);
      current = null;
    }
  }
  return { sections, general };
}

export function filterAnalysisRows<T extends FilterableRow>(rows: T[], prefix: string): FilteredRows<T> {
  if (!prefix) return { rows, generalTotals: [], hasMatches: true };

  const { sections, general } = splitSections(rows);
  const visible = new Set<T>();
  let hasMatches = false;

  for (const section of sections) {
    const accounts = section.body.filter((row) => row.kind === 'detalle');
    const shown = accounts.filter((row) => matches(row, prefix));
    if (!shown.length) continue;
    hasMatches = true;
    visible.add(section.header);
    section.body.forEach((row, index) => {
      if (row.kind === 'detalle') {
        if (matches(row, prefix)) visible.add(row);
        return;
      }
      // Fila informativa (por ejemplo, el desglose de utilidades retenidas):
      // acompaña a la siguiente cuenta de la sección y se muestra si ella se muestra.
      const next = section.body.slice(index + 1).find((item) => item.kind === 'detalle');
      if (next && matches(next, prefix)) visible.add(row);
    });
    // El subtotal de la sección solo se muestra si todas sus cuentas están visibles;
    // si no, no correspondería a las filas que se ven.
    if (section.subtotal && shown.length === accounts.length) visible.add(section.subtotal);
  }

  return {
    rows: rows.filter((row) => visible.has(row)),
    generalTotals: hasMatches ? general : [],
    hasMatches,
  };
}

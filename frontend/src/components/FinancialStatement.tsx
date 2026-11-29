import type { ReactNode } from 'react';
import { formatIncomeMoney } from '../format';
import type { ReportLine } from '../api';

export function FinancialStatement({ title, year, base, pointInTime, method, children }: {
  title: string;
  year: number;
  base?: number | null;
  pointInTime?: boolean;
  method?: string;
  children: ReactNode;
}) {
  const date = pointInTime ? `Al 31 de diciembre de ${year}`
    : `Del 1 de enero al 31 de diciembre de ${year}`;
  return (
    <article className="financial-statement" aria-label={title}>
      <header className="statement-heading">
        <p className="statement-company">INDUSTRIAS PLÁSTICAS ALTAMIRA, S.A.</p>
        <h2>{title}</h2>
        <p>{date}{base ? `, comparativo con ${base}` : ''}.</p>
        {method ? <p>{method}.</p> : null}
        <p className="statement-currency">Expresado en dólares estadounidenses (USD).</p>
      </header>
      {children}
    </article>
  );
}

export function StatementComparison({ checked, onChange }: {
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="statement-comparison">
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      Mostrar comparativo
    </label>
  );
}

export function financialAmount(amount: ReportLine['amount'], key: string, fallback?: string): string {
  if (key === 'acciones' && amount !== null) return BigInt(amount).toLocaleString('es-PA');
  return formatIncomeMoney(amount, fallback);
}

/** Incluye partidas exclusivas del período base sin crear saldos para el objetivo. */
export function includeBaseDetails(lines: ReportLine[], base: ReportLine[] | null): ReportLine[] {
  if (base === null) return lines;
  const merged = [...lines];
  let next = merged.length;
  for (const row of [...base].reverse()) {
    const index = merged.findIndex((line) => line.key === row.key);
    if (index !== -1) {
      next = index;
    } else if (row.kind === 'detalle') {
      merged.splice(next, 0, { ...row, amount: null, editable: false, substitution: '' });
    }
  }
  return merged.map((row) => row.comparative_label
    ? { ...row, label: row.comparative_label, secondary_label: null } : row);
}

import {
  Bar, BarChart, CartesianGrid, Cell, Legend, ResponsiveContainer, Tooltip,
  XAxis, YAxis,
} from 'recharts';
import { formatMoney, toNumber } from '../format';

const AXIS = '#7a8aa5';
const GRID = '#27344d';
const SERIES = ['#4da3ff', '#46c08a', '#e7b64b', '#b07cf0'];

const tooltipStyle = {
  background: '#16203a',
  border: '1px solid #35456a',
  borderRadius: 8,
  color: '#e8edf7',
  fontSize: 12,
};

function compact(value: number): string {
  const absolute = Math.abs(value);
  if (absolute >= 1_000_000) return `${(value / 1_000_000).toFixed(1)}M`;
  if (absolute >= 1_000) return `${(value / 1_000).toFixed(0)}k`;
  return String(value);
}

interface SalesPoint {
  year: number;
  ventas_netas: string | null;
  utilidad_bruta: string | null;
  utilidad_neta: string | null;
}

export function SalesProfitChart({ data }: { data: SalesPoint[] }) {
  const rows = data.map((point) => ({
    year: String(point.year),
    'Ventas netas': toNumber(point.ventas_netas) ?? 0,
    'Utilidad bruta': toNumber(point.utilidad_bruta) ?? 0,
    'Utilidad neta': toNumber(point.utilidad_neta) ?? 0,
  }));
  return (
    <div className="chart-card">
      <h3>Ventas y utilidades por período</h3>
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={rows} margin={{ top: 4, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="year" stroke={AXIS} tick={{ fontSize: 12 }} />
          <YAxis stroke={AXIS} tick={{ fontSize: 11 }} tickFormatter={compact} width={54} />
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number | string) => formatMoney(value)}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="Ventas netas" fill={SERIES[0]} radius={[3, 3, 0, 0]} />
          <Bar dataKey="Utilidad bruta" fill={SERIES[1]} radius={[3, 3, 0, 0]} />
          <Bar dataKey="Utilidad neta" fill={SERIES[2]} radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

interface CompositionPoint {
  label: string;
  base: string | null;
  target: string | null;
}

export function CompositionChart(
  { data, baseYear, targetYear }:
  { data: CompositionPoint[]; baseYear: number | null; targetYear: number },
) {
  const rows = data.map((point) => ({
    label: point.label,
    [String(baseYear ?? 'base')]: toNumber(point.base) ?? 0,
    [String(targetYear)]: toNumber(point.target) ?? 0,
  }));
  return (
    <div className="chart-card">
      <h3>Composición financiera (pasivos y capital)</h3>
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={rows} margin={{ top: 4, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="label" stroke={AXIS} tick={{ fontSize: 11 }} interval={0} />
          <YAxis stroke={AXIS} tick={{ fontSize: 11 }} tickFormatter={compact} width={54} />
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number | string) => formatMoney(value)}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey={String(baseYear ?? 'base')} fill={SERIES[3]} radius={[3, 3, 0, 0]} />
          <Bar dataKey={String(targetYear)} fill={SERIES[0]} radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function VariationsChart(
  { data }: { data: { label: string; value: string | null }[] },
) {
  const rows = data.map((point) => ({
    label: point.label.length > 28 ? `${point.label.slice(0, 27)}…` : point.label,
    valor: toNumber(point.value) ?? 0,
  }));
  return (
    <div className="chart-card">
      <h3>Variaciones absolutas más relevantes</h3>
      <ResponsiveContainer width="100%" height={Math.max(220, rows.length * 30)}>
        <BarChart
          data={rows}
          layout="vertical"
          margin={{ top: 4, right: 18, left: 8, bottom: 4 }}
        >
          <CartesianGrid stroke={GRID} horizontal={false} />
          <XAxis type="number" stroke={AXIS} tick={{ fontSize: 11 }} tickFormatter={compact} />
          <YAxis
            type="category"
            dataKey="label"
            stroke={AXIS}
            tick={{ fontSize: 11 }}
            width={190}
          />
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number | string) => formatMoney(value)}
          />
          <Bar dataKey="valor" radius={[0, 3, 3, 0]}>
            {rows.map((row, index) => (
              <Cell key={index} fill={row.valor >= 0 ? SERIES[1] : '#f0736a'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

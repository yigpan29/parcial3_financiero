import {
  Bar, BarChart, CartesianGrid, Cell, Legend, ResponsiveContainer, Tooltip,
  XAxis, YAxis,
} from 'recharts';
import { formatMoney, toNumber } from '../format';

const AXIS = '#7a8aa5';
const GRID = '#27344d';
const SERIES = ['#4da3ff', '#46c08a', '#e7b64b', '#b07cf0'];

// Texto del tooltip en colores del tema oscuro: sin esto Recharts usa su gris
// oscuro por defecto y la línea del valor casi no se lee.
const tooltipLabelStyle = { color: '#e8edf7', fontWeight: 600, marginBottom: 2 };
const tooltipItemStyle = { color: '#c9d4e8' };
// Banda de resaltado sutil al pasar el cursor (por defecto es gris claro).
const tooltipCursor = { fill: 'rgba(122, 138, 165, 0.14)' };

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
  disponible?: boolean;
}

export function SalesProfitChart({ data }: { data: SalesPoint[] }) {
  // Un año sin estado de resultados no se dibuja en cero: queda sin barra y con
  // la etiqueta "(N/D)" en el eje.
  const rows = data.map((point) => ({
    year: point.disponible === false ? `${point.year} (N/D)` : String(point.year),
    'Ventas netas': toNumber(point.ventas_netas),
    'Utilidad bruta': toNumber(point.utilidad_bruta),
    'Utilidad neta': toNumber(point.utilidad_neta),
  }));
  const missing = data.filter((point) => point.disponible === false).map((p) => p.year);
  return (
    <div className="chart-card">
      <h3>Ventas y utilidades por período</h3>
      {missing.length ? (
        <p className="muted" style={{ fontSize: 11, margin: '0 0 6px' }}>
          {missing.join(', ')}: sin estado de resultados capturado (N/D, no cero).
        </p>
      ) : null}
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={rows} margin={{ top: 4, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="year" stroke={AXIS} tick={{ fontSize: 12 }} />
          <YAxis stroke={AXIS} tick={{ fontSize: 11 }} tickFormatter={compact} width={54} />
          <Tooltip
            contentStyle={tooltipStyle}
            labelStyle={tooltipLabelStyle}
            itemStyle={tooltipItemStyle}
            cursor={tooltipCursor}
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
    [String(baseYear ?? 'base')]: toNumber(point.base),
    [String(targetYear)]: toNumber(point.target),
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
            labelStyle={tooltipLabelStyle}
            itemStyle={tooltipItemStyle}
            cursor={tooltipCursor}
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

// Verde: la variación favorece la utilidad; rojo: la perjudica; azul: partida
// de balance, cuya variación no es buena ni mala por sí sola.
const TONE_COLORS: Record<string, string> = {
  favorable: '#46c08a',
  desfavorable: '#f0736a',
  neutral: '#4da3ff',
};

interface VariationPoint {
  label: string;
  catalog_label?: string | null;
  value: string | null;
  tono?: string;
  estado?: string;
}

export function VariationsChart({ data }: { data: VariationPoint[] }) {
  const rows = data.map((point) => ({
    label: point.label.length > 36 ? `${point.label.slice(0, 35)}…` : point.label,
    nombre: point.label,
    catalogo: point.catalog_label ?? '',
    estado: point.estado ?? '',
    tono: point.tono ?? 'neutral',
    valor: toNumber(point.value) ?? 0,
  }));
  return (
    <div className="chart-card">
      <h3>Variaciones absolutas más relevantes</h3>
      <p className="muted" style={{ fontSize: 11, margin: '0 0 6px' }}>
        Verde: favorece la utilidad · Rojo: la perjudica · Azul: partida de balance (sin
        calificar). Solo cuentas con datos en ambos años.
      </p>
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
            width={240}
            interval={0}
            // Etiqueta recortada con el nombre completo (y el del catálogo) en un tooltip.
            tick={({ x, y, payload, index }: {
              x: number; y: number; payload: { value: string }; index: number;
            }) => {
              const row = rows[index];
              const full = row
                ? [row.nombre, row.catalogo ? `Catálogo: ${row.catalogo}` : ''].filter(Boolean).join(' · ')
                : payload.value;
              return (
                <g transform={`translate(${x},${y})`}>
                  <text x={-4} y={0} dy={4} textAnchor="end" fill={AXIS} fontSize={11}>
                    <title>{full}</title>
                    {payload.value}
                  </text>
                </g>
              );
            }}
          />
          <Tooltip
            contentStyle={tooltipStyle}
            labelStyle={tooltipLabelStyle}
            itemStyle={tooltipItemStyle}
            cursor={tooltipCursor}
            formatter={(value: number | string) => formatMoney(value)}
            labelFormatter={(_label, payload) => {
              const point = payload?.[0]?.payload as (typeof rows)[number] | undefined;
              if (!point) return String(_label);
              return [point.nombre, point.catalogo ? `Catálogo: ${point.catalogo}` : '',
                point.estado].filter(Boolean).join(' · ');
            }}
          />
          <Bar dataKey="valor" name="Variación" radius={[0, 3, 3, 0]}>
            {rows.map((row, index) => (
              <Cell key={index} fill={TONE_COLORS[row.tono] ?? TONE_COLORS.neutral} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

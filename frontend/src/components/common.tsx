import { ReactNode } from 'react';
import { Validation, Warning, api } from '../api';
import { formatMoney, isNegative } from '../format';
import { useApp } from '../state';
import { Blossom, SavePetal } from './ThemeOrnaments';

export function Badge({ status, children }: { status: string; children: ReactNode }) {
  return <span className={`badge ${status}`}>{children}</span>;
}

export function Alert(
  { level, title, children, saved }: { level: string; title?: string; children: ReactNode; saved?: boolean },
) {
  return (
    <div className={`alert ${level}`} role={level === 'error' ? 'alert' : 'status'}>
      <div>
        {title ? <strong>{title}{saved && <SavePetal />}</strong> : null}
        <div>{children}</div>
      </div>
    </div>
  );
}

export function Kpi(
  { label, value, sub, testId }:
  { label: string; value: string; sub?: string; testId?: string },
) {
  return (
    <div className="kpi" data-testid={testId} data-kpi-label={label}>
      <div className="label">{label}</div>
      <div className={`value ${value.startsWith('(') ? 'neg' : ''}`} data-testid="kpi-value">
        {value}
      </div>
      {sub ? <div className="sub">{sub}</div> : null}
    </div>
  );
}

export function Money({ value }: { value: string | null | undefined }) {
  return <span className={isNegative(value) ? 'neg' : ''}>{formatMoney(value)}</span>;
}

export function Spinner() {
  return <span className="spinner" aria-label="cargando" />;
}

export function SaveIndicator() {
  const { saveState, saveMessage } = useApp();
  const labels: Record<string, string> = {
    idle: 'Sin cambios pendientes',
    guardando: 'Guardando…',
    guardado: 'Guardado',
    error: saveMessage || 'Error al guardar',
  };
  return (
    <span className={`save-state ${saveState}`} aria-live="polite" data-testid="save-state"
          title={labels[saveState]}>
      <span className="pip" />
      <span className="save-label">{labels[saveState]}</span>
      {saveState === 'guardado' && <SavePetal />}
    </span>
  );
}

export function EmptyState({ children }: { children: ReactNode }) {
  return <div className="empty-state"><Blossom /><div>{children}</div></div>;
}

export function PageHead(
  { title, description, children }:
  { title: string; description?: string; children?: ReactNode },
) {
  return (
    <div className="page-head">
      <div className="grow">
        <h1>{title}</h1>
        {description ? <p>{description}</p> : null}
      </div>
      {children}
    </div>
  );
}

const MODULE_LABELS: Record<string, string> = {
  captura: 'Captura',
  resultados: 'Estado de resultados',
  balance: 'Balance general',
  flujo: 'Flujo de efectivo',
  razones: 'Razones financieras',
  analisis: 'Análisis horizontal y vertical',
  indicadores: 'Indicadores complementarios',
  validacion: 'Panel de validación',
  completo: 'Reporte completo',
};

export function ExportButtons({ module, comparative }: { module: string; comparative?: boolean }) {
  const { scenario, targetYear, baseYear } = useApp();
  if (!scenario || !targetYear) return null;
  const label = MODULE_LABELS[module] ?? module;
  return (
    <div className="row" style={{ gap: 8 }}>
      <a
        className="badge"
        href={api.exportUrl(scenario.id, module, 'xlsx', targetYear, baseYear, comparative)}
        title={`Exportar ${label} a Excel`}
      >
        Exportar XLSX
      </a>
      <a
        className="badge"
        href={api.exportUrl(scenario.id, module, 'pdf', targetYear, baseYear, comparative)}
        title={`Exportar ${label} a PDF`}
      >
        Exportar PDF
      </a>
    </div>
  );
}

export function WarningList({ warnings }: { warnings: Warning[] }) {
  if (!warnings.length) return null;
  return (
    <>
      {warnings.map((warning, index) => (
        <Alert
          key={`${warning.code}-${index}`}
          level={warning.level === 'error' ? 'error' : 'aviso'}
          title={warning.level === 'error' ? 'Conciliación fallida' : 'Aviso'}
        >
          {warning.message}
        </Alert>
      ))}
    </>
  );
}

export function ProvisionalBanner({ validation }: { validation: Validation | undefined }) {
  if (!validation) return null;
  if (!validation.provisional) return null;
  return (
    <Alert level="error" title="Resultados provisionales">
      {validation.message}
    </Alert>
  );
}

export function CellLegend() {
  return (
    <div className="legend">
      <span><span className="swatch input" />Celda de entrada (editable)</span>
      <span><span className="swatch calc" />Celda calculada (solo lectura)</span>
      <span>Negativos entre paréntesis</span>
      <span>N/D = no calculable, con motivo indicado</span>
    </div>
  );
}

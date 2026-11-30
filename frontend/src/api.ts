// Cliente de la API. El backend es la unica fuente de verdad de los calculos.

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown, message: string) {
    super(message);
    this.status = status;
    this.detail = detail;
  }

  get rowErrors(): RowError[] {
    const detail = this.detail as { errors?: RowError[] } | undefined;
    return detail?.errors ?? [];
  }
}

export interface RowError {
  row?: number;
  code?: string;
  field?: string;
  message: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
    ...init,
  });
  if (!response.ok) {
    let detail: unknown = null;
    let message = `Error ${response.status}`;
    try {
      const payload = await response.json();
      detail = payload?.detail ?? payload;
      if (typeof detail === 'string') message = detail;
      else if (detail && typeof detail === 'object') {
        const object = detail as { message?: string; errors?: RowError[] };
        message = object.message
          ?? object.errors?.map((e) => e.message).join(' ')
          ?? message;
      }
    } catch {
      message = `${message}: ${response.statusText}`;
    }
    throw new ApiError(response.status, detail, message);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export interface Meta {
  version_calculo: string;
  report_buckets: Record<string, string>;
  report_bucket_roots: Record<string, string[]>;
  debit_side_buckets: string[];
  cashflow_buckets: Record<string, string>;
  cashflows_by_bucket: Record<string, string[]>;
  input_types: Record<string, string>;
  tags: string[];
  tag_buckets: Record<string, string[]>;
  tag_flows: Record<string, string[]>;
  /** grupo | general | especifica */
  account_kinds: Record<string, string>;
  account_kind_help: Record<string, string>;
  /** propio | incluye_subcuentas | indeterminado */
  balance_scopes: Record<string, string>;
  ratios: {
    key: string; category: string; label: string; unit: string;
    direction: string; formula: string;
  }[];
  politicas: Record<string, string>;
}

export interface PeriodInfo {
  id: number;
  scenario_id: number;
  year: number;
  input_type: string;
  input_type_label: string;
  label: string;
  tax_rate: string;
  shares: number;
  par_value: string | null;
  commercial_days: number;
  credit_sales_fraction: string;
  dividends_declared: string | null;
  market_price: string | null;
  no_asset_disposals: boolean;
  validated: boolean;
  rows: number;
}

export interface ScenarioInfo {
  id: number;
  name: string;
  is_base: boolean;
  source_id: number | null;
  created_at: string;
  periods: PeriodInfo[];
}

export type AccountKind = 'grupo' | 'general' | 'especifica';
export type BalanceScope = 'propio' | 'incluye_subcuentas' | 'indeterminado';

export interface AccountInfo {
  id: number;
  code: string;
  /** Nombre original del catálogo del Excel: primera línea. */
  name: string;
  /** Nombre que usa el caso Altamira. */
  alias: string | null;
  display_name: string;
  /** Nombre de Altamira cuando difiere del original: segunda línea. */
  secondary_name: string | null;
  parent_code: string | null;
  is_group: boolean;
  /** Admite subcuentas: grupos y cuentas generales. */
  allows_children: boolean;
  /** Admite saldo directo: todo lo que no es un agrupador puro. */
  allows_balance: boolean;
  kind: AccountKind;
  kind_label: string | null;
  kind_help: string | null;
  balance_scope: BalanceScope | null;
  balance_scope_label: string | null;
  nature: string;
  is_contra: boolean;
  report_bucket: string | null;
  report_bucket_label: string | null;
  cashflow_bucket: string | null;
  tags: string[];
  active: boolean;
  mapping_confirmed: boolean;
  needs_review: boolean;
  note: string | null;
  origin: string;
  source_code: string | null;
  source_sheet: string | null;
  case_number: number | null;
  previous_code: string | null;
  root: string;
  root_label: string | null;
  level: number;
  in_period: boolean | null;
}

export interface BalanceRow extends AccountInfo {
  balance_id: number;
  debit: string;
  credit: string;
  net: string;
  /** Subcuentas de esta cuenta que también tienen saldo en el período. */
  subcuentas_con_saldo: string[];
  /** Cuentas generales superiores que también tienen saldo en el período. */
  generales_con_saldo: string[];
  readonly: boolean;
  readonly_reason: string | null;
}

export interface ValidationCheck {
  key: string;
  label: string;
  status: 'ok' | 'aviso' | 'error' | 'no_aplica';
  message: string;
  detail: Record<string, unknown>;
  formula: string;
}

export interface Validation {
  year: number;
  base_year: number | null;
  checks: ValidationCheck[];
  provisional: boolean;
  status: string;
  message: string;
}

export interface BalancesPayload {
  period: PeriodInfo;
  rows: BalanceRow[];
  totals: { debe: string; haber: string; diferencia: string; cuentas: number };
  effective_totals?: {
    debe: string;
    haber: string;
    diferencia: string;
    isr_efectivo_debe: string;
    isr_referencia_debe: string;
    isr_referencia_haber: string;
  };
  buckets: Record<string, string>;
  validation?: Validation;
}

export interface ReportLine {
  comparative_label?: string;
  key: string;
  label: string;
  /** Nombre que usa Altamira, cuando difiere del nombre original. */
  secondary_label: string | null;
  amount: string | null;
  kind: 'grupo' | 'detalle' | 'subtotal' | 'total' | 'info';
  formula: string;
  substitution: string;
  sources: string[];
  account_code: string | null;
  level: number;
  note: string | null;
  editable: boolean;
}

export interface AnalysisRow {
  key: string;
  label: string;
  secondary_label?: string | null;
  kind: string;
  level: number;
  account_code: string | null;
  amount_target?: string | null;
  amount_base?: string | null;
  variacion_absoluta?: string | null;
  variacion_relativa?: string | null;
  variacion_reason?: string | null;
  vertical_target?: string | null;
  vertical_base?: string | null;
  vertical_reason?: string | null;
  vertical_aplica?: boolean;
  variacion_nota?: string | null;
  catalog_label?: string | null;
  direccion_favorable?: string | null;
  tono?: 'favorable' | 'desfavorable' | 'neutral';
  solo_en?: string | null;
}

export interface RatioRow {
  key: string;
  category: string;
  label: string;
  unit: string;
  direction: string;
  formula: string;
  value: string | null;
  value_base: string | null;
  industry: string | null;
  difference: string | null;
  deviation: string | null;
  status: 'favorable' | 'aceptable' | 'desfavorable' | 'no_calculable';
  status_base?: 'favorable' | 'aceptable' | 'desfavorable' | 'no_calculable';
  difference_base?: string | null;
  deviation_base?: string | null;
  trend: string;
  substitution: string;
  substitution_base: string;
  substitution_display?: string;
  substitution_base_display?: string;
  reason: string | null;
  reason_base: string | null;
  provisional?: boolean;
  provisional_base?: boolean;
}

export interface RatioAlert {
  code: string;
  level: string;
  message: string;
}

export interface Warning {
  code: string;
  level: string;
  message: string;
  detail: Record<string, unknown>;
  module?: string;
}

/* eslint-disable @typescript-eslint/no-explicit-any */
export interface AnalysisResult {
  meta: {
    version_calculo: string; calculado_en: string; year: number;
    base_year: number | null; input_type: string; input_type_label: string;
  };
  income: { available: boolean; lines: ReportLine[]; totals: Record<string, string | null>; isr_detail: any;
    warnings: Warning[] };
  income_base: { lines: ReportLine[]; totals: Record<string, string | null> } | null;
  balance: { lines: ReportLine[]; totals: Record<string, string | null>; checks: any;
    dividendos_origen: string; warnings: Warning[] };
  balance_base: { lines: ReportLine[]; totals: Record<string, string | null> } | null;
  cashflow: null | {
    lines: ReportLine[]; totals: Record<string, string | null>; fcl_detail: any;
    working_capital: any[]; checks: any; warnings: Warning[];
  };
  ratios: null | {
    ratios: RatioRow[]; dupont: any;
    comments: { category: string; text: string; puntos?: string[] }[];
    metrics: any;
    provisional?: boolean;
    criterio_semaforo?: string;
    alertas?: RatioAlert[];
  };
  analysis: null | {
    income_rows: AnalysisRow[]; balance_rows: AnalysisRow[]; charts: any;
    legend: Record<string, string>;
    datos_disponibles?: { resultados_base: boolean; balance_base: boolean; mensaje: string | null };
  };
  extras: null | Record<string, any>;
  validation: Validation;
  warnings: Warning[];
  scenario?: { id: number; name: string; is_base: boolean };
  statements?: {
    income: ReportLine[];
    income_base: ReportLine[];
    balance: ReportLine[];
    balance_base: ReportLine[];
    retained: ReportLine[];
    cashflow: ReportLine[];
    free_cash: ReportLine | null;
  };
  periods?: number[];
  preview?: boolean;
}

export interface Dashboard {
  scenario: { id: number; name: string; is_base: boolean };
  year: number;
  base_year: number | null;
  periods: number[];
  highlights: { key: string; label: string; value: string | null; unit: string }[];
  ratios: {
    key: string; label: string; unit: string; value: string | null;
    industry: string | null; status: string; trend: string;
  }[];
  validation: Validation;
  warnings: Warning[];
  meta: AnalysisResult['meta'];
}

export const api = {
  meta: () => request<Meta>('/meta'),
  health: () => request<Record<string, unknown>>('/health'),

  scenarios: () => request<{ scenarios: ScenarioInfo[] }>('/scenarios'),
  createScenario: (name: string) =>
    request<{ scenario: ScenarioInfo }>('/scenarios', {
      method: 'POST', body: JSON.stringify({ name }),
    }),
  cloneScenario: (id: number, name: string) =>
    request<{ scenario: ScenarioInfo }>(`/scenarios/${id}/clone`, {
      method: 'POST', body: JSON.stringify({ name }),
    }),
  deleteScenario: (id: number) =>
    request<unknown>(`/scenarios/${id}`, { method: 'DELETE' }),
  createPeriod: (scenarioId: number, body: Record<string, unknown>) =>
    request<{ period: PeriodInfo; cuentas_copiadas: number }>(
      `/scenarios/${scenarioId}/periods`, { method: 'POST', body: JSON.stringify(body) }),

  accounts: (params: Record<string, string | number | boolean | undefined>) => {
    const search = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') search.set(key, String(value));
    });
    return request<{ total: number; accounts: AccountInfo[]; truncated: boolean }>(
      `/accounts?${search.toString()}`);
  },
  suggestCode: (prefix: string) =>
    request<Record<string, unknown>>(`/accounts/suggest?prefix=${encodeURIComponent(prefix)}`),
  classifyCode: (code: string) =>
    request<{ errors: RowError[]; classification: Record<string, unknown> | null }>(
      `/accounts/classify?code=${encodeURIComponent(code)}`),
  createAccount: (body: Record<string, unknown>) =>
    request<Record<string, unknown>>('/accounts', {
      method: 'POST', body: JSON.stringify(body),
    }),
  createGroup: (body: { code: string; name: string; convert_parent_to_general: boolean }) =>
    request<{ account: AccountInfo }>('/accounts/groups', {
      method: 'POST', body: JSON.stringify(body),
    }),
  patchAccount: (id: number, body: Record<string, unknown>) =>
    request<Record<string, unknown>>(`/accounts/${id}`, {
      method: 'PATCH', body: JSON.stringify(body),
    }),

  balances: (periodId: number) =>
    request<BalancesPayload>(`/periods/${periodId}/balances`),
  putBalances: (periodId: number, rows: Record<string, unknown>[], context?: string) =>
    request<{ guardado: boolean; warnings: RowError[]; validation: Validation }>(
      `/periods/${periodId}/balances`,
      { method: 'PUT', body: JSON.stringify({ rows, context }) }),
  addAccountsToPeriod: (periodId: number, codes: string[]) =>
    request<{ agregadas: { code: string; name: string }[]; errors: RowError[] }>(
      `/periods/${periodId}/accounts`, { method: 'POST', body: JSON.stringify({ codes }) }),
  removeRow: (periodId: number, code: string) =>
    request<{ validation: Validation }>(
      `/periods/${periodId}/balances/${encodeURIComponent(code)}`, { method: 'DELETE' }),
  putParameters: (periodId: number, body: Record<string, unknown>) =>
    request<{ period: PeriodInfo; validation: Validation }>(
      `/periods/${periodId}/parameters`, { method: 'PUT', body: JSON.stringify(body) }),
  products: (periodId: number) =>
    request<{ items: { id: number; product: string; quantity: string; unit_price: string;
      amount: string }[] }>(`/periods/${periodId}/products`),
  putProducts: (periodId: number, items: Record<string, unknown>[]) =>
    request<{ items: unknown[] }>(`/periods/${periodId}/products`, {
      method: 'PUT', body: JSON.stringify({ items }),
    }),
  industry: (periodId: number) =>
    request<{ items: { id: number; ratio_key: string; value: string; unit: string }[] }>(
      `/periods/${periodId}/industry`),
  putIndustry: (periodId: number, items: Record<string, unknown>[]) =>
    request<{ items: unknown[] }>(`/periods/${periodId}/industry`, {
      method: 'PUT', body: JSON.stringify({ items }),
    }),
  movements: (periodId: number) =>
    request<{ items: Record<string, unknown>[] }>(`/periods/${periodId}/movements`),
  addMovement: (periodId: number, body: Record<string, unknown>) =>
    request<{ items: Record<string, unknown>[] }>(`/periods/${periodId}/movements`, {
      method: 'POST', body: JSON.stringify(body),
    }),
  deleteMovement: (periodId: number, movementId: number) =>
    request<{ items: Record<string, unknown>[] }>(
      `/periods/${periodId}/movements/${movementId}`, { method: 'DELETE' }),
  validatePeriod: (periodId: number) =>
    request<{ period: PeriodInfo; validation: Validation }>(
      `/periods/${periodId}/validate`, { method: 'POST' }),

  analysis: (scenarioId: number, target: number, base?: number | null) => {
    const search = new URLSearchParams({ target: String(target) });
    if (base) search.set('base', String(base));
    return request<AnalysisResult>(`/analysis/${scenarioId}?${search.toString()}`);
  },
  dashboard: (scenarioId: number, target?: number) => {
    const search = new URLSearchParams();
    if (target) search.set('target', String(target));
    return request<Dashboard>(`/dashboard/${scenarioId}?${search.toString()}`);
  },
  audit: (limit = 60) =>
    request<{ items: Record<string, string>[] }>(`/audit?limit=${limit}`),
  reset: () =>
    request<Record<string, unknown>>('/admin/reset?confirm=RESTABLECER', { method: 'POST' }),

  exportUrl: (scenarioId: number, module: string, format: 'xlsx' | 'pdf',
              target: number, base?: number | null, comparative?: boolean) => {
    const search = new URLSearchParams({ target: String(target) });
    if (base) search.set('base', String(base));
    if (comparative !== undefined) search.set('comparative', String(comparative));
    else if (module === 'resultados' && base === null) search.set('comparative', 'false');
    return `/api/exports/${scenarioId}/${module}.${format}?${search.toString()}`;
  },
};

import {
  createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState,
} from 'react';
import type { ReactNode } from 'react';
import { AnalysisResult, ApiError, Meta, PeriodInfo, ScenarioInfo, api } from './api';

export type SaveState = 'idle' | 'guardando' | 'guardado' | 'error';

interface AppContextValue {
  meta: Meta | null;
  scenarios: ScenarioInfo[];
  scenario: ScenarioInfo | null;
  selectScenario: (id: number) => void;
  years: number[];
  targetYear: number | null;
  baseYear: number | null;
  setTargetYear: (year: number) => void;
  setBaseYear: (year: number | null) => void;
  targetPeriod: PeriodInfo | null;
  basePeriod: PeriodInfo | null;
  periodFor: (year: number | null) => PeriodInfo | null;
  result: AnalysisResult | null;
  loading: boolean;
  error: string | null;
  reload: () => Promise<void>;
  reloadScenarios: () => Promise<void>;
  saveState: SaveState;
  saveMessage: string;
  reportSave: (state: SaveState, message?: string) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [scenarioId, setScenarioId] = useState<number | null>(null);
  const [targetYear, setTargetYearState] = useState<number | null>(null);
  const [baseYear, setBaseYearState] = useState<number | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saveState, setSaveState] = useState<SaveState>('idle');
  const [saveMessage, setSaveMessage] = useState('');
  const requestedSelection = useMemo(() => ({ scenarioId, targetYear, baseYear }),
    [scenarioId, targetYear, baseYear]);
  const selection = useRef(requestedSelection);
  const latestRequest = useRef(0);
  useLayoutEffect(() => { selection.current = requestedSelection; }, [requestedSelection]);

  const scenario = useMemo(
    () => scenarios.find((item) => item.id === scenarioId) ?? null,
    [scenarios, scenarioId],
  );
  const years = useMemo(
    () => (scenario ? scenario.periods.map((period) => period.year).sort((a, b) => a - b) : []),
    [scenario],
  );

  const loadScenarios = useCallback(async () => {
    const payload = await api.scenarios();
    setScenarios(payload.scenarios);
    return payload.scenarios;
  }, []);

  // Carga inicial: metadatos y escenarios.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [metaPayload, scenarioList] = await Promise.all([api.meta(), loadScenarios()]);
        if (cancelled) return;
        setMeta(metaPayload);
        const base = scenarioList.find((item) => item.is_base) ?? scenarioList[0];
        // Los escenarios pueden aparecer antes de que lleguen los metadatos.
        // Conserva una seleccion que el usuario ya hizo durante esa espera.
        if (base && selection.current.scenarioId === null) {
          setScenarioId(base.id);
          const sorted = base.periods.map((p) => p.year).sort((a, b) => a - b);
          const last = sorted[sorted.length - 1] ?? null;
          setTargetYearState(last);
          setBaseYearState(sorted.length > 1 ? sorted[sorted.length - 2] : null);
        }
      } catch (exception) {
        if (!cancelled) {
          setError(exception instanceof ApiError
            ? exception.message
            : 'No se pudo contactar el backend. Verifique que el servicio api esté arriba.');
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [loadScenarios]);

  const reload = useCallback(async () => {
    if (requestedSelection !== selection.current) return;
    const { scenarioId, targetYear, baseYear } = requestedSelection;
    if (!scenarioId || !targetYear) return;
    const request = ++latestRequest.current;
    const isCurrent = () => request === latestRequest.current && requestedSelection === selection.current;
    setLoading(true);
    try {
      const payload = await api.analysis(scenarioId, targetYear, baseYear);
      if (!isCurrent()) return;
      setResult(payload);
      setError(null);
    } catch (exception) {
      if (!isCurrent()) return;
      setResult(null);
      setError(exception instanceof ApiError ? exception.message : String(exception));
    } finally {
      if (isCurrent()) setLoading(false);
    }
  }, [requestedSelection]);

  useEffect(() => { void reload(); }, [reload]);

  const selectScenario = useCallback((id: number) => {
    setScenarioId(id);
    const next = scenarios.find((item) => item.id === id);
    if (next) {
      const sorted = next.periods.map((p) => p.year).sort((a, b) => a - b);
      const last = sorted[sorted.length - 1] ?? null;
      setTargetYearState(last);
      setBaseYearState(sorted.length > 1 ? sorted[sorted.length - 2] : null);
    }
  }, [scenarios]);

  const setTargetYear = useCallback((year: number) => {
    setTargetYearState(year);
    const previous = years.filter((candidate) => candidate < year);
    setBaseYearState(previous.length ? previous[previous.length - 1] : null);
  }, [years]);

  const periodFor = useCallback(
    (year: number | null) =>
      (year && scenario ? scenario.periods.find((p) => p.year === year) ?? null : null),
    [scenario],
  );

  const reportSave = useCallback((state: SaveState, message = '') => {
    setSaveState(state);
    setSaveMessage(message);
    if (state === 'guardado') {
      window.setTimeout(() => setSaveState((current) => (
        current === 'guardado' ? 'idle' : current)), 2500);
    }
  }, []);

  const value: AppContextValue = {
    meta,
    scenarios,
    scenario,
    selectScenario,
    years,
    targetYear,
    baseYear,
    setTargetYear,
    setBaseYear: setBaseYearState,
    targetPeriod: periodFor(targetYear),
    basePeriod: periodFor(baseYear),
    periodFor,
    result,
    loading,
    error,
    reload,
    reloadScenarios: async () => { await loadScenarios(); },
    saveState,
    saveMessage,
    reportSave,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): AppContextValue {
  const context = useContext(AppContext);
  if (!context) throw new Error('useApp debe usarse dentro de AppProvider');
  return context;
}

// Enrutado por hash: enlaces compartibles sin dependencias adicionales.
export function useRoute(): string {
  const [route, setRoute] = useState(() => window.location.hash.replace(/^#\/?/, '') || 'inicio');
  useEffect(() => {
    const handler = () => setRoute(window.location.hash.replace(/^#\/?/, '') || 'inicio');
    window.addEventListener('hashchange', handler);
    return () => window.removeEventListener('hashchange', handler);
  }, []);
  return route;
}

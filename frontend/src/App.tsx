import { useState } from 'react';
import { ApiError, api } from './api';
import { Alert, SaveIndicator, Spinner } from './components/common';
import { NavIcon } from './components/NavIcons';
import { Analysis } from './pages/Analysis';
import { Balance } from './pages/Balance';
import { CashFlow } from './pages/CashFlow';
import { Capture } from './pages/Capture';
import { Catalog } from './pages/Catalog';
import { Extras } from './pages/Extras';
import { Home } from './pages/Home';
import { Income } from './pages/Income';
import { Ratios } from './pages/Ratios';
import { Tools } from './pages/Tools';
import { useApp, useRoute } from './state';

const MAIN_NAV: { route: string; label: string }[] = [
  { route: 'inicio', label: 'Inicio' },
  { route: 'catalogo', label: 'Catálogo de cuentas' },
  { route: 'captura', label: 'Captura de datos' },
  { route: 'resultados', label: 'Estado de resultados' },
  { route: 'balance', label: 'Balance general' },
  { route: 'flujo', label: 'Flujo de efectivo' },
  { route: 'razones', label: 'Razones financieras' },
  { route: 'analisis', label: 'Análisis horizontal y vertical' },
  { route: 'indicadores', label: 'Indicadores complementarios' },
];

const TOOL_NAV = [{ route: 'herramientas', label: 'Validación, escenarios y auditoría' }];

function Page({ route }: { route: string }) {
  switch (route) {
    case 'catalogo': return <Catalog />;
    case 'captura': return <Capture />;
    case 'resultados': return <Income />;
    case 'balance': return <Balance />;
    case 'flujo': return <CashFlow />;
    case 'razones': return <Ratios />;
    case 'analisis': return <Analysis />;
    case 'indicadores': return <Extras />;
    case 'herramientas': return <Tools />;
    default: return <Home />;
  }
}

export default function App() {
  const {
    scenarios, scenario, selectScenario, years, targetYear, baseYear,
    setTargetYear, setBaseYear, loading, error, result, reload, reloadScenarios,
  } = useApp();
  const route = useRoute();
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [navOpen, setNavOpen] = useState<boolean>(() => {
    try { return window.localStorage.getItem('navOpen') !== '0'; } catch { return true; }
  });

  const toggleNav = () => {
    setNavOpen((open) => {
      try { window.localStorage.setItem('navOpen', open ? '0' : '1'); } catch { /* sin almacenamiento */ }
      return !open;
    });
  };

  const resetCase = async () => {
    const ok = window.confirm(
      'Restablecer los datos originales de Industrias Plásticas Altamira.\n\n'
      + 'Se descartan las ediciones del escenario base y se recarga desde los archivos '
      + 'seed inmutables. Las cuentas que haya creado se conservan y los demás '
      + 'escenarios no se modifican. ¿Continuar?',
    );
    if (!ok) return;
    setBusy(true);
    try {
      await api.reset();
      await reloadScenarios();
      await reload();
      setNotice('Caso base restablecido desde los seeds originales.');
    } catch (exception) {
      setNotice(exception instanceof ApiError
        ? `No se pudo restablecer: ${exception.message}`
        : String(exception));
    } finally {
      setBusy(false);
    }
  };

  const cloneScenario = async () => {
    if (!scenario) return;
    const name = window.prompt(
      'Nombre del nuevo escenario (copia aislada del actual):',
      `${scenario.name} — demostración`,
    );
    if (!name) return;
    setBusy(true);
    try {
      const payload = await api.cloneScenario(scenario.id, name);
      await reloadScenarios();
      selectScenario(payload.scenario.id);
      setNotice(`Escenario "${name}" creado. El caso base queda intacto.`);
    } catch (exception) {
      setNotice(exception instanceof ApiError ? exception.message : String(exception));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className={`app${navOpen ? '' : ' nav-collapsed'}`}>
      <div className="brand" title="Industrias Plásticas Altamira">
        <strong className="brand-full">Industrias Plásticas Altamira</strong>
        <span className="brand-full">Análisis financiero · parcial 3</span>
        <strong className="brand-mini" aria-hidden="true">IPA</strong>
      </div>

      <header className="topbar">
        <div className="field">
          <label htmlFor="escenario">Escenario</label>
          <select
            id="escenario"
            title={scenario ? `${scenario.name}${scenario.is_base ? ' (base)' : ''}` : undefined}
            value={scenario?.id ?? ''}
            onChange={(event) => selectScenario(Number(event.target.value))}
          >
            {scenarios.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}{item.is_base ? ' (base)' : ''}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="periodo">Período</label>
          <select
            id="periodo"
            value={targetYear ?? ''}
            onChange={(event) => setTargetYear(Number(event.target.value))}
          >
            {years.map((year) => <option key={year} value={year}>{year}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="comparativo">Comparar con</label>
          <select
            id="comparativo"
            value={baseYear ?? ''}
            onChange={(event) => setBaseYear(
              event.target.value ? Number(event.target.value) : null,
            )}
          >
            <option value="">Sin comparativo</option>
            {years.filter((year) => year !== targetYear).map((year) => (
              <option key={year} value={year}>{year}</option>
            ))}
          </select>
        </div>
        <div className="spacer" />
        {loading ? <Spinner /> : null}
        <SaveIndicator />
        <button onClick={cloneScenario} disabled={busy || !scenario}>Duplicar escenario</button>
        <button className="danger" onClick={resetCase} disabled={busy}>
          Restablecer datos originales
        </button>
      </header>

      <nav className="nav" id="menu-lateral" aria-label="Módulos">
        <button
          type="button"
          className="nav-toggle"
          onClick={toggleNav}
          aria-expanded={navOpen}
          aria-controls="menu-lateral"
          aria-label={navOpen ? 'Ocultar menú' : 'Mostrar menú'}
          title={navOpen ? 'Ocultar menú' : 'Mostrar menú'}
        >
          <NavIcon name={navOpen ? 'cerrar' : 'abrir'} />
          <span className="nav-label">Ocultar menú</span>
        </button>
        <div className="nav-group">Módulos</div>
        {MAIN_NAV.map((item) => (
          <a
            key={item.route}
            href={`#/${item.route}`}
            className={route === item.route ? 'active' : ''}
            title={item.label}
            aria-label={item.label}
          >
            <NavIcon name={item.route} /><span className="nav-label">{item.label}</span>
          </a>
        ))}
        <div className="nav-group">Herramientas</div>
        {TOOL_NAV.map((item) => (
          <a
            key={item.route}
            href={`#/${item.route}`}
            className={route === item.route ? 'active' : ''}
            title={item.label}
            aria-label={item.label}
          >
            <NavIcon name={item.route} /><span className="nav-label">{item.label}</span>
          </a>
        ))}
        <div className="nav-group nav-status-title">Estado</div>
        <div style={{ padding: '4px 10px', fontSize: 11.5 }} className="muted nav-status">
          {result
            ? <>Versión de cálculo {result.meta.version_calculo}<br />
                {result.meta.input_type_label}</>
            : 'Sin datos cargados'}
        </div>
      </nav>

      <main className="main">
        {notice ? (
          <Alert level="ok" title="Operación realizada">
            {notice}{' '}
            <button className="ghost small" onClick={() => setNotice(null)}>Ocultar</button>
          </Alert>
        ) : null}
        {error ? <Alert level="error" title="Error">{error}</Alert> : null}
        <Page route={route} />
      </main>
    </div>
  );
}

import { useCallback, useEffect, useMemo, useState } from 'react';
import { AccountInfo, ApiError, api } from '../api';
import { useApp } from '../state';
import { Alert } from './common';

interface Props {
  periodId: number;
  onDone: (message: string) => void;
  onClose: () => void;
}

interface Classification {
  code: string;
  level: number;
  parent_code: string | null;
  parent_name: string | null;
  parent_secondary_name: string | null;
  parent_exists: boolean;
  parent_is_group: boolean;
  /** Admite subcuentas: grupo agrupador o cuenta general. */
  parent_allows_children: boolean;
  parent_kind: string | null;
  root_code: string;
  root_name: string | null;
  nature: string;
  report_bucket: string | null;
  cashflow_bucket: string | null;
  suggested_tags: string[];
  canonical_ok: boolean;
  exists: boolean;
  existing_name: string | null;
}

export function AccountPicker({ periodId, onDone, onClose }: Props) {
  const { meta } = useApp();
  const [tab, setTab] = useState<'catalogo' | 'nueva'>('catalogo');

  // --- pestaña catálogo ---
  const [query, setQuery] = useState('');
  const [root, setRoot] = useState('');
  const [results, setResults] = useState<AccountInfo[]>([]);
  const [total, setTotal] = useState(0);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState(false);
  const [errorText, setErrorText] = useState<string | null>(null);

  const search = useCallback(async () => {
    setBusy(true);
    try {
      const payload = await api.accounts({
        query, root, only_imputable: true, period_id: periodId, limit: 300,
      });
      setResults(payload.accounts);
      setTotal(payload.total);
      setErrorText(null);
    } catch (exception) {
      setErrorText(exception instanceof ApiError ? exception.message : String(exception));
    } finally {
      setBusy(false);
    }
  }, [periodId, query, root]);

  useEffect(() => {
    const timer = window.setTimeout(() => { void search(); }, 220);
    return () => window.clearTimeout(timer);
  }, [search]);

  const toggle = (code: string) => setSelected((current) => {
    const next = new Set(current);
    if (next.has(code)) next.delete(code);
    else next.add(code);
    return next;
  });

  const addSelected = async () => {
    if (!selected.size) return;
    setBusy(true);
    try {
      const payload = await api.addAccountsToPeriod(periodId, [...selected]);
      const added = payload.agregadas.length;
      const failed = payload.errors.length;
      setSelected(new Set());
      await search();
      onDone(
        `${added} cuenta(s) agregadas al período`
        + (failed ? `; ${failed} no se agregaron: ${payload.errors.map((e) => `${e.code} ${e.message}`).join(' ')}` : ''),
      );
    } catch (exception) {
      setErrorText(exception instanceof ApiError ? exception.message : String(exception));
    } finally {
      setBusy(false);
    }
  };

  // --- pestaña cuenta nueva ---
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [prefix, setPrefix] = useState('');
  const [suggestion, setSuggestion] = useState<Record<string, unknown> | null>(null);
  const [classification, setClassification] = useState<Classification | null>(null);
  const [classifyErrors, setClassifyErrors] = useState<string[]>([]);
  const [bucket, setBucket] = useState('');
  const [cashflow, setCashflow] = useState('');
  const [tags, setTags] = useState<string[]>([]);
  const [isContra, setIsContra] = useState(false);
  // Cuenta general nueva: admite saldo directo y, a la vez, subcuentas.
  const [allowsChildren, setAllowsChildren] = useState(false);
  const [balanceScope, setBalanceScope] = useState('');
  // Conversion explicita del padre especifico en cuenta general.
  const [convertParent, setConvertParent] = useState(false);

  useEffect(() => {
    if (!code.trim()) { setClassification(null); setClassifyErrors([]); return; }
    const timer = window.setTimeout(async () => {
      try {
        const payload = await api.classifyCode(code.trim());
        setClassifyErrors(payload.errors.map((error) => error.message));
        setClassification((payload.classification as unknown as Classification) ?? null);
        const deduced = payload.classification as unknown as Classification | null;
        if (deduced?.report_bucket) setBucket(deduced.report_bucket);
        if (deduced?.cashflow_bucket) setCashflow(deduced.cashflow_bucket);
        if (deduced?.suggested_tags?.length) setTags(deduced.suggested_tags);
      } catch (exception) {
        setClassifyErrors([exception instanceof ApiError ? exception.message : String(exception)]);
      }
    }, 250);
    return () => window.clearTimeout(timer);
  }, [code]);

  const askSuggestion = async () => {
    if (!prefix.trim()) return;
    try {
      const payload = await api.suggestCode(prefix.trim());
      setSuggestion(payload);
      if (payload.suggested_code) setCode(String(payload.suggested_code));
    } catch (exception) {
      setErrorText(exception instanceof ApiError ? exception.message : String(exception));
    }
  };

  const create = async () => {
    setBusy(true);
    setErrorText(null);
    try {
      await api.createAccount({
        code: code.trim(),
        name: name.trim(),
        report_bucket: bucket || undefined,
        cashflow_bucket: cashflow || undefined,
        tags,
        is_contra: isContra,
        allows_children: allowsChildren,
        balance_scope: balanceScope || undefined,
        convert_parent_to_general: convertParent,
        add_to_period_id: periodId,
      });
      setCode('');
      setName('');
      setClassification(null);
      onDone(`Cuenta ${code.trim()} creada y agregada al período`);
    } catch (exception) {
      if (exception instanceof ApiError) {
        const detail = exception.detail as { errors?: { message: string }[] } | undefined;
        setErrorText(detail?.errors?.map((error) => error.message).join(' · ') ?? exception.message);
      } else {
        setErrorText(String(exception));
      }
    } finally {
      setBusy(false);
    }
  };

  const bucketOptions = useMemo(
    () => Object.entries(meta?.report_buckets ?? {}),
    [meta],
  );
  const cashflowOptions = useMemo(
    () => Object.entries(meta?.cashflow_buckets ?? {}),
    [meta],
  );

  const canCreate = Boolean(
    code.trim() && name.trim() && classification && !classification.exists
    && classification.parent_exists
    && (classification.parent_allows_children || convertParent)
    && (bucket || classification.report_bucket),
  );

  return (
    <div className="picker">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <div className="tabs">
          <button
            className={tab === 'catalogo' ? 'active' : ''}
            onClick={() => setTab('catalogo')}
          >
            Seleccionar del catálogo
          </button>
          <button
            className={tab === 'nueva' ? 'active' : ''}
            onClick={() => setTab('nueva')}
          >
            Crear cuenta nueva
          </button>
        </div>
        <button className="ghost" onClick={onClose}>Cerrar</button>
      </div>

      {errorText ? <Alert level="error" title="No se pudo completar">{errorText}</Alert> : null}

      {tab === 'catalogo' ? (
        <>
          <div className="row" style={{ marginBottom: 10 }}>
            <input
              placeholder="Buscar por código, nombre original o nombre de Altamira"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              style={{ minWidth: 320 }}
              aria-label="Buscar en el catálogo"
            />
            <select value={root} onChange={(event) => setRoot(event.target.value)}
                    aria-label="Filtrar por grupo">
              <option value="">Todos los grupos</option>
              <option value="1">1 · Activos</option>
              <option value="2">2 · Pasivos</option>
              <option value="3">3 · Capital</option>
              <option value="4">4 · Ingresos</option>
              <option value="5">5 · Costos</option>
              <option value="6">6 · Gastos</option>
            </select>
            <span className="muted" style={{ fontSize: 12 }}>
              {busy
                ? 'Buscando…'
                : `${results.length} de ${total} cuentas que admiten saldo`}
            </span>
            <div style={{ flex: 1 }} />
            <button className="primary" disabled={!selected.size || busy} onClick={addSelected}>
              Agregar {selected.size || ''} al período
            </button>
          </div>
          <div className="results">
            {results.map((account) => (
              <label className="result-row" key={account.code}>
                <input
                  type="checkbox"
                  checked={selected.has(account.code)}
                  disabled={Boolean(account.in_period)}
                  onChange={() => toggle(account.code)}
                />
                <span className="code">{account.code}</span>
                <span>
                  {account.name}
                  {/* Nombre usado en Altamira: misma cuenta, segunda línea. */}
                  {account.secondary_name
                    ? <span className="alt-name">{account.secondary_name}</span>
                    : null}
                  {account.origin !== 'excel_original'
                    ? <span className="muted"> · {account.origin === 'personalizada'
                        ? 'personalizada' : 'extensión Altamira'}</span>
                    : null}
                </span>
                <span className="muted">
                  {account.report_bucket_label ?? account.report_bucket ?? 'sin rubro'}
                </span>
                <span>
                  {account.in_period
                    ? <span className="badge aviso">Ya agregada</span>
                    : !account.mapping_confirmed
                      ? <span className="badge error">Mapeo pendiente</span>
                      : account.kind === 'general'
                        ? <span className="badge aviso">Cuenta general</span>
                        : <span className="badge ok">Disponible</span>}
                </span>
              </label>
            ))}
            {!results.length && !busy
              ? <div style={{ padding: 12 }} className="muted">Sin resultados.</div>
              : null}
          </div>
          <p className="footnote">
            Solo quedan fuera los grupos agrupadores, que no reciben saldos. Las cuentas
            generales sí aparecen: admiten saldo directo y conservan sus subcuentas, de modo
            que no hace falta llegar al último nivel de codificación. Las cuentas del Excel
            original sin saldo también aparecen; agregarlas no les asigna ningún importe.
          </p>
        </>
      ) : (
        <>
          <div className="row" style={{ marginBottom: 10 }}>
            <label>
              Raíz o grupo
              <input
                value={prefix}
                placeholder="6"
                onChange={(event) => setPrefix(event.target.value)}
                style={{ width: 90, marginLeft: 6 }}
              />
            </label>
            <button onClick={askSuggestion}>Sugerir siguiente código</button>
            {suggestion ? (
              <span className="muted" style={{ fontSize: 12 }}>
                {String(suggestion.message ?? '')}
                {suggestion.group_name ? ` · ${String(suggestion.group_name)}` : ''}
                {suggestion.suggested_code
                  ? ` · sugerido: ${String(suggestion.suggested_code)}` : ''}
              </span>
            ) : null}
            {/* Huecos de la numeración: se ofrecen de forma explicita y nunca se
                reutilizan de forma automatica, porque un codigo liberado por la
                recodificacion pudo pertenecer a otra cuenta. */}
            {suggestion && Array.isArray(suggestion.codigos_libres)
              && (suggestion.codigos_libres as string[]).length ? (
                <span className="muted" style={{ fontSize: 12 }}>
                  {`· códigos libres del grupo: `}
                  {(suggestion.codigos_libres as string[]).map((free) => (
                    <button
                      key={free}
                      className="ghost small"
                      onClick={() => setCode(free)}
                      title="Usar este código libre"
                    >
                      {free}
                    </button>
                  ))}
                </span>
              ) : null}
          </div>

          {suggestion && Array.isArray(suggestion.subgroups)
            && (suggestion.subgroups as { code: string; name: string }[]).length ? (
            <p className="footnote">
              Subgrupos disponibles:{' '}
              {(suggestion.subgroups as { code: string; name: string }[])
                .map((group) => `${group.code} ${group.name}`).join(' · ')}
            </p>
          ) : null}

          <div className="row" style={{ marginBottom: 10 }}>
            <label>
              Código
              <input
                value={code}
                placeholder="6.1.15"
                onChange={(event) => setCode(event.target.value)}
                style={{ width: 130, marginLeft: 6 }}
              />
            </label>
            <label style={{ flex: 1 }}>
              Nombre
              <input
                value={name}
                placeholder="Nombre de la cuenta"
                onChange={(event) => setName(event.target.value)}
                style={{ width: '100%', marginLeft: 6 }}
              />
            </label>
          </div>

          {classifyErrors.length
            ? <Alert level="error" title="Código inválido">{classifyErrors.join(' · ')}</Alert>
            : null}

          {classification ? (
            <div className="trace" style={{ marginBottom: 10 }}>
              <div><strong>Vista previa de clasificación</strong></div>
              <div>Raíz: {classification.root_code} · {classification.root_name}</div>
              <div>
                Padre: {classification.parent_code ?? '—'}{' '}
                {classification.parent_name ? `(${classification.parent_name})` : ''}{' '}
                {classification.parent_exists
                  ? (classification.parent_allows_children
                      ? (
                        <span className="badge ok">
                          {classification.parent_kind === 'general'
                            ? 'cuenta general: admite subcuentas'
                            : 'grupo válido'}
                        </span>
                      )
                      : <span className="badge aviso">el padre es una cuenta específica</span>)
                  : <span className="badge error">el grupo padre no existe</span>}
              </div>
              {classification.parent_exists && !classification.parent_allows_children ? (
                <label style={{ display: 'block', marginTop: 4 }}>
                  <input
                    type="checkbox"
                    checked={convertParent}
                    onChange={(event) => setConvertParent(event.target.checked)}
                  />{' '}
                  {`Convertir ${classification.parent_code} en cuenta general: conserva su `
                    + 'saldo directo y pasa a admitir subcuentas'}
                </label>
              ) : null}
              <div>Naturaleza habitual: {classification.nature}</div>
              <div>Nivel: {classification.level}
                {classification.canonical_ok ? '' : ' · formato no canónico'}</div>
              {classification.exists ? (
                <div className="neg">
                  El código ya existe ({classification.existing_name}). Selecciónelo en el
                  buscador del catálogo en lugar de crear otro.
                </div>
              ) : null}
            </div>
          ) : null}

          <div className="row" style={{ marginBottom: 10 }}>
            <label>
              Rubro financiero
              <select value={bucket} onChange={(event) => setBucket(event.target.value)}
                      style={{ marginLeft: 6 }}>
                <option value="">— deducir del catálogo —</option>
                {bucketOptions.map(([key, label]) => (
                  <option key={key} value={key}>{label}</option>
                ))}
              </select>
            </label>
            <label>
              Tratamiento de flujo
              <select value={cashflow} onChange={(event) => setCashflow(event.target.value)}
                      style={{ marginLeft: 6 }}>
                <option value="">— sin clasificar —</option>
                {cashflowOptions.map(([key, label]) => (
                  <option key={key} value={key}>{label}</option>
                ))}
              </select>
            </label>
            <label>
              <input
                type="checkbox"
                checked={isContra}
                onChange={(event) => setIsContra(event.target.checked)}
              />{' '}
              Es contracuenta
            </label>
            <label>
              <input
                type="checkbox"
                checked={allowsChildren}
                onChange={(event) => setAllowsChildren(event.target.checked)}
              />{' '}
              Cuenta general: admite saldo directo y subcuentas
            </label>
            {allowsChildren ? (
              <label>
                Alcance del saldo general
                <select
                  value={balanceScope}
                  onChange={(event) => setBalanceScope(event.target.value)}
                  style={{ marginLeft: 6 }}
                >
                  <option value="">— sin indicar —</option>
                  {Object.entries(meta?.balance_scopes ?? {}).map(([key, label]) => (
                    <option key={key} value={key}>{label}</option>
                  ))}
                </select>
              </label>
            ) : null}
          </div>

          <div className="row" style={{ marginBottom: 10, alignItems: 'flex-start' }}>
            <label style={{ flex: 1 }}>
              Etiquetas financieras
              <select
                multiple
                size={5}
                value={tags}
                onChange={(event) => setTags(
                  [...event.target.selectedOptions].map((option) => option.value),
                )}
                style={{ width: '100%', marginTop: 4 }}
              >
                {(meta?.tags ?? []).map((tag) => (
                  <option key={tag} value={tag}>{tag}</option>
                ))}
              </select>
            </label>
          </div>

          <div className="row">
            <button className="primary" disabled={!canCreate || busy} onClick={create}>
              Crear y agregar al período
            </button>
            <span className="muted" style={{ fontSize: 12 }}>
              Se valida en el frontend y nuevamente en el backend. La cuenta queda disponible
              para otros períodos y escenarios.
            </span>
          </div>
        </>
      )}
    </div>
  );
}

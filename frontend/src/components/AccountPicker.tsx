import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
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
  is_contra: boolean;
  path: { code: string; name: string }[];
  report_bucket: string | null;
  /** El grupo reparte sus cuentas en varios rubros: el usuario debe elegir uno. */
  bucket_ambiguous?: boolean;
  /** Rubros que ya usa el grupo. */
  bucket_options?: string[];
  /** Rubros entre los que se puede elegir (los del grupo primero). */
  bucket_choices?: string[];
  cashflow_bucket: string | null;
  suggested_tags: string[];
  canonical_ok: boolean;
  exists: boolean;
  existing_name: string | null;
  existing_allows_balance: boolean;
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
  const [classifying, setClassifying] = useState(false);
  const [creating, setCreating] = useState(false);
  const classificationRequest = useRef(0);
  const [bucket, setBucket] = useState('');
  const [cashflow, setCashflow] = useState('');
  const [tags, setTags] = useState<string[]>([]);
  const [isContra, setIsContra] = useState(false);
  // Cuenta general nueva: admite saldo directo y, a la vez, subcuentas.
  const [allowsChildren, setAllowsChildren] = useState(false);
  const [balanceScope, setBalanceScope] = useState('');
  // Conversion explicita del padre especifico en cuenta general.
  const [convertParent, setConvertParent] = useState(false);

  const changeCode = (value: string) => {
    classificationRequest.current += 1;
    setCode(value);
    setClassification(null);
    setClassifyErrors([]);
    setClassifying(Boolean(value.trim()));
    setErrorText(null);
    setBucket('');
    setCashflow('');
    setTags([]);
    setIsContra(false);
    setAllowsChildren(false);
    setBalanceScope('');
    setConvertParent(false);
  };

  useEffect(() => {
    if (!code.trim()) { setClassifying(false); return; }
    let active = true;
    const requestId = classificationRequest.current;
    const timer = window.setTimeout(async () => {
      try {
        const payload = await api.classifyCode(code.trim());
        if (!active || requestId !== classificationRequest.current) return;
        setClassifyErrors(payload.errors.map((error) => error.message));
        setClassification((payload.classification as unknown as Classification) ?? null);
        const deduced = payload.classification as unknown as Classification | null;
        setBucket(deduced?.report_bucket ?? '');
        setCashflow(deduced?.cashflow_bucket ?? '');
        setTags(deduced?.suggested_tags ?? []);
        setIsContra(deduced?.is_contra ?? false);
      } catch (exception) {
        if (!active || requestId !== classificationRequest.current) return;
        setClassifyErrors([exception instanceof ApiError ? exception.message : String(exception)]);
      } finally {
        if (active && requestId === classificationRequest.current) setClassifying(false);
      }
    }, 250);
    return () => { active = false; window.clearTimeout(timer); };
  }, [code]);

  const askSuggestion = async () => {
    if (!prefix.trim()) return;
    try {
      const payload = await api.suggestCode(prefix.trim());
      setSuggestion(payload);
      if (payload.suggested_code) changeCode(String(payload.suggested_code));
    } catch (exception) {
      setErrorText(exception instanceof ApiError ? exception.message : String(exception));
    }
  };

  const create = async () => {
    if (!canCreate || busy) return;
    const createdCode = classification?.code ?? code.trim();
    setCreating(true);
    setBusy(true);
    setErrorText(null);
    try {
      await api.createAccount({
        code: createdCode,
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
      changeCode('');
      setName('');
      setClassification(null);
      onDone(`Cuenta ${createdCode} creada y agregada al período`);
    } catch (exception) {
      if (exception instanceof ApiError) {
        const detail = exception.detail as { errors?: { message: string }[] } | undefined;
        setErrorText(detail?.errors?.map((error) => error.message).join(' · ') ?? exception.message);
      } else {
        setErrorText(String(exception));
      }
    } finally {
      setCreating(false);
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
    && !classifying && !classifyErrors.length
    && classification.parent_exists
    && (classification.parent_allows_children || convertParent)
    && (bucket || classification.report_bucket),
  );

  const addExisting = async () => {
    if (!classification || busy) return;
    setBusy(true);
    setErrorText(null);
    try {
      await api.addAccountsToPeriod(periodId, [classification.code]);
      onDone(`Cuenta ${classification.code} agregada al período`);
      await search();
    } catch (exception) {
      setErrorText(exception instanceof ApiError ? exception.message : String(exception));
    } finally {
      setBusy(false);
    }
  };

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
        <form className="account-create" onSubmit={(event) => {
          event.preventDefault();
          void create();
        }}>
          <p className="hint">Escribe el código completo y el nombre. La cuenta se ubicará automáticamente.</p>
          <div className="account-create-fields">
            <label>
              Código completo
              <input
                autoFocus
                required
                value={code}
                placeholder="Ej.: 6.1.14"
                onChange={(event) => changeCode(event.target.value)}
                autoComplete="off"
                spellCheck={false}
                disabled={busy}
                aria-describedby="account-location"
              />
            </label>
            <label>
              Nombre de la cuenta
              <input
                required
                value={name}
                placeholder="Nombre de la cuenta"
                onChange={(event) => setName(event.target.value)}
                disabled={busy}
              />
            </label>
          </div>

          <div id="account-location" aria-live="polite">
            {classifying ? <p className="hint">Buscando la ubicación de la cuenta...</p> : null}
            {classifyErrors.length
              ? <Alert level="error" title="Revisa el código">{classifyErrors.join(' · ')}</Alert>
              : null}
            {classification?.exists ? (
              <Alert level="aviso" title="Esta cuenta ya existe">
                <div>{classification.code} · {classification.existing_name}</div>
                {classification.existing_allows_balance ? (
                  <button
                    type="button"
                    className="primary small"
                    disabled={busy || results.some((a) => a.code === classification.code && a.in_period)}
                    onClick={() => { void addExisting(); }}
                  >
                    {results.some((a) => a.code === classification.code && a.in_period)
                      ? 'Ya está en este período' : 'Agregar esta cuenta al período'}
                  </button>
                ) : <div>Este código es un grupo. Añade otro segmento para crear una cuenta dentro de él.</div>}
              </Alert>
            ) : classification ? (
              <div className="account-location">
                <strong>Ubicación automática</strong>
                <div className="account-breadcrumb">
                  {(classification.path ?? []).map((item, index) => (
                    <span key={item.code}>
                      {index ? <span aria-hidden="true"> › </span> : null}
                      <span>{item.code} · {item.name}</span>
                    </span>
                  ))}
                </div>
                {classification.parent_exists ? (
                  <>
                    <div className="row">
                      <span>Rubro: <strong>{
                        bucket || classification.report_bucket
                          ? (meta?.report_buckets[bucket || classification.report_bucket || ''] ?? bucket)
                          : 'por elegir'}</strong></span>
                      <span>Flujo: <strong>{
                        cashflow || classification.cashflow_bucket
                          ? (meta?.cashflow_buckets[cashflow || classification.cashflow_bucket || ''] ?? cashflow)
                          : 'según el rubro'}</strong></span>
                    </div>
                    {classification.bucket_ambiguous ? (
                      <div className="account-bucket-choice">
                        <Alert level="aviso" title="Elige el rubro de esta cuenta">
                          Las cuentas de {classification.parent_code} no pertenecen a un solo
                          rubro, así que el código no basta para decidirlo. Los primeros de la
                          lista son los que ya usa este grupo.
                        </Alert>
                        <label>
                          Rubro financiero
                          <select
                            data-testid="bucket-choice"
                            value={bucket}
                            onChange={(event) => setBucket(event.target.value)}
                            style={{ marginLeft: 6 }}
                          >
                            <option value="">— elige un rubro —</option>
                            {(classification.bucket_choices ?? []).map((key) => (
                              <option key={key} value={key}>
                                {meta?.report_buckets[key] ?? key}
                                {classification.bucket_options?.includes(key) ? ' · usado en este grupo' : ''}
                              </option>
                            ))}
                          </select>
                        </label>
                      </div>
                    ) : null}
                    {classification.code !== code.trim()
                      ? <p className="hint">Se guardará con el código {classification.code}.</p> : null}
                    {!classification.parent_allows_children ? (
                      <label className="account-parent-option">
                        <input type="checkbox" checked={convertParent}
                               onChange={(event) => setConvertParent(event.target.checked)} />{' '}
                        Permitir subcuentas en {classification.parent_code} · {classification.parent_name}.
                        Su saldo actual se conserva.
                      </label>
                    ) : null}
                  </>
                ) : (
                  <Alert level="error" title="No existe el grupo de esta cuenta">
                    Falta el grupo {classification.parent_code}. Usa el código completo de un grupo existente.
                  </Alert>
                )}
              </div>
            ) : null}
          </div>

          <details className="account-options">
            <summary>No sé qué código usar</summary>
            <div className="row">
              <label>
                Grupo donde quieres crear la cuenta
                <input value={prefix} placeholder="Ej.: 6.1" onChange={(event) => setPrefix(event.target.value)} />
              </label>
              <button type="button" disabled={busy || !prefix.trim()} onClick={() => { void askSuggestion(); }}>
                Sugerir siguiente código
              </button>
            </div>
            {suggestion ? <p className="hint">{String(suggestion.message ?? '')}</p> : null}
            {suggestion && Array.isArray(suggestion.codigos_libres) && suggestion.codigos_libres.length ? (
              <div className="row">
                <span className="muted">Otros códigos disponibles:</span>
                {(suggestion.codigos_libres as string[]).map((free) => (
                  <button type="button" key={free} className="ghost small" onClick={() => changeCode(free)}>{free}</button>
                ))}
              </div>
            ) : null}
          </details>

          <details className="account-options">
            <summary>Ajustar clasificación (opcional)</summary>
            <fieldset disabled={busy || classifying || !classification}>
          <div className="row" style={{ marginBottom: 10 }}>
            <label>
              Rubro financiero
              <select value={bucket} onChange={(event) => setBucket(event.target.value)}
                      style={{ marginLeft: 6 }}>
                <option value="">Automático según el código</option>
                {bucketOptions.map(([key, label]) => (
                  <option key={key} value={key}>{label}</option>
                ))}
              </select>
            </label>
            <label>
              Tratamiento de flujo
              <select value={cashflow} onChange={(event) => setCashflow(event.target.value)}
                      style={{ marginLeft: 6 }}>
                <option value="">Automático según el código</option>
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

            </fieldset>
          </details>

          <div className="row">
            <button type="submit" className="primary" disabled={!canCreate || busy}>
              {creating ? 'Creando...' : 'Crear y agregar al período'}
            </button>
            <span className="muted" style={{ fontSize: 12 }}>Se agregará al período actual sin saldo inicial.</span>
          </div>
        </form>
      )}
    </div>
  );
}

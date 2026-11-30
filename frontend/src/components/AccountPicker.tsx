import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AccountInfo, ApiError, api } from '../api';
import { useApp } from '../state';
import { Alert } from './common';
import { GroupCreator } from './GroupCreator';
import { CodeSegments, ROOT_NAMES, canonicalPart, codePrefix, compatibleCashflows, editSegment, splitCode } from '../accountCode';

interface Props {
  periodId: number;
  onDone: (message: string) => void;
  onClose: () => void;
}

interface Classification {
  token: string;
  code: string;
  level: number;
  parent_code: string | null;
  parent_name: string | null;
  parent_secondary_name: string | null;
  parent_exists: boolean;
  hierarchy_active: boolean;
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
  bucket_reason?: string | null;
  /** Rubros que ya usa el grupo. */
  bucket_options?: string[];
  /** Rubros entre los que se puede elegir (los del grupo primero). */
  bucket_choices?: string[];
  cashflow_bucket: string | null;
  flow_ambiguous?: boolean;
  review_reasons?: string[];
  review_sources?: { code: string; name: string; note: string | null }[];
  code_reserved?: boolean;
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
  const [segments, setSegments] = useState<CodeSegments>(['', '', '', '']);
  const code = codePrefix(segments, 4);
  const parentCode = codePrefix(segments, 3);
  const groupCode = codePrefix(segments, 2);
  const rootCode = codePrefix(segments, 1);
  const [name, setName] = useState('');
  const [catalog, setCatalog] = useState<AccountInfo[]>([]);
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [catalogError, setCatalogError] = useState<string | null>(null);
  const [suggestion, setSuggestion] = useState<Record<string, unknown> | null>(null);
  const [suggesting, setSuggesting] = useState(false);
  const [classification, setClassification] = useState<Classification | null>(null);
  const [classifyErrors, setClassifyErrors] = useState<string[]>([]);
  const [classifying, setClassifying] = useState(false);
  const [creating, setCreating] = useState(false);
  const classificationRequest = useRef(0);
  const [classificationRevision, setClassificationRevision] = useState(0);
  const [bucket, setBucket] = useState('');
  const [cashflow, setCashflow] = useState('');
  const [tags, setTags] = useState<string[]>([]);
  const [isContra, setIsContra] = useState(false);
  const [reviewed, setReviewed] = useState(false);
  // Conversion explicita del padre especifico en cuenta general.
  const [convertParent, setConvertParent] = useState(false);

  useEffect(() => { setReviewed(false); }, [code, name, bucket, cashflow, tags, isContra]);

  const changeBucket = (value: string) => {
    setBucket(value);
    setIsContra(value === 'contra_ingreso' || Boolean(classification?.is_contra));
    // Al cambiar el rubro se descartan las sugerencias de la clasificacion
    // anterior; el backend resolvera el flujo para el rubro elegido.
    setCashflow('');
    setTags([]);
  };

  const changeTags = (next: string[]) => {
    setTags(next);
    const options = compatibleCashflows(bucket || classification?.report_bucket || '', next,
      meta?.cashflows_by_bucket ?? {}, meta?.tag_flows ?? {});
    setCashflow((current) => options.includes(current) ? current : options.length === 1 ? options[0] : '');
  };

  const changeCode = (value: string) => {
    const next = splitCode(value);
    setSegments(next);
    if (codePrefix(next, 4) === code) return;
    classificationRequest.current += 1;
    setClassification(null);
    setClassifyErrors([]);
    setClassifying(Boolean(codePrefix(splitCode(value), 4)));
    setErrorText(null);
    setBucket('');
    setCashflow('');
    setTags([]);
    setIsContra(false);
    setConvertParent(false);
  };

  const groupCreated = async (account: AccountInfo) => {
    // La seleccion del padre recien creado es explicita y no altera saldos.
    setCatalog((current) => [...current.filter((a) => a.code !== account.code), account]);
    changeCode(account.code + (account.level === 2 ? '..' : '.'));
    try {
      const payload = await api.accounts({ include_inactive: true, limit: 5000 });
      setCatalog(payload.accounts);
    } catch {
      setCatalogError('El grupo se creó; vuelve a abrir el formulario para actualizar todo el catálogo.');
    }
  };

  useEffect(() => {
    if (tab !== 'nueva') return;
    let active = true;
    setCatalogLoading(true);
    setCatalogError(null);
    void api.accounts({ include_inactive: true, limit: 5000 }).then((payload) => {
      if (!active) return;
      if (payload.truncated) {
        setCatalogError('El catálogo supera el límite de carga. Usa los campos de código o filtra el catálogo.');
      }
      setCatalog(payload.accounts);
    }).catch((exception: unknown) => {
      if (active) setCatalogError(exception instanceof Error ? exception.message : String(exception));
    }).finally(() => { if (active) setCatalogLoading(false); });
    return () => { active = false; };
  }, [tab]);

  const changeSegment = (index: number, value: string) => {
    if (!/^[0-9]*$/.test(value) || value.length > (index === 0 ? 1 : 2)) return;
    changeCode(editSegment(segments, index, value).join('.'));
  };

  const activeAccount = (account: AccountInfo) => account.code.split('.').every((_, index, parts) => (
    Boolean(catalog.find((a) => a.code === parts.slice(0, index + 1).join('.'))?.active)
  ));
  const groups = catalog.filter((a) => a.parent_code === rootCode && a.level === 2 && activeAccount(a));
  const parents = catalog.filter((a) => a.parent_code === groupCode && a.level === 3 && activeAccount(a));

  // Solo cambia la sugerencia al cambiar de padre. Una respuesta tardia no
  // puede reemplazar el cuarto segmento que el usuario ya haya escrito.
  useEffect(() => {
    setSuggestion(null);
    if (tab !== 'nueva' || !parentCode) { setSuggesting(false); return; }
    let active = true;
    setSuggesting(true);
    void api.suggestCode(parentCode).then((payload) => {
      if (!active) return;
      setSuggestion(payload);
      if (payload.suggested_code) {
        const suggested = splitCode(String(payload.suggested_code));
        setSegments((current) => (
          codePrefix(current, 3) === parentCode && !current[3] ? suggested : current
        ));
      }
    }).catch((exception: unknown) => {
      if (active) setSuggestion({ message: exception instanceof Error ? exception.message : String(exception) });
    }).finally(() => { if (active) setSuggesting(false); });
    return () => { active = false; };
  }, [parentCode, tab]);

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
  }, [code, classificationRevision]);

  const create = async () => {
    if (!canCreate || busy || creating) return;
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
        convert_parent_to_general: convertParent,
        classification_reviewed: reviewed,
        classification_token: classification?.token,
        add_to_period_id: periodId,
      });
      changeCode('');
      setName('');
      setClassification(null);
      // Refresca las opciones y las cuentas ya presentes en este periodo.
      void search();
      void api.accounts({ include_inactive: true, limit: 5000 })
        .then((payload) => setCatalog(payload.accounts))
        .catch(() => setCatalogError('La cuenta se creó. Vuelve a abrir el formulario para actualizar las opciones.'));
      onDone(`Cuenta ${createdCode} creada y agregada al período`);
    } catch (exception) {
      if (exception instanceof ApiError) {
        const detail = exception.detail as { errors?: { field?: string; message: string }[] } | undefined;
        setErrorText(detail?.errors?.map((error) => error.message).join(' · ') ?? exception.message);
        if (detail?.errors?.some((error) => error.field === 'classification_token')) {
          classificationRequest.current += 1;
          setClassifying(true);
          setClassificationRevision((current) => current + 1);
        }
      } else {
        setErrorText(String(exception));
      }
    } finally {
      setCreating(false);
      setBusy(false);
    }
  };

  const bucketOptions = useMemo(
    () => Object.entries(meta?.report_buckets ?? {})
      .filter(([key]) => meta?.report_bucket_roots[rootCode]?.includes(key)),
    [meta, rootCode],
  );
  const cashflowOptions = useMemo(
    () => Object.entries(meta?.cashflow_buckets ?? {}).filter(([key]) => (
      meta?.cashflows_by_bucket[bucket || classification?.report_bucket || '']?.includes(key)
      && tags.every((tag) => !meta?.tag_flows[tag] || meta.tag_flows[tag].includes(key))
    )),
    [meta, bucket, classification, tags],
  );
  const shownCashflow = cashflow || ((!bucket || bucket === classification?.report_bucket)
    ? classification?.cashflow_bucket : null);
  const mustChooseFlow = classification?.flow_ambiguous
    || Boolean(bucket && bucket !== classification?.report_bucket && cashflowOptions.length > 1);
  const shownNature = classification && isContra !== classification.is_contra
    ? (classification.nature === 'deudora' ? 'acreedora' : 'deudora') : classification?.nature;

  const canCreate = Boolean(
    code.trim() && name.trim() && classification && !classification.exists
    && !classifying && !classifyErrors.length
    && classification.parent_exists
    && classification.hierarchy_active
    && (classification.parent_allows_children || convertParent)
    && (bucket || classification.report_bucket)
    && !classification.code_reserved
    && cashflowOptions.length > 0
    && (!cashflow || cashflowOptions.some(([key]) => key === cashflow))
    && (!mustChooseFlow || cashflow)
    && (!(classification.review_reasons?.length) || reviewed),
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
      ) : (<>
        <GroupCreator catalog={catalog} disabled={busy || creating || catalogLoading} onCreated={groupCreated} />
        <form className="account-create" onSubmit={(event) => {
          event.preventDefault();
          void create();
        }}>
          <p className="hint">Elige qué cuenta quieres crear. Propondremos un código de cuatro segmentos que puedes editar.</p>
          {catalogError ? <Alert level="aviso" title="Catálogo">{catalogError}</Alert> : null}
          <div className="account-guide">
            <label>Tipo de cuenta
              <select autoFocus value={rootCode} disabled={busy}
                      onChange={(event) => changeCode(`${event.target.value}...`)}>
                <option value="">Elige un tipo</option>
                {Object.entries(ROOT_NAMES).map(([key, label]) => <option key={key} value={key}>{key} · {label}</option>)}
              </select>
            </label>
            <label>Grupo
              <select value={groups.some((a) => a.code === groupCode) ? groupCode : ''}
                      disabled={busy || catalogLoading || !rootCode}
                      onChange={(event) => changeCode(`${event.target.value}..`)}>
                <option value="">{catalogLoading ? 'Cargando catálogo…' : 'Elige un grupo'}</option>
                {groups.map((a) => <option key={a.code} value={a.code}>{a.code} · {a.name}</option>)}
              </select>
            </label>
            <label>Cuenta principal
              <select value={parents.some((a) => a.code === parentCode) ? parentCode : ''}
                      disabled={busy || catalogLoading || !groupCode}
                      onChange={(event) => changeCode(`${event.target.value}.`)}>
                <option value="">Elige dónde crear la subcuenta</option>
                {parents.map((a) => <option key={a.code} value={a.code}>
                  {a.code} · {a.name}{a.allows_children ? '' : ' · requiere habilitar subcuentas'}
                </option>)}
              </select>
            </label>
          </div>
          {groupCode && !catalogLoading && !parents.length && !catalogError ? (
            <p className="hint">Este grupo no tiene cuentas principales activas de tres niveles. Elige otro grupo; no se crearán padres automáticamente.</p>
          ) : null}
          <fieldset className="account-code-fields" disabled={busy}>
            <legend>Código de identificación · cuatro segmentos obligatorios</legend>
            {['Tipo', 'Grupo', 'Cuenta principal', 'Subcuenta nueva'].map((label, index) => {
              const prefixCode = codePrefix(segments, index + 1);
              const meaning = index === 3 ? name.trim() || 'Nombre de la cuenta que vas a crear'
                : catalog.find((a) => a.code === prefixCode)?.name
                  || (index === 0 ? ROOT_NAMES[rootCode] : '') || 'Elige un nivel existente';
              return <label key={label}>
                <span>{index + 1}. {label}</span>
                <input aria-label={`Segmento ${index + 1}: ${label}`}
                       required inputMode="numeric" pattern={index === 0 ? '[1-6]' : '[0-9]{1,2}'}
                       maxLength={index === 0 ? 1 : 2} value={segments[index]}
                       placeholder={index < 2 ? '1' : '01'} autoComplete="off"
                       onBlur={() => {
                         const canonical = canonicalPart(segments[index], index);
                         if (canonical && canonical !== segments[index]) {
                           const next = [...segments] as CodeSegments;
                           next[index] = canonical;
                           changeCode(next.join('.'));
                         }
                       }}
                       onChange={(event) => changeSegment(index, event.target.value)} />
                <small>{meaning}</small>
              </label>;
            })}
          </fieldset>
          <div className="account-code-preview" aria-live="polite">
            <span>Código completo</span>
            <strong data-testid="account-code-preview">{segments.map((part, index) => canonicalPart(part, index) || '—').join('.')}</strong>
            <small>Tipo: 1–6. Los otros segmentos: 1–99; los dos últimos se guardan con dos dígitos.</small>
          </div>
          {segments.some((part, index) => part !== '' && !canonicalPart(part, index)) ? (
            <Alert level="error" title="Revisa los segmentos">Usa tipo 1–6 y valores 1–99 en los demás campos. No se admite 00.</Alert>
          ) : null}
          <div className="account-create-fields">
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
            {bucket && tags.length > 0 && !cashflowOptions.length ? (
              <Alert level="error" title="Etiquetas incompatibles">Las etiquetas elegidas no comparten un tratamiento de flujo. Revisa los conceptos de esta cuenta.</Alert>
            ) : null}
            {classification?.code_reserved ? (
              <Alert level="error" title="Codigo reservado">Este codigo tuvo otra identidad. Usa el siguiente numero sugerido.</Alert>
            ) : null}
            {mustChooseFlow ? (
              <Alert level="aviso" title="Elige el tratamiento de flujo">
                <p>Hay varios tratamientos posibles. Selecciona el de la nueva cuenta.</p>
                <select aria-label="Elegir flujo de la cuenta" value={cashflow}
                        onChange={(event) => setCashflow(event.target.value)}>
                  <option value="">- elige un tratamiento -</option>
                  {cashflowOptions.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
                </select>
              </Alert>
            ) : null}
            {classification?.review_reasons?.length ? (
              <Alert level="aviso" title="Revisa la clasificacion propuesta">
                {classification.review_reasons.map((reason) => <p key={reason}>{reason}</p>)}
                {classification.review_sources?.map((source) => source.note ? (
                  <p key={source.code}>{source.code}: {source.note}</p>
                ) : null)}
                <label><input type="checkbox" checked={reviewed}
                  onChange={(event) => setReviewed(event.target.checked)} />{' '}
                  He revisado el rubro, flujo, naturaleza y etiquetas de esta cuenta.
                </label>
              </Alert>
            ) : null}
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
                ) : <div>Este código pertenece a un grupo. Elige otro número de subcuenta.</div>}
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
                    {!classification.hierarchy_active ? <Alert level="error" title="Jerarquía inactiva">Elige una cuenta principal y grupos activos.</Alert> : null}
                    <div className="row">
                      <span>Rubro: <strong>{
                        bucket || classification.report_bucket
                          ? (meta?.report_buckets[bucket || classification.report_bucket || ''] ?? bucket)
                          : 'por elegir'}</strong></span>
                      <span>Flujo: <strong>{
                        shownCashflow ? (meta?.cashflow_buckets[shownCashflow] ?? shownCashflow)
                          : 'Automático según el rubro elegido'}</strong></span>
                      <span>Naturaleza: <strong>{shownNature}</strong>{isContra ? ' · contracuenta' : ''}</span>
                    </div>
                    {classification.bucket_ambiguous ? (
                      <div className="account-bucket-choice">
                        <Alert level="aviso" title="Elige el rubro de esta cuenta">
                          {classification.bucket_reason === 'grupo_sin_clasificacion'
                            ? `La cuenta principal ${classification.parent_code} todavía no tiene una familia con clasificación concluyente. Elige el rubro antes de guardar.`
                            : `Las cuentas de ${classification.parent_code} usan varios rubros. Elige uno; los primeros de la lista son los que ya usa el grupo.`}
                        </Alert>
                        <label>
                          Rubro financiero
                          <select
                            data-testid="bucket-choice"
                            value={bucket}
                            onChange={(event) => changeBucket(event.target.value)}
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
                        <input type="checkbox" checked={convertParent} disabled={busy || creating}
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

          <div className="account-suggestion" aria-live="polite">
            {suggesting ? <p className="hint">Buscando el siguiente número disponible…</p> : null}
            {suggestion ? <p className="hint">{String(suggestion.message ?? '')}</p> : null}
            {suggestion?.suggested_code ? <button type="button" className="ghost small" disabled={busy}
              onClick={() => changeCode(String(suggestion.suggested_code))}>Usar sugerencia {String(suggestion.suggested_code)}</button> : null}
            {suggestion && Array.isArray(suggestion.codigos_libres) && suggestion.codigos_libres.length ? (
              <div className="row">
                <span className="muted">Otros códigos disponibles:</span>
                {(suggestion.codigos_libres as string[]).map((free) => (
                  <button type="button" key={free} className="ghost small" onClick={() => changeCode(free)}>{free}</button>
                ))}
              </div>
            ) : null}
          </div>

          <details className="account-options">
            <summary>Ajustar clasificación (opcional)</summary>
            <fieldset disabled={busy || classifying || !classification}>
          <div className="row" style={{ marginBottom: 10 }}>
            <label>
              Rubro financiero
              <select value={bucket} onChange={(event) => changeBucket(event.target.value)}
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
          </div>

          <div className="row" style={{ marginBottom: 10, alignItems: 'flex-start' }}>
            <label style={{ flex: 1 }}>
              Etiquetas financieras
              <select
                multiple
                size={5}
                value={tags}
                onChange={(event) => changeTags(
                  [...event.target.selectedOptions].map((option) => option.value),
                )}
                style={{ width: '100%', marginTop: 4 }}
              >
                {(meta?.tags ?? []).filter((tag) => (
                  meta?.tag_buckets[tag]?.includes(bucket || classification?.report_bucket || '')
                )).map((tag) => (
                  <option key={tag} value={tag}>{tag}</option>
                ))}
              </select>
            </label>
          </div>

            </fieldset>
          </details>

          <div className="row">
            <button type="submit" className="primary" disabled={!canCreate || busy || creating}>
              {creating ? 'Creando...' : 'Crear y agregar al período'}
            </button>
            <span className="muted" style={{ fontSize: 12 }}>Se agregará al período actual sin saldo inicial.</span>
          </div>
        </form></>
      )}
    </div>
  );
}

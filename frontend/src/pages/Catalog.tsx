import { useCallback, useEffect, useRef, useState } from 'react';
import { AccountInfo, ApiError, api } from '../api';
import { Alert, Badge, EmptyState, PageHead, Spinner } from '../components/common';
import { useApp } from '../state';
import { compatibleCashflows } from '../accountCode';

export function Catalog() {
  const { meta, targetPeriod, reload } = useApp();
  const [query, setQuery] = useState('');
  const [root, setRoot] = useState('');
  const [onlyPending, setOnlyPending] = useState(false);
  const [accounts, setAccounts] = useState<AccountInfo[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<AccountInfo | null>(null);
  const [draft, setDraft] = useState<Record<string, unknown>>({});
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const editorRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    if (!selected) return;
    const dialog = editorRef.current;
    dialog?.showModal();
    return () => { dialog?.close(); };
  }, [selected]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const payload = await api.accounts({
        query, root, include_inactive: true, limit: 2000,
        period_id: targetPeriod?.id,
      });
      setAccounts(payload.accounts);
      setTotal(payload.total);
      setError(null);
    } catch (exception) {
      setError(exception instanceof ApiError ? exception.message : String(exception));
    } finally {
      setLoading(false);
    }
  }, [query, root, targetPeriod]);

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 200);
    return () => window.clearTimeout(timer);
  }, [load]);

  const visible = onlyPending
    ? accounts.filter((account) => account.allows_balance
      && (!account.mapping_confirmed || account.needs_review))
    : accounts;

  const select = (account: AccountInfo) => {
    setError(null);
    setSelected(account);
    setDraft({
      alias: account.alias ?? '',
      report_bucket: account.report_bucket ?? '',
      cashflow_bucket: account.cashflow_bucket ?? '',
      tags: account.tags,
      active: account.active,
      mapping_confirmed: account.mapping_confirmed,
      needs_review: account.needs_review,
      is_contra: account.is_contra,
      allows_children: account.allows_children,
      balance_scope: account.balance_scope ?? '',
    });
  };

  const save = async () => {
    if (!selected) return;
    try {
      await api.patchAccount(selected.id, {
        alias: (draft.alias as string) || null,
        report_bucket: (draft.report_bucket as string) || null,
        cashflow_bucket: (draft.cashflow_bucket as string) || null,
        tags: draft.tags as string[],
        active: draft.active as boolean,
        mapping_confirmed: draft.mapping_confirmed as boolean,
        needs_review: draft.needs_review as boolean,
        is_contra: draft.is_contra as boolean,
        allows_children: draft.allows_children as boolean,
        balance_scope: (draft.balance_scope as string) || null,
      });
      setMessage(`Cuenta ${selected.code} actualizada.`);
      setSelected(null);
      await Promise.all([load(), reload()]);
    } catch (exception) {
      setError(exception instanceof ApiError ? exception.message : String(exception));
    }
  };

  const pending = accounts.filter(
    (account) => account.allows_balance
      && (!account.mapping_confirmed || account.needs_review)).length;

  return (
    <>
      <PageHead title="Catálogo de cuentas" />

      {message ? (
        <Alert level="ok" title="Guardado" saved>
          {message} <button className="ghost small" onClick={() => setMessage(null)}>Ocultar</button>
        </Alert>
      ) : null}
      {error && !selected ? <Alert level="error" title="Error">{error}</Alert> : null}

      <div className="card">
        <div className="row" style={{ marginBottom: 10 }}>
          <input
            placeholder="Buscar por código, nombre original o nombre de Altamira"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            title="Buscar por código, nombre original o nombre de Altamira"
            style={{ minWidth: 'min(360px, 100%)', flex: '1 1 320px' }}
          />
          <select value={root} onChange={(event) => setRoot(event.target.value)}>
            <option value="">Todos los grupos</option>
            <option value="1">1 · Activos</option>
            <option value="2">2 · Pasivos</option>
            <option value="3">3 · Capital</option>
            <option value="4">4 · Ingresos</option>
            <option value="5">5 · Costos</option>
            <option value="6">6 · Gastos</option>
          </select>
          <label>
            <input
              type="checkbox"
              checked={onlyPending}
              onChange={(event) => setOnlyPending(event.target.checked)}
            />{' '}
            Solo mapeo pendiente ({pending})
          </label>
          <span className="muted" style={{ fontSize: 12 }}>
            {loading ? 'Cargando…' : `${visible.length} de ${total} cuentas`}
          </span>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th style={{ width: 100 }}>Código</th>
                <th>Nombre</th>
                <th style={{ width: 90 }}>Tipo</th>
                <th style={{ width: 95 }}>Naturaleza</th>
                <th style={{ width: 150 }}>Rubro</th>
                <th style={{ width: 150 }}>Flujo</th>
                <th style={{ width: 160 }}>Etiquetas</th>
                <th style={{ width: 120 }}>Origen</th>
                <th style={{ width: 120 }}>Estado</th>
                <th style={{ width: 70 }} />
              </tr>
            </thead>
            <tbody>
              {visible.map((account) => (
                <tr key={account.code} className={account.is_group ? 'grupo' : ''}>
                  <td className="code" style={{ paddingLeft: 10 + (account.level - 1) * 10 }}>
                    {account.code}
                  </td>
                  <td>
                    {account.name}
                    {/* Nombre usado en Altamira: misma cuenta, segunda línea. */}
                    {account.secondary_name
                      ? <div className="alt-name">{account.secondary_name}</div>
                      : null}
                  </td>
                  <td style={{ fontSize: 12 }} title={account.kind_help ?? ''}>
                    {account.kind_label ?? (account.is_group ? 'Grupo' : 'Imputable')}
                  </td>
                  <td style={{ fontSize: 12 }}>
                    {account.nature}{account.is_contra ? ' · contra' : ''}
                  </td>
                  <td style={{ fontSize: 12 }}>
                    {account.report_bucket_label ?? account.report_bucket ?? '—'}
                  </td>
                  <td style={{ fontSize: 12 }}>
                    {meta?.cashflow_buckets[account.cashflow_bucket ?? ''] ?? '—'}
                  </td>
                  <td className="formula">{account.tags.join(', ') || '—'}</td>
                  <td style={{ fontSize: 12 }}>
                    {account.origin === 'excel_original' ? 'Excel original'
                      : account.origin === 'extension_altamira' ? 'Extensión Altamira'
                      : 'Personalizada'}
                  </td>
                  <td>
                    {!account.active ? <Badge status="no_aplica">Inactiva</Badge>
                      : !account.allows_balance ? <Badge status="no_aplica">Solo agrupa</Badge>
                      : account.needs_review ? <Badge status="aviso">Revisión pendiente</Badge>
                      : account.mapping_confirmed ? <Badge status="ok">Mapeo listo</Badge>
                      : <Badge status="aviso">Mapeo pendiente</Badge>}
                    {account.note
                      ? <div className="muted" style={{ fontSize: 11 }}>{account.note}</div>
                      : null}
                    {account.in_period
                      ? <div className="muted" style={{ fontSize: 11 }}>en el período</div>
                      : null}
                  </td>
                  <td>
                    {account.is_group ? null : (
                      <button className="ghost small" onClick={() => select(account)}>
                        Editar
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {!visible.length && !loading
                ? <tr><td colSpan={10}><EmptyState>Sin resultados.</EmptyState></td></tr>
                : null}
            </tbody>
          </table>
        </div>
        <p className="footnote">
          Un grupo agrupador solo navega y no admite saldos. Una cuenta general admite saldo
          directo y conserva sus subcuentas disponibles: tener subcuentas no la invalida, de
          modo que no hace falta llegar al último nivel de codificación para capturar.
          Una cuenta con historial no se elimina: se desactiva conservando sus relaciones.
          El nombre de la primera línea es el del Excel original y, debajo, el que usa
          Altamira; ambos son la misma cuenta y se pueden buscar.
        </p>
      </div>

      {selected ? (
        <dialog
          ref={editorRef}
          className="catalog-editor"
          aria-labelledby="catalog-editor-title"
          aria-modal="true"
          onCancel={() => setSelected(null)}
        >
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <h2 id="catalog-editor-title">{selected.code} · {selected.name}</h2>
            <button className="ghost" onClick={() => setSelected(null)}>Cerrar</button>
          </div>
          {error ? <Alert level="error" title="Error">{error}</Alert> : null}
          <p className="hint">
            Complete el mapeo para que la cuenta participe correctamente en los cálculos.
            El nombre original del Excel no se modifica: el nombre de Altamira se muestra
            como segunda línea y también sirve para buscar.
            {selected.note ? ` ${selected.note}` : ''}
          </p>
          <div className="grid-3">
            <label>
              Nombre usado en Altamira (segunda línea)
              <input
                autoFocus
                className="w-100"
                value={String(draft.alias ?? '')}
                onChange={(event) => setDraft({ ...draft, alias: event.target.value })}
              />
            </label>
            <label>
              Rubro financiero
              <select
                className="w-100"
                value={String(draft.report_bucket ?? '')}
                onChange={(event) => setDraft({ ...draft, report_bucket: event.target.value,
                  cashflow_bucket: '', tags: [], mapping_confirmed: false,
                  is_contra: event.target.value === 'contra_ingreso' || Boolean(draft.is_contra) })}
              >
                <option value="">— sin rubro —</option>
                {Object.entries(meta?.report_buckets ?? {}).filter(([key]) => (
                  meta?.report_bucket_roots[selected.root]?.includes(key)
                )).map(([key, label]) => (
                  <option key={key} value={key}>{label}</option>
                ))}
              </select>
            </label>
            <label>
              Tratamiento de flujo de efectivo
              <select
                className="w-100"
                value={String(draft.cashflow_bucket ?? '')}
                onChange={(event) => setDraft({ ...draft, cashflow_bucket: event.target.value })}
              >
                <option value="">— sin clasificar —</option>
                {Object.entries(meta?.cashflow_buckets ?? {}).filter(([key]) => (
                  meta?.cashflows_by_bucket[String(draft.report_bucket)]?.includes(key)
                  && (draft.tags as string[]).every((tag) => !meta?.tag_flows[tag] || meta.tag_flows[tag].includes(key))
                )).map(([key, label]) => (
                  <option key={key} value={key}>{label}</option>
                ))}
              </select>
            </label>
          </div>
          <div className="row" style={{ alignItems: 'flex-start', marginTop: 10 }}>
            <label style={{ minWidth: 260 }}>
              Etiquetas financieras
              <select
                multiple
                size={6}
                className="w-100"
                value={draft.tags as string[]}
                onChange={(event) => {
                  const tags = [...event.target.selectedOptions].map((option) => option.value);
                  const options = compatibleCashflows(String(draft.report_bucket), tags,
                    meta?.cashflows_by_bucket ?? {}, meta?.tag_flows ?? {});
                  const current = String(draft.cashflow_bucket ?? '');
                  setDraft({ ...draft, tags, cashflow_bucket: options.includes(current)
                    ? current : options.length === 1 ? options[0] : '', mapping_confirmed: false });
                }}
              >
                {(meta?.tags ?? []).filter((tag) => meta?.tag_buckets[tag]?.includes(String(draft.report_bucket))).map((tag) => (
                  <option key={tag} value={tag}>{tag}</option>
                ))}
              </select>
            </label>
            <div>
              <label style={{ display: 'block' }}>
                <input
                  type="checkbox"
                  checked={Boolean(draft.is_contra)}
                  onChange={(event) => setDraft({ ...draft, is_contra: event.target.checked })}
                />{' '}
                Es contracuenta (resta dentro de su rubro)
              </label>
              <label style={{ display: 'block' }}>
                <input
                  type="checkbox"
                  checked={Boolean(draft.mapping_confirmed)}
                  onChange={(event) => setDraft(
                    { ...draft, mapping_confirmed: event.target.checked })}
                />{' '}
                Mapeo confirmado
              </label>
              <label style={{ display: 'block' }}>
                <input
                  type="checkbox"
                  checked={Boolean(draft.needs_review)}
                  onChange={(event) => setDraft({ ...draft, needs_review: event.target.checked })}
                />{' '}
                Requiere revisión del tratamiento financiero
              </label>
              <label style={{ display: 'block' }}>
                <input
                  type="checkbox"
                  checked={Boolean(draft.active)}
                  onChange={(event) => setDraft({ ...draft, active: event.target.checked })}
                />{' '}
                Activa
              </label>
              {selected.is_group ? null : (
                <>
                  <label style={{ display: 'block' }}>
                    <input
                      type="checkbox"
                      checked={Boolean(draft.allows_children)}
                      disabled={selected.level >= 4}
                      onChange={(event) => setDraft(
                        { ...draft, allows_children: event.target.checked })}
                    />{' '}
                    Cuenta general: admite saldo directo y subcuentas
                  </label>
                  {draft.allows_children ? (
                    <label style={{ display: 'block', marginTop: 6 }}>
                      Alcance del saldo general
                      <select
                        className="w-100"
                        value={String(draft.balance_scope ?? '')}
                        onChange={(event) => setDraft(
                          { ...draft, balance_scope: event.target.value })}
                      >
                        <option value="">— sin indicar —</option>
                        {Object.entries(meta?.balance_scopes ?? {}).map(([key, label]) => (
                          <option key={key} value={key}>{label}</option>
                        ))}
                      </select>
                    </label>
                  ) : null}
                </>
              )}
            </div>
          </div>
          <div className="row" style={{ marginTop: 12 }}>
            <button className="primary" onClick={save}>Guardar cambios</button>
            <span className="muted" style={{ fontSize: 12 }}>
              Se registra en la bitácora de auditoría y recalcula los módulos afectados.
            </span>
          </div>
        </dialog>
      ) : null}

      {loading && !accounts.length ? <Spinner /> : null}
    </>
  );
}

import { useEffect, useState } from 'react';
import { AccountInfo, api } from '../api';
import { codePrefix, splitCode } from '../accountCode';
import { Alert } from './common';

interface Props {
  catalog: AccountInfo[];
  disabled: boolean;
  onCreated: (account: AccountInfo) => Promise<void>;
}

export function GroupCreator({ catalog, disabled, onCreated }: Props) {
  const [level, setLevel] = useState(2);
  const [parentCode, setParentCode] = useState('');
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [convertParent, setConvertParent] = useState(false);
  const [saving, setSaving] = useState(false);
  const [suggesting, setSuggesting] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [created, setCreated] = useState('');
  const parent = catalog.find((account) => account.code === parentCode);
  const activeHierarchy = (account: AccountInfo) => account.code.split('.').every((_, index, parts) => (
    Boolean(catalog.find((a) => a.code === parts.slice(0, index + 1).join('.'))?.active)
  ));
  const choices = catalog.filter((account) => account.level === level - 1 && activeHierarchy(account));
  const canonical = code.split('.').length === level ? codePrefix(splitCode(code), level) : '';
  const matchesParent = canonical.slice(0, canonical.lastIndexOf('.')) === parentCode;
  const duplicate = catalog.some((account) => account.code === canonical);

  useEffect(() => {
    if (!parentCode) return;
    let active = true;
    setSuggesting(true);
    void api.suggestCode(parentCode).then((payload) => {
      if (!active) return;
      setMessage(String(payload.message ?? ''));
      if (payload.suggested_code) setCode((current) => current || String(payload.suggested_code));
    }).catch((exception: unknown) => {
      if (active) setError(exception instanceof Error ? exception.message : String(exception));
    }).finally(() => { if (active) setSuggesting(false); });
    return () => { active = false; };
  }, [parentCode]);

  const selectParent = (value: string) => {
    setParentCode(value);
    setCode('');
    setConvertParent(false);
    setError('');
    setMessage('');
    setSuggesting(false);
  };

  const canCreate = Boolean(parent && activeHierarchy(parent) && canonical && matchesParent && !duplicate
    && name.trim() && (parent.allows_children || convertParent) && !disabled && !saving && !suggesting);

  const create = async () => {
    if (!canCreate) return;
    setSaving(true);
    setError('');
    try {
      const payload = await api.createGroup({ code: canonical, name: name.trim(), convert_parent_to_general: convertParent });
      setCreated(`${payload.account.code} · ${payload.account.name}`);
      setCode('');
      setName('');
      selectParent('');
      await onCreated(payload.account);
    } catch (exception) {
      setError(exception instanceof Error ? exception.message : String(exception));
    } finally {
      setSaving(false);
    }
  };

  return <details className="account-options account-group-creator">
    <summary>Crear grupo o cuenta principal</summary>
    <p className="hint">Define un padre nuevo y su significado antes de crear la subcuenta. Los grupos de dos segmentos y las cuentas principales de tres sólo agrupan: no reciben saldos.</p>
    {created ? <Alert level="ok" title="Grupo creado">{created}. Ya está disponible en las opciones del formulario.</Alert> : null}
    {error ? <Alert level="error" title="No se pudo crear el grupo">{error}</Alert> : null}
    <form onSubmit={(event) => { event.preventDefault(); void create(); }}>
      <fieldset disabled={disabled || saving} className="account-group-fields">
        <label>Nivel del nuevo grupo
          <select value={level} onChange={(event) => { setLevel(Number(event.target.value)); selectParent(''); }}>
            <option value={2}>Grupo · dos segmentos</option>
            <option value={3}>Cuenta principal · tres segmentos</option>
          </select>
        </label>
        <label>Padre del nuevo grupo
          <select required value={parentCode} onChange={(event) => selectParent(event.target.value)}>
            <option value="">Elige un padre existente</option>
            {choices.map((account) => <option key={account.code} value={account.code}>
              {account.code} · {account.name}{account.allows_children ? '' : ' · requiere habilitar subcuentas'}
            </option>)}
          </select>
        </label>
        <label>Código del nuevo grupo
          <input required value={code} placeholder={level === 2 ? 'Ej.: 1.4' : 'Ej.: 1.4.01'}
                 inputMode="decimal" autoComplete="off" onChange={(event) => setCode(event.target.value)} />
        </label>
        <label>Nombre y significado del grupo
          <input required value={name} placeholder="Ej.: Activos de la nueva línea de negocio"
                 onChange={(event) => setName(event.target.value)} />
        </label>
      </fieldset>
      {parent && !parent.allows_children ? <label className="account-parent-option">
        <input type="checkbox" checked={convertParent} disabled={disabled || saving}
               onChange={(event) => setConvertParent(event.target.checked)} />{' '}
        Habilitar subcuentas en {parent.code} · {parent.name}. Su saldo se conserva y el alcance queda por determinar.
      </label> : null}
      {code && (!canonical || !matchesParent) ? <p className="hint">Completa {level} segmentos entre 1 y 99 bajo el padre seleccionado; la raíz debe estar entre 1 y 6.</p> : null}
      {duplicate ? <p className="hint">Ese código ya existe. Selecciónalo en el formulario o elige otro número.</p> : null}
      {suggesting ? <p className="hint">Buscando el siguiente código del padre…</p> : message ? <p className="hint">{message}</p> : null}
      <button type="submit" disabled={!canCreate}>{saving ? 'Creando grupo…' : 'Crear grupo'}</button>
    </form>
  </details>;
}

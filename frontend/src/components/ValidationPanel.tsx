import { Fragment, useState } from 'react';
import { Validation } from '../api';
import { Badge } from './common';

const STATUS_TEXT: Record<string, string> = {
  ok: 'Correcto',
  aviso: 'Aviso',
  error: 'Error',
  no_aplica: 'No aplica',
};

export function ValidationPanel({ validation, compact = false }: {
  validation: Validation; compact?: boolean;
}) {
  const [open, setOpen] = useState<string | null>(null);
  return (
    <div className="card">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h2>Panel de validación {validation.year}</h2>
        <Badge status={validation.status}>{validation.message}</Badge>
      </div>
      <div className="table-wrap" style={{ maxHeight: compact ? 280 : '60vh', marginTop: 8 }}>
        <table>
          <thead>
            <tr>
              <th>Conciliación</th>
              <th style={{ width: 110 }}>Estado</th>
              <th>Mensaje</th>
              {compact ? null : <th style={{ width: 70 }} />}
            </tr>
          </thead>
          <tbody>
            {validation.checks.map((check) => (
              <Fragment key={check.key}>
                <tr data-testid={`check-${check.key}`} data-status={check.status}>
                  <td>{check.label}</td>
                  <td><Badge status={check.status}>{STATUS_TEXT[check.status]}</Badge></td>
                  <td>
                    {check.message}
                    <div className="formula">{check.formula}</div>
                  </td>
                  {compact ? null : (
                    <td>
                      <button
                        className="ghost small"
                        onClick={() => setOpen(open === check.key ? null : check.key)}
                      >
                        {open === check.key ? 'Ocultar' : 'Detalle'}
                      </button>
                    </td>
                  )}
                </tr>
                {open === check.key ? (
                  <tr>
                    <td colSpan={4}>
                      <pre className="formula" style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                        {JSON.stringify(check.detail, null, 2)}
                      </pre>
                    </td>
                  </tr>
                ) : null}
              </Fragment>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

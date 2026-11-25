-- Confirmacion del usuario: reservas legales pertenece a capital y se
-- presenta en el balance cuando hay un saldo registrado. No genera flujo
-- ni se calcula automaticamente. Solo actualiza el mapeo de esta cuenta.
INSERT INTO audit_log (entity, entity_id, action, field, old_value, new_value, context)
SELECT 'accounts', id::text, 'editar', 'mapeo_financiero',
       json_build_object('report_bucket', report_bucket,
                         'cashflow_bucket', cashflow_bucket,
                         'mapping_confirmed', mapping_confirmed,
                         'needs_review', needs_review)::text,
       '{"report_bucket":"patrimonio","cashflow_bucket":"sin_flujo","mapping_confirmed":true,"needs_review":false}',
       'Confirmacion del usuario: reservas legales en capital del balance general con saldo registrado.'
FROM accounts
WHERE code = '3.3' AND origin = 'excel_original';

UPDATE accounts
SET report_bucket = 'patrimonio',
    cashflow_bucket = 'sin_flujo',
    mapping_confirmed = TRUE,
    needs_review = FALSE,
    note = 'Capital (patrimonio): se presenta en el balance general cuando hay saldo registrado. Sin flujo de efectivo ni calculo automatico de reserva.',
    updated_at = now()
WHERE code = '3.3' AND origin = 'excel_original';

-- 002_catalogo_v3.sql - recodificacion del catalogo (mapeo v3).
--
-- Agrega el soporte explicito de cuentas generales (nodos mixtos): una cuenta
-- que admite saldo directo y, al mismo tiempo, conserva subcuentas. Hasta la
-- version 001 el catalogo solo distinguia grupo / imputable, de modo que una
-- cuenta con subcuentas no podia recibir saldos.
--
-- No borra ni reescribe datos: el traslado de los saldos de Altamira a los
-- codigos nuevos lo ejecuta app/recode.py por identidad de cuenta (campo
-- case_number), dentro de la misma transaccion de arranque.

-- Un agrupador puro tiene allows_children = TRUE e is_group = TRUE.
-- Una cuenta general tiene allows_children = TRUE e is_group = FALSE.
-- Una cuenta especifica tiene allows_children = FALSE e is_group = FALSE.
ALTER TABLE accounts
    ADD COLUMN IF NOT EXISTS allows_children BOOLEAN NOT NULL DEFAULT FALSE;

-- Alcance del saldo directo de una cuenta general:
--   propio                el saldo propio no incluye el de las subcuentas
--   incluye_subcuentas    el saldo propio ya contiene a las subcuentas, que
--                         por lo tanto no se vuelven a sumar
--   indeterminado         no se puede determinar: se avisa y se pide aclaracion
ALTER TABLE accounts
    ADD COLUMN IF NOT EXISTS balance_scope TEXT;

-- Cuentas cuyo tratamiento financiero requiere informacion adicional.
ALTER TABLE accounts
    ADD COLUMN IF NOT EXISTS needs_review BOOLEAN NOT NULL DEFAULT FALSE;

-- Nota de mapeo del catalogo de referencia (motivo de la revision pendiente).
ALTER TABLE accounts
    ADD COLUMN IF NOT EXISTS note TEXT;

-- Codificacion anterior de la cuenta del caso Altamira, para trazabilidad.
ALTER TABLE accounts
    ADD COLUMN IF NOT EXISTS previous_code TEXT;

ALTER TABLE accounts
    DROP CONSTRAINT IF EXISTS accounts_balance_scope_valid;
ALTER TABLE accounts
    ADD CONSTRAINT accounts_balance_scope_valid CHECK (
        balance_scope IS NULL
        OR balance_scope IN ('propio', 'incluye_subcuentas', 'indeterminado'));

-- Un agrupador puro siempre admite subcuentas.
UPDATE accounts SET allows_children = TRUE WHERE is_group AND NOT allows_children;

-- Clave de ordenamiento numerico y jerarquico: '6.10' va despues de '6.5', que
-- el orden alfabetico del texto invierte. Cada segmento se rellena a 4 digitos.
CREATE OR REPLACE FUNCTION account_sort_key(code TEXT) RETURNS TEXT AS $$
    SELECT string_agg(lpad(part, 4, '0'), '.')
      FROM unnest(string_to_array(code, '.')) AS part;
$$ LANGUAGE sql IMMUTABLE STRICT;

DROP INDEX IF EXISTS accounts_sort_idx;
CREATE INDEX accounts_sort_idx ON accounts (account_sort_key(code));

CREATE INDEX IF NOT EXISTS accounts_case_idx ON accounts (case_number);

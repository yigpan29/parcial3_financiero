-- 001_init.sql - esquema inicial del sistema financiero Altamira.
-- Importes en NUMERIC(18,2); razones y fracciones con precision superior.

CREATE TABLE IF NOT EXISTS schema_migrations (
    version     TEXT PRIMARY KEY,
    applied_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------- catalogo
CREATE TABLE accounts (
    id                SERIAL PRIMARY KEY,
    code              TEXT NOT NULL UNIQUE,
    name              TEXT NOT NULL,
    alias             TEXT,
    parent_id         INTEGER REFERENCES accounts (id) ON DELETE RESTRICT,
    is_group          BOOLEAN NOT NULL DEFAULT FALSE,
    nature            TEXT NOT NULL CHECK (nature IN ('deudora', 'acreedora')),
    is_contra         BOOLEAN NOT NULL DEFAULT FALSE,
    report_bucket     TEXT,
    cashflow_bucket   TEXT,
    active            BOOLEAN NOT NULL DEFAULT TRUE,
    mapping_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    origin            TEXT NOT NULL DEFAULT 'personalizada'
                      CHECK (origin IN ('excel_original', 'extension_altamira', 'personalizada')),
    source_code       TEXT,
    source_sheet      TEXT,
    source_row        INTEGER,
    case_number       INTEGER,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT accounts_code_format CHECK (code ~ '^[1-6](\.[0-9]{1,2})*$'),
    CONSTRAINT accounts_no_self_parent CHECK (parent_id IS NULL OR parent_id <> id)
);

CREATE INDEX accounts_parent_idx ON accounts (parent_id);

CREATE TABLE account_tags (
    account_id INTEGER NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    tag        TEXT NOT NULL,
    PRIMARY KEY (account_id, tag)
);

-- ---------------------------------------------------------------- escenarios
CREATE TABLE scenarios (
    id         SERIAL PRIMARY KEY,
    name       TEXT NOT NULL UNIQUE,
    source_id  INTEGER REFERENCES scenarios (id) ON DELETE SET NULL,
    is_base    BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX scenarios_single_base_idx ON scenarios (is_base) WHERE is_base;

CREATE TABLE periods (
    id                     SERIAL PRIMARY KEY,
    scenario_id            INTEGER NOT NULL REFERENCES scenarios (id) ON DELETE CASCADE,
    year                   INTEGER NOT NULL,
    input_type             TEXT NOT NULL CHECK (input_type IN
                           ('balanza_precierre', 'estados_cerrados', 'balance_cerrado')),
    label                  TEXT NOT NULL DEFAULT '',
    tax_rate               NUMERIC(9, 6) NOT NULL DEFAULT 0.25,
    shares                 BIGINT NOT NULL DEFAULT 0,
    par_value              NUMERIC(18, 2),
    commercial_days         INTEGER NOT NULL DEFAULT 360,
    credit_sales_fraction  NUMERIC(9, 6) NOT NULL DEFAULT 1,
    dividends_declared     NUMERIC(18, 2),
    market_price           NUMERIC(18, 2),
    no_asset_disposals     BOOLEAN NOT NULL DEFAULT FALSE,
    validated              BOOLEAN NOT NULL DEFAULT FALSE,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (scenario_id, year)
);

CREATE TABLE balances (
    id         SERIAL PRIMARY KEY,
    period_id  INTEGER NOT NULL REFERENCES periods (id) ON DELETE CASCADE,
    account_id INTEGER NOT NULL REFERENCES accounts (id) ON DELETE RESTRICT,
    debit      NUMERIC(18, 2) NOT NULL DEFAULT 0 CHECK (debit >= 0),
    credit     NUMERIC(18, 2) NOT NULL DEFAULT 0 CHECK (credit >= 0),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (period_id, account_id)
);

CREATE INDEX balances_period_idx ON balances (period_id);

CREATE TABLE products_sales (
    id         SERIAL PRIMARY KEY,
    period_id  INTEGER NOT NULL REFERENCES periods (id) ON DELETE CASCADE,
    product    TEXT NOT NULL,
    quantity   NUMERIC(18, 4) NOT NULL DEFAULT 0,
    unit_price NUMERIC(18, 4) NOT NULL DEFAULT 0,
    UNIQUE (period_id, product)
);

CREATE TABLE industry_benchmarks (
    id        SERIAL PRIMARY KEY,
    period_id INTEGER NOT NULL REFERENCES periods (id) ON DELETE CASCADE,
    ratio_key TEXT NOT NULL,
    value     NUMERIC(18, 6) NOT NULL,
    unit      TEXT NOT NULL DEFAULT 'veces',
    UNIQUE (period_id, ratio_key)
);

CREATE TABLE cashflow_movements (
    id            SERIAL PRIMARY KEY,
    period_id     INTEGER NOT NULL REFERENCES periods (id) ON DELETE CASCADE,
    account_id    INTEGER NOT NULL REFERENCES accounts (id) ON DELETE RESTRICT,
    section       TEXT NOT NULL CHECK (section IN ('operacion', 'inversion', 'financiamiento')),
    movement_type TEXT NOT NULL,
    amount        NUMERIC(18, 2) NOT NULL,
    non_cash      BOOLEAN NOT NULL DEFAULT FALSE,
    note          TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX cashflow_movements_period_idx ON cashflow_movements (period_id);

-- ---------------------------------------------------------------- auditoria
CREATE TABLE audit_log (
    id         SERIAL PRIMARY KEY,
    entity     TEXT NOT NULL,
    entity_id  TEXT,
    action     TEXT NOT NULL,
    field      TEXT,
    old_value  TEXT,
    new_value  TEXT,
    context    TEXT,
    at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX audit_log_entity_idx ON audit_log (entity, entity_id);
CREATE INDEX audit_log_at_idx ON audit_log (at DESC);

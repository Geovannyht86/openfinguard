-- Example schema for `openfinguard audit --postgres examples/postgres/mapping.toml`.
-- Synthetic data only. Load with: psql "$OPENFINGUARD_DSN_ADMIN" -f examples/postgres/schema.sql
CREATE SCHEMA IF NOT EXISTS ofg_example;
SET search_path = ofg_example;

CREATE TABLE IF NOT EXISTS chart_of_accounts (account_code text PRIMARY KEY, account_type text NOT NULL);
CREATE TABLE IF NOT EXISTS journal_entries (entry_id text PRIMARY KEY, booked_on date NOT NULL, reverses_entry text);
CREATE TABLE IF NOT EXISTS journal_lines (
    line_id bigint PRIMARY KEY,
    entry_id text NOT NULL,
    account_code text NOT NULL,
    currency char(3) NOT NULL,
    debit numeric(20, 2) NOT NULL DEFAULT 0,
    credit numeric(20, 2) NOT NULL DEFAULT 0
);

TRUNCATE chart_of_accounts, journal_entries, journal_lines;
INSERT INTO chart_of_accounts VALUES ('1000', 'asset'), ('3000', 'equity'), ('4000', 'income');
INSERT INTO journal_entries VALUES ('E1', '2026-03-01', NULL), ('E2', '2026-03-02', NULL), ('E3', '2026-03-03', 'E2');
INSERT INTO journal_lines VALUES
    (1, 'E1', '1000', 'USD', 500.00, 0), (2, 'E1', '3000', 'USD', 0, 500.00),
    (3, 'E2', '1000', 'USD', 80.00, 0),  (4, 'E2', '4000', 'USD', 0, 80.00),
    -- Defect: the reversal of E2 only reverses 70.00 of 80.00.
    (5, 'E3', '4000', 'USD', 70.00, 0),  (6, 'E3', '1000', 'USD', 0, 70.00);

-- A role that can only read. OpenFinGuard additionally forces its own session to read-only.
DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ofg_auditor') THEN
        CREATE ROLE ofg_auditor LOGIN;  -- set a password with \password ofg_auditor
    END IF;
END $$;
GRANT USAGE ON SCHEMA ofg_example TO ofg_auditor;
GRANT SELECT ON ALL TABLES IN SCHEMA ofg_example TO ofg_auditor;

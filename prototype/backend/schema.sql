-- MFI Engine schema: 12 normalized 3NF/BCNF tables + idempotency cache.
-- All monetary values are stored as REAL rounded to two decimals by the engine.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS tbl_groups (
    group_id        TEXT PRIMARY KEY,
    group_name      TEXT NOT NULL,
    village         TEXT,
    commune         TEXT,
    district        TEXT,
    province        TEXT NOT NULL,
    min_quorum      INTEGER NOT NULL DEFAULT 3
                    CHECK (min_quorum >= 3 AND min_quorum <= 50),
    formed_date     TEXT,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tbl_borrowers (
    borrower_id            TEXT PRIMARY KEY,
    full_name              TEXT NOT NULL,
    national_id            TEXT UNIQUE,
    phone                  TEXT,
    gender                 TEXT CHECK (gender IS NULL OR gender IN ('female', 'male', 'other')),
    village                TEXT,
    district               TEXT,
    province               TEXT NOT NULL,
    monthly_income         REAL NOT NULL CHECK (monthly_income >= 0),
    existing_monthly_debt  REAL NOT NULL DEFAULT 0 CHECK (existing_monthly_debt >= 0),
    kyc_status             TEXT NOT NULL DEFAULT 'pending'
                           CHECK (kyc_status IN ('pending', 'verified', 'rejected')),
    group_id               TEXT REFERENCES tbl_groups(group_id)
                           ON UPDATE CASCADE ON DELETE SET NULL,
    photo_sha256           TEXT CHECK (photo_sha256 IS NULL OR length(photo_sha256) = 64),
    created_at             TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tbl_group_guarantees (
    guarantee_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id            TEXT NOT NULL REFERENCES tbl_groups(group_id) ON DELETE CASCADE,
    borrower_id         TEXT NOT NULL REFERENCES tbl_borrowers(borrower_id) ON DELETE CASCADE,
    guarantee_share_pct REAL NOT NULL CHECK (guarantee_share_pct > 0 AND guarantee_share_pct <= 100),
    consent_signature   TEXT NOT NULL,
    joined_at           TEXT NOT NULL,
    UNIQUE (group_id, borrower_id)
);

CREATE TABLE IF NOT EXISTS tbl_loan_strategies (
    strategy_id            TEXT PRIMARY KEY,
    strategy_name          TEXT NOT NULL,
    strategy_type          TEXT NOT NULL
                           CHECK (strategy_type IN ('standard_dti', 'group_guarantee_dti', 'seasonal_cash_flow_dti')),
    rule_version           TEXT NOT NULL,
    dti_threshold          REAL NOT NULL CHECK (dti_threshold > 0 AND dti_threshold <= 100),
    committee_threshold    REAL NOT NULL CHECK (committee_threshold >= dti_threshold AND committee_threshold <= 100),
    interest_rate          REAL NOT NULL CHECK (interest_rate >= 0),
    default_tenor_months   INTEGER NOT NULL CHECK (default_tenor_months > 0),
    repayment_type         TEXT NOT NULL CHECK (repayment_type IN ('flat', 'declining', 'seasonal')),
    group_guarantee_weight REAL NOT NULL DEFAULT 0 CHECK (group_guarantee_weight >= 0 AND group_guarantee_weight <= 1),
    seasonal_weight        REAL NOT NULL DEFAULT 0 CHECK (seasonal_weight >= 0 AND seasonal_weight <= 1),
    is_active              INTEGER NOT NULL DEFAULT 0 CHECK (is_active IN (0, 1)),
    description            TEXT,
    created_by             TEXT,
    created_at             TEXT NOT NULL,
    updated_at             TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_one_active_strategy
    ON tbl_loan_strategies(is_active) WHERE is_active = 1;

CREATE TABLE IF NOT EXISTS tbl_loans (
    loan_id              TEXT PRIMARY KEY,
    borrower_id          TEXT NOT NULL REFERENCES tbl_borrowers(borrower_id),
    group_id             TEXT REFERENCES tbl_groups(group_id),
    strategy_id          TEXT NOT NULL REFERENCES tbl_loan_strategies(strategy_id),
    principal_amount     REAL NOT NULL CHECK (principal_amount > 0),
    annual_interest_rate REAL NOT NULL CHECK (annual_interest_rate >= 0),
    term_months          INTEGER NOT NULL CHECK (term_months > 0),
    repayment_type       TEXT NOT NULL CHECK (repayment_type IN ('flat', 'declining', 'seasonal')),
    purpose              TEXT,
    status               TEXT NOT NULL DEFAULT 'draft'
                         CHECK (status IN ('draft', 'synced', 'scored', 'pending', 'approved',
                                           'rejected', 'active', 'closed', 'defaulted')),
    idempotency_key      TEXT UNIQUE,
    maker_id             TEXT,
    created_by           TEXT,
    created_at           TEXT NOT NULL,
    synced_at            TEXT,
    scored_at            TEXT,
    approved_at          TEXT,
    disbursed_at         TEXT,
    closed_at            TEXT,
    updated_at           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tbl_collateral_assets (
    asset_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id      TEXT NOT NULL REFERENCES tbl_loans(loan_id) ON DELETE CASCADE,
    webp_uri     TEXT NOT NULL,
    sha256_hash  TEXT NOT NULL CHECK (length(sha256_hash) = 64),
    size_bytes   INTEGER CHECK (size_bytes IS NULL OR (size_bytes > 0 AND size_bytes <= 512000)),
    verified     INTEGER NOT NULL DEFAULT 1 CHECK (verified IN (0, 1)),
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tbl_credit_scores (
    score_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id        TEXT NOT NULL REFERENCES tbl_loans(loan_id) ON DELETE CASCADE,
    strategy_id    TEXT NOT NULL REFERENCES tbl_loan_strategies(strategy_id),
    dti_ratio      REAL NOT NULL CHECK (dti_ratio >= 0),
    verdict        TEXT NOT NULL CHECK (verdict IN ('AUTO_APPROVE', 'COMMITTEE_REVIEW', 'DECLINE')),
    rule_version   TEXT NOT NULL,
    breakdown_json TEXT NOT NULL,
    scored_by      TEXT,
    created_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tbl_approval_logs (
    log_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id      TEXT NOT NULL REFERENCES tbl_loans(loan_id) ON DELETE CASCADE,
    maker_id     TEXT NOT NULL,
    checker_id   TEXT NOT NULL,
    maker_role   TEXT,
    checker_role TEXT,
    decision     TEXT NOT NULL CHECK (decision IN ('approved', 'rejected')),
    comments     TEXT,
    ed25519_sig  TEXT NOT NULL CHECK (length(ed25519_sig) > 0),
    created_at   TEXT NOT NULL,
    CHECK (maker_id <> checker_id)
);

CREATE TABLE IF NOT EXISTS tbl_amortization_schedules (
    schedule_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    installment_id      TEXT NOT NULL UNIQUE,
    loan_id             TEXT NOT NULL REFERENCES tbl_loans(loan_id) ON DELETE CASCADE,
    installment_no      INTEGER NOT NULL CHECK (installment_no > 0),
    due_date            TEXT NOT NULL,
    opening_balance     REAL NOT NULL CHECK (opening_balance >= 0),
    installment_amount  REAL NOT NULL CHECK (installment_amount > 0),
    principal_component REAL NOT NULL CHECK (principal_component >= 0),
    interest_component  REAL NOT NULL CHECK (interest_component >= 0),
    balance_after       REAL NOT NULL CHECK (balance_after >= 0),
    status              TEXT NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'partial', 'paid', 'overdue')),
    paid_amount         REAL NOT NULL DEFAULT 0 CHECK (paid_amount >= 0),
    paid_at             TEXT,
    UNIQUE (loan_id, installment_no)
);

CREATE TABLE IF NOT EXISTS tbl_recon_batches (
    batch_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_ref         TEXT NOT NULL UNIQUE,
    status            TEXT NOT NULL CHECK (status IN ('pending', 'matched', 'discrepancy')),
    total_collected   REAL NOT NULL DEFAULT 0 CHECK (total_collected >= 0),
    matched_count     INTEGER NOT NULL DEFAULT 0 CHECK (matched_count >= 0),
    discrepancy_count INTEGER NOT NULL DEFAULT 0 CHECK (discrepancy_count >= 0),
    notes             TEXT,
    created_at        TEXT NOT NULL,
    updated_at        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tbl_repayments (
    repayment_id        TEXT PRIMARY KEY,
    loan_id             TEXT NOT NULL REFERENCES tbl_loans(loan_id),
    schedule_id         INTEGER NOT NULL REFERENCES tbl_amortization_schedules(schedule_id),
    installment_id      TEXT,
    amount              REAL NOT NULL CHECK (amount > 0),
    idempotency_key     TEXT NOT NULL UNIQUE,
    capture_timestamp   TEXT NOT NULL,
    received_at         TEXT NOT NULL,
    channel             TEXT,
    captured_by         TEXT,
    signature           TEXT,
    status              TEXT NOT NULL CHECK (status IN ('matched', 'partial', 'discrepancy')),
    discrepancy_reason  TEXT,
    recon_batch_id      INTEGER REFERENCES tbl_recon_batches(batch_id),
    remaining_principal REAL NOT NULL DEFAULT 0 CHECK (remaining_principal >= 0),
    created_at          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tbl_audit_logs (
    audit_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type  TEXT NOT NULL,
    entity_type TEXT,
    entity_id   TEXT,
    actor_id    TEXT NOT NULL,
    actor_role  TEXT NOT NULL,
    payload     TEXT NOT NULL,
    prev_hash   TEXT NOT NULL CHECK (length(prev_hash) = 64),
    event_hash  TEXT NOT NULL UNIQUE CHECK (length(event_hash) = 64),
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tbl_sync_idempotency (
    idempotency_key TEXT PRIMARY KEY,
    scope           TEXT NOT NULL DEFAULT 'sync_batch',
    payload_hash    TEXT NOT NULL,
    response_json   TEXT NOT NULL,
    processed_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tbl_loan_workflow (
    loan_id         TEXT PRIMARY KEY REFERENCES tbl_loans(loan_id) ON DELETE CASCADE,
    current_step    INTEGER NOT NULL DEFAULT 1 CHECK (current_step >= 1 AND current_step <= 12),
    completed_step  INTEGER NOT NULL DEFAULT 0 CHECK (completed_step >= 0 AND completed_step <= 12),
    maker_id        TEXT NOT NULL,
    checker_id      TEXT,
    outcome         TEXT NOT NULL DEFAULT 'in_progress'
                    CHECK (outcome IN ('in_progress', 'rejected', 'closed_released', 'recovered_enforced')),
    stage_data_json TEXT NOT NULL DEFAULT '{}',
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_borrowers_group ON tbl_borrowers(group_id);
CREATE INDEX IF NOT EXISTS idx_guarantees_group ON tbl_group_guarantees(group_id);
CREATE INDEX IF NOT EXISTS idx_loans_borrower ON tbl_loans(borrower_id);
CREATE INDEX IF NOT EXISTS idx_loans_status ON tbl_loans(status);
CREATE INDEX IF NOT EXISTS idx_scores_loan ON tbl_credit_scores(loan_id);
CREATE INDEX IF NOT EXISTS idx_approvals_loan ON tbl_approval_logs(loan_id);
CREATE INDEX IF NOT EXISTS idx_schedules_loan ON tbl_amortization_schedules(loan_id);
CREATE INDEX IF NOT EXISTS idx_repayments_loan ON tbl_repayments(loan_id);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON tbl_audit_logs(entity_type, entity_id);

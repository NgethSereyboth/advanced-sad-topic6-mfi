# Phase 2: Extended Use Cases, UML Modeling & 3NF/BCNF Data Architecture (Ch. 5–7)

> **Deliverables Covered:** `D5` (Extended Use Cases `UC-01`..`UC-04`), `D6` (UML Class Diagram & `ScoringStrategy`), `D7` (Behavioral UML: `SD-01`, `AD-01`, `SM-01`), `D8` (12-Table 3NF/BCNF ERD & Data Dictionary)  
> **Primary Owners:** `M3` (UML & Behavioral Modeler — `D5`–`D7`) & `M4` (Data & API Integration Engineer — `D8`)

---

## Deliverable D5: Extended Use Case Specifications (`UC-01`–`UC-04`, Ch. 5)

### UC-01: Offline Field Origination, Group Guarantee Linking & Idempotent Sync

| Field | Specification |
| :--- | :--- |
| **Use Case ID / Name** | `UC-01`: Offline Field Origination, Group Guarantee Linking & Idempotent Sync |
| **Primary Actor** | Field Credit Officer (`FCO`) |
| **Secondary Actors** | Rural Borrower, Solidarity Group Members, Sync Engine |
| **Preconditions** | FCO is authenticated on the offline-first client with a valid Ed25519 device key; local strategy ruleset is cached. |
| **Main Success Scenario** | 1. FCO enters borrower KYC (name, national ID, monthly income, existing debt) and selects a Solidarity Group.<br>2. System verifies group quorum (`active_members >= min_quorum`) and records joint-and-several guarantee consent.<br>3. FCO captures collateral photo; client compresses image to WebP (`<= 500 KB`) and computes SHA-256 digest.<br>4. Client computes provisional Edge DTI Pre-Qualification and appends an `OutboxCommand` with a UUID `Idempotency-Key` and Ed25519 signature.<br>5. When 3G/4G connectivity returns, client calls `POST /api/v1/mfi/sync/events`.<br>6. Server validates `Idempotency-Key`, persists borrower/collateral/loan draft, appends to `tbl_audit_logs`, and returns `200 OK` with sync receipt. |
| **Alternate / Exception Flows** | **A1 (Duplicate Sync / Network Drop):** Client retries the exact same batch; server detects existing `Idempotency-Key` and returns the cached receipt with `0` duplicate rows.<br>**E1 (Insufficient Group Quorum):** If `active_members < min_quorum`, application is blocked from submission (`422 Unprocessable Entity`). |
| **Postconditions** | Loan application is persisted in `SYNCED_PENDING_SCORE` state; collateral hash is anchored in `tbl_collateral_assets`. |
| **RTM Trace** | `FR-01`, `FR-02`, `NFR-01`, `NFR-02`, `NFR-03` -> `TC-01`, `TC-02` |

### UC-02: Configurable Strategy/Rules DTI Credit Scoring & Maker-Checker Approval

| Field | Specification |
| :--- | :--- |
| **Use Case ID / Name** | `UC-02`: Configurable Strategy/Rules DTI Credit Scoring & Maker-Checker Approval |
| **Primary Actor** | Branch Underwriter / Risk & Credit Committee |
| **Secondary Actors** | Scoring Engine, Central Bank Audit Logger |
| **Preconditions** | Loan is in `SYNCED_PENDING_SCORE` state; an active `ScoringStrategy` is configured in `tbl_loan_strategies`. |
| **Main Success Scenario** | 1. Underwriter (or automated post-sync trigger) invokes `POST /api/v1/mfi/underwriting/score`.<br>2. Engine resolves the active `ScoringStrategy` (`StandardDTI`, `GroupGuaranteeDTI`, or `SeasonalCashFlowDTI`), calculates authoritative DTI%, and persists `tbl_credit_scores` with `strategy_version_id`.<br>3. Loan transitions to `SCORED` (or `PENDING_CHECKER` for grey-zone/high-value cases).<br>4. A different authorized user (`checker_id != maker_id`) invokes `POST /api/v1/mfi/underwriting/approve`.<br>5. System verifies RBAC role and SoD constraint, logs approval in `tbl_approval_logs`, appends to `tbl_audit_logs`, and transitions loan to `APPROVED`. |
| **Alternate / Exception Flows** | **A1 (Strategy Hot-Swap):** Risk Committee calls `PUT /api/v1/mfi/strategies/active` to switch active strategy without redeployment.<br>**E1 (SoD Violation):** If `checker_id == maker_id`, server rejects with `HTTP 403 Forbidden` and logs the attempted violation. |
| **Postconditions** | Loan is `APPROVED` with immutable rule-version and Maker-Checker provenance. |
| **RTM Trace** | `FR-03`, `FR-04`, `FR-08`, `NFR-05` -> `TC-03`, `TC-04` |

### UC-03: Loan Disbursement & Dynamic Amortization Schedule Generation

| Field | Specification |
| :--- | :--- |
| **Use Case ID / Name** | `UC-03`: Loan Disbursement & Dynamic Amortization Schedule Generation |
| **Primary Actor** | Finance / Treasury Team |
| **Preconditions** | Loan status is `APPROVED`; valid `Idempotency-Key` supplied. |
| **Main Success Scenario** | 1. Finance/Treasury invokes `POST /api/v1/mfi/loans/{id}/disburse` with disbursement channel and schedule type (`flat`, `declining`, or `seasonal`).<br>2. `AmortizationScheduleFactory` instantiates the requested calculator and generates installment rows in `tbl_amortization_schedules`.<br>3. Loan transitions to `DISBURSED` (then `REPAYING`) and an audit event is appended to `tbl_audit_logs`. |
| **Alternate / Exception Flows** | **E1 (Unapproved Loan):** Attempting to disburse a loan not in `APPROVED` state returns `HTTP 409 Conflict`. |
| **Postconditions** | Dynamic installment schedule is persisted and linked to borrower and group guarantee records. |
| **RTM Trace** | `FR-05` -> `TC-05` |

### UC-04: Offline Field Repayment Capture, Automated Reconciliation & Audit Export

| Field | Specification |
| :--- | :--- |
| **Use Case ID / Name** | `UC-04`: Offline Field Repayment Capture, Automated Reconciliation & Audit Export |
| **Primary Actor** | Field Credit Officer (capture), Finance/Treasury (recon), Central Bank Auditor (export) |
| **Preconditions** | Loan is in `DISBURSED` or `REPAYING` state with active installments in `tbl_amortization_schedules`. |
| **Main Success Scenario** | 1. FCO captures cash/mobile repayment offline via `POST /api/v1/mfi/repayments/capture` (queued in outbox if offline) with Ed25519 receipt signature.<br>2. Upon sync, Finance/Treasury runs `POST /api/v1/mfi/repayments/reconcile`.<br>3. Reconciliation Engine matches each synced repayment against the earliest unpaid installment, updates `remaining_balance` and installment `status`, and records `tbl_recon_batches` (`Matched` or `Discrepancy`).<br>4. Central Bank Auditor calls `GET /api/v1/mfi/audit/verify` and `GET /api/v1/mfi/audit/export` to validate the SHA-256 hash chain and download regulatory logs. |
| **Alternate / Exception Flows** | **A1 (Partial / Overpayment Discrepancy):** Amount mismatch flags the batch item as `Discrepancy` for Finance review.<br>**E1 (Tampered Audit Row):** `verify` detects hash mismatch and returns `valid: false` with the exact corrupted `audit_id`. |
| **Postconditions** | Balances are reconciled automatically; audit trail integrity is cryptographically verified. |
| **RTM Trace** | `FR-06`, `FR-07`, `NFR-06` -> `TC-06`, `TC-07` |

---

## Deliverable D6: UML Class Diagram & `ScoringStrategy` Hierarchy (Ch. 6)

```mermaid
classDiagram
    class Borrower {
        +UUID borrower_id
        +String full_name
        +String national_id
        +Decimal monthly_income
        +Decimal monthly_debt
        +String village_code
        +registerKYC()
    }

    class SolidarityGroup {
        +UUID group_id
        +String group_name
        +Int min_quorum
        +checkQuorum() Boolean
    }

    class GroupGuarantee {
        +UUID guarantee_id
        +String consent_hash
        +Boolean active
        +attestConsent()
    }

    class CollateralAsset {
        +UUID asset_id
        +String asset_type
        +Decimal valuation
        +String webp_uri
        +String sha256_hash
        +verifyIntegrity() Boolean
    }

    class LoanApplication {
        +UUID loan_id
        +Decimal principal
        +Int term_months
        +Decimal interest_rate
        +String amortization_type
        +String status
        +UUID maker_id
        +UUID checker_id
        +score(ScoringStrategy) CreditScore
        +approve(UUID checker_id)
        +disburse()
    }

    class ScoringStrategy {
        <<interface>>
        +String strategy_id
        +String version
        +calculateDTI(Borrower, LoanApplication, SolidarityGroup) CreditScore
    }

    class StandardDTIStrategy {
        +Decimal max_dti_pct = 40.0
        +calculateDTI() CreditScore
    }

    class GroupGuaranteeDTIStrategy {
        +Decimal max_dti_pct = 45.0
        +Decimal group_bonus_pct = 5.0
        +calculateDTI() CreditScore
    }

    class SeasonalCashFlowDTIStrategy {
        +Decimal harvest_multiplier = 1.25
        +calculateDTI() CreditScore
    }

    class CreditScore {
        +UUID score_id
        +String strategy_version
        +Decimal computed_dti
        +String decision_band
    }

    class AmortizationInstallment {
        +UUID installment_id
        +Int installment_no
        +Date due_date
        +Decimal principal_due
        +Decimal interest_due
        +Decimal remaining_balance
        +String status
    }

    class Repayment {
        +UUID repayment_id
        +Decimal amount
        +String receipt_signature
        +String recon_status
    }

    class AuditLogEntry {
        +Int audit_id
        +String prev_hash
        +String row_hash
        +String event_type
        +String payload_json
    }

    Borrower "1" --> "0..*" LoanApplication : applies
    Borrower "1" --> "0..*" GroupGuarantee : signs
    SolidarityGroup "1" *-- "1..*" GroupGuarantee : requires
    LoanApplication "1" *-- "0..*" CollateralAsset : secured_by
    LoanApplication "1" --> "1" ScoringStrategy : uses
    ScoringStrategy <|.. StandardDTIStrategy
    ScoringStrategy <|.. GroupGuaranteeDTIStrategy
    ScoringStrategy <|.. SeasonalCashFlowDTIStrategy
    LoanApplication "1" o-- "1..*" CreditScore : produces
    LoanApplication "1" *-- "1..*" AmortizationInstallment : schedules
    LoanApplication "1" --> "0..*" Repayment : receives
    LoanApplication ..> AuditLogEntry : emits
```

---

## Deliverable D7: Behavioral UML Suite — `SD-01`, `AD-01`, `SM-01` (Ch. 6)

### 7.1 Sequence Diagram `SD-01`: Offline Event-Log Sync & Idempotent Replay

```mermaid
sequenceDiagram
    autonumber
    actor FCO as Field Credit Officer
    participant Edge as Offline Client (Outbox)
    participant API as FastAPI Sync Endpoint
    participant Strat as ScoringStrategy
    participant DB as 3NF Database
    participant Audit as AuditLog (SHA-256)

    FCO->>Edge: Capture KYC, Group Consent, WebP Photo (<=500KB)
    Edge->>Edge: Compute SHA-256 + Sign (Ed25519) + Queue UUID Key
    Note over Edge: Connectivity Restored (3G/4G)
    Edge->>API: POST /api/v1/mfi/sync/events (Idempotency-Key)
    API->>DB: Check Idempotency-Key in sync ledger
    alt Key Already Processed (Replay)
        DB-->>API: Cached Sync Receipt
        API-->>Edge: 200 OK (status: "idempotent_replay", 0 duplicates)
    else New Event Batch
        API->>DB: Persist Borrower, GroupGuarantee, Collateral URI+Hash
        API->>Strat: Evaluate Authoritative DTI (pinned version)
        Strat-->>API: CreditScore (decision_band)
        API->>DB: Save CreditScore & Loan (SYNCED_PENDING_SCORE / SCORED)
        API->>Audit: Append hash-chained row (SHA256(prev_hash || payload))
        API-->>Edge: 201 Created (Sync Receipt)
    end
```

### 7.2 Activity Diagram `AD-01`: Repayment Capture & Automated Reconciliation

```mermaid
flowchart TD
    Start(["Start: Borrower Pays Installment"]) --> Capture["FCO Captures Repayment + Ed25519 Receipt"]
    Capture --> OnlineCheck{"Online?"}
    OnlineCheck -->|"No"| Queue["Store in Encrypted Local Outbox"]
    Queue -->|"3G Restored"| Sync["Sync to POST /api/v1/mfi/repayments/capture"]
    OnlineCheck -->|"Yes"| Sync
    Sync --> Recon["Finance Runs Auto-Reconcile Batch"]
    Recon --> MatchCheck{"Amount Matches\nDue Installment?"}
    MatchCheck -->|"Yes"| Matched["Mark Installment PAID,\nDecrement Balance, Batch=Matched"]
    MatchCheck -->|"No"| Discrepancy["Flag Batch=Discrepancy\nfor Treasury Review"]
    Matched --> Audit["Append to Hash-Chained tbl_audit_logs"]
    Discrepancy --> Audit
    Audit --> End(["End"])
```

### 7.3 State-Machine Diagram `SM-01`: `LoanLifecycle` & Maker-Checker Guards

```mermaid
stateDiagram-v2
    [*] --> DRAFT_OFFLINE : FCO captures KYC & WebP collateral offline
    DRAFT_OFFLINE --> SYNCED_PENDING_SCORE : Idempotent sync [group_quorum >= min_quorum]
    SYNCED_PENDING_SCORE --> SCORED : ScoringStrategy calculates authoritative DTI
    SCORED --> APPROVED : Auto-approve [dti <= auto_limit && principal <= auto_cap]
    SCORED --> PENDING_CHECKER : Escalate [grey_zone || high_value]
    PENDING_CHECKER --> APPROVED : Checker approves [maker_id != checker_id]
    PENDING_CHECKER --> DECLINED : Checker declines [reason logged]
    APPROVED --> DISBURSED : Finance disburses + generates AmortizationSchedule
    DISBURSED --> REPAYING : First repayment synced
    REPAYING --> CLOSED : Remaining balance == 0
    REPAYING --> DEFAULTED : Days past due > policy_threshold
    DECLINED --> [*]
    CLOSED --> [*]
```

---

## Deliverable D8: 12-Table 3NF/BCNF ERD & Data Dictionary (Ch. 7)

### 8.1 Normalization Rationale (3NF / BCNF)

- **1NF:** All attributes are atomic; repeating collateral items, group members, and installment rows are separated into child tables.
- **2NF:** Composite keys (none needed—all tables use surrogate `UUID` / `INTEGER` primary keys) eliminate partial functional dependencies.
- **3NF / BCNF:** Non-key attributes depend *only* on the table's primary key:
  - Group metadata (`group_name`, `min_quorum`) lives in `tbl_solidarity_groups`, separate from `tbl_group_guarantees` (preventing transitive dependency).
  - Strategy thresholds (`max_dti_pct`, `group_bonus_pct`) live in `tbl_loan_strategies` and are referenced by `strategy_version_id` in `tbl_credit_scores`.
  - Collateral binary photos are stored in object storage; `tbl_collateral_assets` stores only `webp_uri`, `size_bytes`, and `sha256_hash`.

### 8.2 12-Table Entity-Relationship Diagram

```mermaid
erDiagram
    tbl_borrowers ||--o{ tbl_group_guarantees : "signs"
    tbl_solidarity_groups ||--o{ tbl_group_guarantees : "contains"
    tbl_borrowers ||--o{ tbl_loans : "applies_for"
    tbl_solidarity_groups ||--o{ tbl_loans : "guarantees"
    tbl_loans ||--o{ tbl_collateral_assets : "secured_by"
    tbl_loan_strategies ||--o{ tbl_credit_scores : "version_pins"
    tbl_loans ||--o{ tbl_credit_scores : "evaluated_by"
    tbl_loans ||--o{ tbl_approval_logs : "audited_by"
    tbl_loans ||--o{ tbl_amortization_schedules : "generates"
    tbl_loans ||--o{ tbl_repayments : "receives"
    tbl_recon_batches ||--o{ tbl_repayments : "reconciles"
    tbl_loans ||--o{ tbl_audit_logs : "traces_to"
```

### 8.3 12-Table Data Dictionary

| # | Table Name | Primary Key | Key Columns & Foreign Keys | Purpose |
| :---: | :--- | :--- | :--- | :--- |
| **1** | `tbl_borrowers` | `borrower_id` (UUID) | `full_name`, `national_id` (UQ), `monthly_income`, `monthly_debt`, `village_code`, `created_at` | Stores borrower KYC & financial capacity |
| **2** | `tbl_solidarity_groups` | `group_id` (UUID) | `group_name`, `village_code`, `min_quorum`, `formed_at` | Defines solidarity lending groups & quorum rules |
| **3** | `tbl_group_guarantees` | `guarantee_id` (UUID) | `group_id` (FK), `borrower_id` (FK), `consent_hash`, `active`, `signed_at` | Joint-and-several group guarantee attestations |
| **4** | `tbl_collateral_assets` | `asset_id` (UUID) | `loan_id` (FK), `asset_type`, `valuation`, `webp_uri`, `size_bytes`, `sha256_hash`, `geotag` | Collateral metadata + WebP URI & SHA-256 hash |
| **5** | `tbl_loan_strategies` | `strategy_version_id` (TEXT) | `strategy_name`, `max_dti_pct`, `group_bonus_pct`, `is_active`, `updated_at` | Version-pinned `ScoringStrategy` configurations |
| **6** | `tbl_loans` | `loan_id` (UUID) | `borrower_id` (FK), `group_id` (FK), `principal`, `term_months`, `interest_rate`, `amortization_type`, `status`, `maker_id`, `checker_id`, `idempotency_key` (UQ) | Core loan lifecycle, SoD actors & disbursement state |
| **7** | `tbl_credit_scores` | `score_id` (UUID) | `loan_id` (FK), `strategy_version_id` (FK), `edge_prequal_dti`, `computed_dti`, `decision_band`, `scored_at` | Authoritative & edge DTI scoring audit record |
| **8** | `tbl_approval_logs` | `approval_id` (UUID) | `loan_id` (FK), `actor_id`, `actor_role`, `action`, `device_signature`, `reason`, `created_at` | Maker-Checker approval/rejection decisions |
| **9** | `tbl_amortization_schedules` | `installment_id` (UUID) | `loan_id` (FK), `installment_no`, `due_date`, `principal_due`, `interest_due`, `remaining_balance`, `status` | Dynamic `flat`/`declining`/`seasonal` installments |
| **10** | `tbl_repayments` | `repayment_id` (UUID) | `loan_id` (FK), `batch_id` (FK, nullable), `amount`, `receipt_signature`, `idempotency_key` (UQ), `recon_status`, `captured_at` | Offline/online field repayment receipts |
| **11** | `tbl_recon_batches` | `batch_id` (UUID) | `run_by`, `matched_count`, `discrepancy_count`, `total_reconciled`, `status`, `created_at` | Automated repayment reconciliation batch summary |
| **12** | `tbl_audit_logs` | `audit_id` (INT AI) | `event_type`, `actor_id`, `entity_id`, `payload_json`, `prev_hash`, `row_hash`, `created_at` | Append-only SHA-256 hash-chained regulatory ledger |

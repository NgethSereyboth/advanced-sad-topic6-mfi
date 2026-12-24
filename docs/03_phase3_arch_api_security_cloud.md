# Phase 3: System Architecture, GoF Patterns, OpenAPI, Security & Cloud Topology (Ch. 9–13)

> **Deliverables Covered:** `D9` (Architecture & Trade-Offs), `D10` (GoF Design Patterns), `D11` (REST/OpenAPI Contracts), `D12` (STRIDE, RBAC, Deferred SoD & SHA-256 Audit Chain), `D13` (Multi-AZ Cloud Topology)  
> **Primary Owners:** `M5` (Solutions, Security & Cloud Architect — `D9`, `D10`, `D12`, `D13`) & `M4` (Data & API Integration Engineer — `D11`)

---

## Deliverable D9: System Architecture & Architectural Trade-Offs (Ch. 9)

### 9.1 Offline-First Edge-Sync + Modular Backend Architecture

```mermaid
flowchart TB
    subgraph Edge["Field Edge Tier (Offline-First Web / Mobile)"]
        UI["WCAG 2.1 AA UI\n(Tabular Numerals, Role Switcher)"]
        COMP["HTML5 Canvas WebP Compressor\n(<= 500 KB + WebCrypto SHA-256)"]
        LOCAL[("Encrypted Local Outbox\n(IndexedDB / SQLCipher)")]
        EDGESCORER["Edge DTI Pre-Qual\n(Cached Strategy Ruleset)"]
        UI --> COMP --> LOCAL
        UI --> EDGESCORER
    end

    subgraph Core["Central MFI Platform (FastAPI Modular Monolith)"]
        GW["API Gateway / Auth & RBAC Middleware\n(X-User-Role, X-User-Id, X-Device-Signature)"]
        SYNC_SVC["Idempotent Sync Service\n(UUID Idempotency-Key Deduplication)"]
        UW_SVC["Underwriting & Strategy Service\n(Standard / Group / Seasonal)"]
        SOD_SVC["Maker-Checker SoD Guard\n(maker_id != checker_id)"]
        AMORT_SVC["Dynamic Amortization Factory\n(flat / declining / seasonal)"]
        RECON_SVC["Auto-Reconciliation Engine"]
        AUDIT_SVC["SHA-256 Hash-Chain Audit Logger"]
    end

    subgraph Storage["Data & Object Persistence"]
        PG[("3NF/BCNF Relational DB\n(PostgreSQL / SQLite Demo)")]
        OBJ[("Immutable Object Store\n(WebP Collateral Photos)")]
    end

    LOCAL -->|"HTTPS / TLS 1.3\nPOST /sync/events"| GW
    GW --> SYNC_SVC
    SYNC_SVC --> UW_SVC --> SOD_SVC --> AMORT_SVC
    GW --> RECON_SVC
    SYNC_SVC --> AUDIT_SVC
    SOD_SVC --> AUDIT_SVC
    RECON_SVC --> AUDIT_SVC
    UW_SVC --> PG
    AMORT_SVC --> PG
    RECON_SVC --> PG
    AUDIT_SVC --> PG
    SYNC_SVC --> OBJ
```

### 9.2 Key Architectural Trade-Offs

| Decision Area | Chosen Option | Rejected Alternative | Justification |
| :--- | :--- | :--- | :--- |
| **Backend Topology** | **Modular Monolith (FastAPI)** | Distributed Microservices | Fits 8-week delivery, guarantees ACID transactions across `tbl_loans`, `tbl_amortization_schedules`, and `tbl_audit_logs` without 2PC overhead. |
| **Offline Sync Model** | **Append-Only Event Outbox + UUID Idempotency** | Last-Write-Wins (LWW) State Sync | LWW silently drops concurrent edits on flaky 3G; append-only outbox with `Idempotency-Key` guarantees 0 duplicate bookings on 10x–100x retries. |
| **Collateral Media Storage** | **Client WebP (`<= 500 KB`) + Object Store URI + SHA-256 in 3NF** | Base64 BLOBs in `tbl_collateral_assets` | Keeps relational backups fast and 3NF/BCNF pure while preserving cryptographic tamper detection via `sha256_hash`. |
| **Edge Credit Scoring** | **Dual-Tier: Edge Pre-Qual + Authoritative Server Score** | Edge-Only or Server-Only | Gives borrowers instant feedback in offline villages while ensuring Central Bank-compliant, version-pinned authoritative scoring online. |

---

## Deliverable D10: GoF Design Patterns Justification (Ch. 10)

| Pattern | Domain Problem Solved | Concrete Implementation in Topic Card 06 |
| :--- | :--- | :--- |
| **Strategy** | Branches previously applied inconsistent, hardcoded DTI rules. | `ScoringStrategy` interface with `StandardDTIStrategy`, `GroupGuaranteeDTIStrategy`, and `SeasonalCashFlowDTIStrategy`. Hot-swappable via `PUT /api/v1/mfi/strategies/active` with `strategy_version_id` pinned to every `tbl_credit_scores` row. |
| **Factory** | Loan products require distinct repayment schedules (`flat`, `declining`, `seasonal` agricultural grace periods). | `AmortizationScheduleFactory.create(amortization_type)` instantiates the exact schedule calculator at disbursement without coupling `UnderwritingService` to math variants. |
| **Observer** | Every state transition (`LoanApproved`, `Disbursed`, `RepaymentSynced`) must update audit logs and notifications without bloating core handlers. | Domain event publisher notifies `HashChainAuditObserver` and `ReconNotificationObserver`, keeping `tbl_audit_logs` appends decoupled and consistent. |
| **Command-Outbox** | Rural 2G/3G drops mid-request cause lost or duplicated loan applications and repayments. | Client wraps each offline mutation as an immutable `OutboxCommand` (`command_id`, `idempotency_key`, `payload`, `device_signature`) replayed idempotently until acknowledged. |

---

## Deliverable D11: REST / OpenAPI 3.0 Contracts (Ch. 11)

All endpoints are versioned under `/api/v1/mfi` and expect standard security/traceability headers:
- `X-User-Role`: Active RBAC role (`Field Credit Officer`, `Branch Underwriter`, `Risk & Credit Committee`, `Finance / Treasury`, `Central Bank Auditor`)
- `X-User-Id`: Authenticated actor identifier (used for SoD `maker_id != checker_id`)
- `Idempotency-Key`: Client-generated UUID v4 (required on mutating sync/disbursement/repayment endpoints)
- `X-Device-Signature`: Ed25519 signature of canonical payload for offline-originated commands

### Core API Endpoint Catalog

| Method & Path | Purpose | Required Role(s) | Key Request / Response & Status Codes |
| :--- | :--- | :--- | :--- |
| `POST /api/v1/mfi/sync/events` | Idempotent batch sync of offline KYC, group guarantees, collateral URI/hash | `Field Credit Officer` | Req: `{events: [{idempotency_key, borrower, group_id, collateral, loan}]}` -> `201 Created` / `200 OK` (`idempotent_replay`) / `422` (quorum `< min`) |
| `POST /api/v1/mfi/groups/{id}/members` | Link borrower to Solidarity Group & record consent | `Field Credit Officer` | Req: `{borrower_id, consent_hash}` -> `201 Created` (updated quorum count) |
| `PUT /api/v1/mfi/strategies/active` | Hot-swap active `ScoringStrategy` | `Risk & Credit Committee` | Req: `{strategy_id}` (`StandardDTI` \| `GroupGuaranteeDTI` \| `SeasonalCashFlowDTI`) -> `200 OK` / `403` |
| `POST /api/v1/mfi/underwriting/score` | Run authoritative DTI score with pinned rule version | `Branch Underwriter`, `Risk & Credit Committee` | Req: `{loan_id}` -> `200 OK` `{computed_dti, decision_band, strategy_version_id}` |
| `POST /api/v1/mfi/underwriting/approve` | Checker approval/rejection with SoD check | `Branch Underwriter`, `Risk & Credit Committee` | Req: `{loan_id, action, reason}` -> `200 OK` / `403 Forbidden` (if `maker_id == checker_id`) |
| `POST /api/v1/mfi/loans/{id}/disburse` | Disburse approved loan & generate dynamic schedule | `Finance / Treasury` | Req: `{amortization_type}` (`flat` \| `declining` \| `seasonal`) -> `200 OK` (schedule rows) / `409` (not approved) |
| `POST /api/v1/mfi/repayments/capture` | Capture field repayment (offline or online) | `Field Credit Officer`, `Finance / Treasury` | Req: `{loan_id, amount, idempotency_key}` -> `201 Created` / `200 OK` (replay) |
| `POST /api/v1/mfi/repayments/reconcile` | Run Automated Reconciliation Batch | `Finance / Treasury` | Resp: `{batch_id, matched_count, discrepancy_count, items}` -> `200 OK` |
| `GET /api/v1/mfi/audit/verify` | Verify SHA-256 hash-chain integrity across `tbl_audit_logs` | `Central Bank Auditor` | Resp: `{valid: true/false, checked_rows, broken_audit_id}` -> `200 OK` |
| `GET /api/v1/mfi/audit/export` | Export immutable audit ledger (JSON or CSV) | `Central Bank Auditor` | Query: `?format=json\|csv` -> `200 OK` |

---

## Deliverable D12: Security, STRIDE Threat Model, RBAC & Hash-Chained Audit (Ch. 12)

### 12.1 STRIDE Threat Matrix

| STRIDE Category | Concrete MFI Threat | Implemented Mitigation Control |
| :--- | :--- | :--- |
| **Spoofing** | Rogue client impersonates a Field Credit Officer during offline sync | `CTRL-01`: Ed25519 device keypair signing (`X-Device-Signature`) + `X-User-Id` verification. |
| **Tampering** | Altered collateral photo or modified `tbl_audit_logs` / `tbl_repayments` row | `CTRL-02`: Collateral SHA-256 hash in 3NF DB; `tbl_audit_logs` linear SHA-256 hash chain (`prev_hash` -> `row_hash`). |
| **Repudiation** | Officer or Underwriter denies originating or approving a fraudulent loan | `CTRL-03`: Immutable `tbl_approval_logs` + `tbl_audit_logs` recording actor ID, role, signature, and UTC timestamp. |
| **Information Disclosure** | Stolen tablet exposes rural borrower PII and KYC photos | `CTRL-04`: SQLCipher AES-256 at rest on mobile; TLS 1.3 in transit; zero PII in logs. |
| **Denial of Service** | Flaky 3G retry storm or oversized 10MB raw camera uploads | `CTRL-05`: Client-side WebP compression (`<= 500 KB`), rate limiting, and O(1) `Idempotency-Key` short-circuiting. |
| **Elevation of Privilege** | Same user acts as both Maker and Checker to self-approve a loan | `CTRL-06`: Strict RBAC middleware + database/service invariant `maker_id != checker_id` (`HTTP 403`). |

### 12.2 RBAC Matrix (5 Operational Roles)

| Capability / Endpoint | Field Credit Officer | Branch Underwriter | Risk & Credit Committee | Finance / Treasury | Central Bank Auditor |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Offline KYC, Group & Sync (`POST /sync/events`) | **Allow** | Deny | Deny | Deny | Deny |
| Authoritative DTI Score (`POST /underwriting/score`) | Deny | **Allow** | **Allow** | Deny | Deny |
| Hot-Swap Strategy (`PUT /strategies/active`) | Deny | Deny | **Allow** | Deny | Deny |
| Checker Approval (`POST /underwriting/approve`) | Deny | **Allow** (`!= maker`) | **Allow** (`!= maker`) | Deny | Deny |
| Disburse & Auto-Recon (`POST /disburse`, `/reconcile`) | Capture Only | Deny | Deny | **Allow** | Deny |
| Audit Verify & Export (`GET /audit/verify`, `/export`) | Deny | Deny | Read-Only | Deny | **Allow** |

### 12.3 Deferred Cryptographic Maker-Checker SoD & SHA-256 Audit Chain

1. **Deferred Cryptographic SoD:** Because Field Credit Officers originate loans offline, Maker signing occurs on the edge device using the officer's Ed25519 key. Upon sync, the loan enters `PENDING_CHECKER`. Only a **distinct** Branch Underwriter or Risk Committee member (`checker_id != maker_id`) can co-sign approval online before `Finance / Treasury` can disburse.
2. **SHA-256 Hash-Chained Audit Ledger:** Every row $i$ in `tbl_audit_logs` computes:
   $$\text{row\_hash}_i = \text{SHA256}(\text{prev\_hash}_{i-1} \parallel \text{event\_type}_i \parallel \text{actor\_id}_i \parallel \text{entity\_id}_i \parallel \text{payload\_json}_i \parallel \text{created\_at}_i)$$
   Any unauthorized `UPDATE` or `DELETE` breaks the chain at row $i$ and is immediately surfaced by `GET /api/v1/mfi/audit/verify`.

---

## Deliverable D13: Multi-AZ Cloud Deployment Topology (Ch. 13)

```mermaid
flowchart TB
    Users["Field Edge Clients (Offline-First)\n& Branch/Auditor Browsers"] -->|"HTTPS / TLS 1.3"| WAF["Cloud WAF + DDoS Protection"]
    WAF --> ALB["Application Load Balancer\n(Multi-AZ Health Checks)"]

    subgraph VPC["Production VPC (2 Availability Zones)"]
        subgraph AZ1["Availability Zone A"]
            API1["FastAPI App Pod / Container A"]
            PG_PRI[("PostgreSQL Primary\n(3NF/BCNF Ledger)")]
            REDIS1[("Redis Primary\n(Idempotency & Recon Queue)")]
        end

        subgraph AZ2["Availability Zone B"]
            API2["FastAPI App Pod / Container B"]
            PG_STB[("PostgreSQL Sync Standby\n(Automatic Failover)")]
            REDIS2[("Redis Replica")]
        end
    end

    S3[("Object Storage (S3 + WORM Object Lock)\nWebP Collateral & Audit Exports")]

    ALB --> API1
    ALB --> API2
    API1 --> PG_PRI
    API2 --> PG_PRI
    PG_PRI -->|"Synchronous Replication"| PG_STB
    API1 --> REDIS1
    API2 --> REDIS1
    REDIS1 --> REDIS2
    API1 --> S3
    API2 --> S3
```

### Resiliency & Disaster Recovery Targets

- **High Availability:** Active-Active stateless FastAPI containers across 2 Availability Zones behind an Application Load Balancer (`>= 99.5%` availability).
- **Database Durability:** Synchronous Multi-AZ PostgreSQL replication (**RPO = 0**, **RTO <= 60 seconds** automatic failover).
- **Immutable Compliance Storage:** Collateral WebP assets and exported Central Bank audit snapshots stored in WORM-locked Object Storage with cross-region replication.

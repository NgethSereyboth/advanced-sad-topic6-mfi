# Phase 1: Discovery, Stakeholder Analysis, IEEE SRS & BPMN Re-Engineering (Ch. 1–4)

> **Deliverables Covered:** `D1` (Problem Statement, Iceberg, 5 Whys, Rich Picture), `D2` (Power-Interest Matrix), `D3` (IEEE-Style SRS `FR-01`..`FR-08` & `NFR-01`..`NFR-06`), `D4` (As-Is Bottlenecks & To-Be BPMN)  
> **Primary Owners:** `M1` (Lead Systems Analyst — `D1`–`D3`) & `M2` (Business Process Architect — `D4`)

---

## Deliverable D1: Problem Statement, Root-Cause Analysis & Rich Picture (Ch. 1)

### 1.1 Problem Statement

Rural Microfinance Institutions (MFIs) serve underbanked agricultural and micro-enterprise borrowers in regions with intermittent 2G/3G connectivity. Currently, Field Credit Officers (FCOs) collect paper loan applications, handwritten solidarity group consent forms, and physical/uncompressed collateral photographs during village visits. These packets are transported back to branch offices for manual data re-entry, creating:
1. **10-Day Approval & Disbursement Delay:** Physical transit and manual branch transcription stall credit decisions, forcing borrowers toward predatory informal lenders.
2. **Inconsistent Branch DTI Scoring:** Loan officers and branch underwriters apply ad-hoc Debt-to-Income (DTI) adjustments without centralized rule versioning, creating portfolio risk and audit gaps.
3. **Manual End-of-Week Repayment Reconciliation:** Field repayments are logged on paper receipts and reconciled manually every Friday, delaying delinquency detection and obscuring cash-in-transit discrepancies.

### 1.2 Systems Thinking: Iceberg Model

| Iceberg Layer | Observed / Underlying Reality in Topic Card 06 MFI |
| :--- | :--- |
| **Events (Visible)** | 10-day loan turnaround; borrowers abandoning applications; Friday night branch reconciliation backlogs; inconsistent loan approval rates across branches. |
| **Patterns & Trends** | Turnaround spikes during planting/harvest seasons; 12–18% manual transcription error rate on handwritten KYC/collateral forms; unversioned spreadsheet scoring overrides. |
| **Systemic Structures** | Paper-first origination coupled with online-only branch software; absence of edge-local caching; no automated rule engine; no cryptographic link between field Maker and branch Checker. |
| **Mental Models** | *"Digital systems require always-on fiber/4G,"* and *"Field officers must bring paper to the branch so underwriters can trust it."* |

### 1.3 Five Whys Root-Cause Analysis

1. **Why** do rural borrowers wait **10 days** for microfinance loan approval?  
   *Because Field Credit Officers must physically transport paper applications and collateral photos to branch offices for manual re-entry.*
2. **Why** do Field Credit Officers use paper instead of entering data directly in the field?  
   *Because the legacy branch system requires continuous internet connectivity, which is unavailable in rural villages.*
3. **Why** does the system fail to process loans consistently once data reaches the branch?  
   *Because each branch applies local, unversioned DTI thresholds and manual spreadsheet calculations rather than a centralized, configurable scoring engine.*
4. **Why** are field repayments reconciled only at the end of the week?  
   *Because field receipts are captured on paper and manually matched against static loan schedules by Finance/Treasury staff every Friday.*
5. **Why** do Central Bank audits flag compliance gaps across branches?  
   *Because manual re-entry, unversioned scoring overrides, and paper receipts lack an immutable, hash-chained audit trail and enforceable Maker-Checker Segregation of Duties (SoD).*

### 1.4 Rich Picture (Systemic Context & Conflict Zones)

```mermaid
flowchart LR
    subgraph Village["Rural Field Zone (Intermittent 2G/3G)"]
        RB["Rural Borrower\n(Needs fast capital, seasonal income)"]
        SG["Solidarity Group\n(Joint-and-several guarantee)"]
        FCO["Field Credit Officer\n(Paper forms + camera -> Offline-First App)"]
        RB -->|"KYC + Collateral"| FCO
        SG -->|"Group Consent"| FCO
    end

    subgraph EdgeSync["Offline-First Sync & Scoring Boundary"]
        OUTBOX[("Encrypted Local Outbox\nSQLCipher + WebP <= 500KB")]
        SYNC["Idempotent Sync Engine\n(UUID Key + SHA-256)"]
        STRAT["Strategy/Rules DTI Engine\n(Version-Pinned Rulesets)"]
        FCO --> OUTBOX
        OUTBOX -->|"3G Restored"| SYNC
        SYNC --> STRAT
    end

    subgraph BranchHQ["Branch & Head Office"]
        BU["Branch Underwriter\n(Checker Co-Sign)"]
        RCC["Risk & Credit Committee\n(High-Value / Grey-Zone Gate)"]
        FT["Finance / Treasury\n(Disbursement & Auto-Recon)"]
        STRAT -->|"Auto-Approve / Escalate"| BU
        BU -->|"Escalate"| RCC
        BU -->|"Approved"| FT
        RCC -->|"Approved"| FT
    end

    subgraph Regulator["Regulatory Oversight"]
        CBR["Central Bank Regulators\n(SHA-256 Audit Chain & SoD Compliance)"]
        FT -.->|"Ledger & Audit Export"| CBR
        STRAT -.->|"Rule Version Logs"| CBR
    end
```

---

## Deliverable D2: Stakeholder Power-Interest Matrix (Ch. 2)

All **6 Topic Card 06 stakeholders** are mapped below with explicit power/interest ratings and engagement strategies.

| Stakeholder | Power | Interest | Quadrant | Primary Concerns & Engagement Strategy |
| :--- | :---: | :---: | :--- | :--- |
| **1. Central Bank Regulators** | High | High | **Manage Closely** | Regulatory compliance, immutable audit trail, Maker-Checker SoD, DTI rule transparency. *Strategy:* Provide hash-chained `tbl_audit_logs` export and verifiable rule-version provenance. |
| **2. Risk & Credit Committee** | High | High | **Manage Closely** | Portfolio default risk, consistent DTI scoring across branches, escalation governance. *Strategy:* Empower with hot-swappable `ScoringStrategy` parameters and grey-zone escalation queue. |
| **3. Branch Underwriters** | Medium-High | High | **Manage Closely** | Workload reduction, elimination of paper re-entry, clear Maker-Checker accountability. *Strategy:* Automated DTI pre-scoring + one-click Checker co-sign with SoD guardrails. |
| **4. Finance / Treasury Team** | High | Medium | **Keep Satisfied** | Accurate disbursement, dynamic amortization schedules, elimination of Friday manual recon. *Strategy:* Automated `tbl_recon_batches` matching and discrepancy alerts. |
| **5. Field Credit Officers** | Low-Medium | High | **Keep Informed / Co-Design** | App usability in offline villages, fast photo capture, zero duplicate sync penalties. *Strategy:* Offline-first UI, automatic WebP compression, instant edge DTI pre-qualification. |
| **6. Rural Borrowers** | Low | High | **Keep Informed** | Transparent terms, fast 1–2 day turnaround instead of 10 days, fair group-guarantee tracking. *Strategy:* Digital receipt transparency and predictable seasonal/declining schedules. |

```mermaid
quadrantChart
    title Stakeholder Power-Interest Matrix (Topic Card 06 MFI)
    x-axis "Low Interest" --> "High Interest"
    y-axis "Low Power" --> "High Power"
    quadrant-1 "Manage Closely"
    quadrant-2 "Keep Satisfied"
    quadrant-3 "Monitor"
    quadrant-4 "Keep Informed"
    "Central Bank Regulators": [0.85, 0.92]
    "Risk & Credit Committee": [0.88, 0.85]
    "Branch Underwriters": [0.82, 0.65]
    "Finance / Treasury Team": [0.45, 0.78]
    "Field Credit Officers": [0.90, 0.35]
    "Rural Borrowers": [0.78, 0.18]
```

---

## Deliverable D3: IEEE-Style Software Requirements Specification (Ch. 3)

### 3.1 Functional Requirements (`FR-01`–`FR-08`) with MoSCoW Prioritization

| ID | Requirement Name | MoSCoW | Specification & Acceptance Criteria |
| :--- | :--- | :---: | :--- |
| **FR-01** | **Offline KYC & Collateral Capture** | **Must** | Field Credit Officer captures borrower KYC, geolocation, and collateral photos offline. Photos are compressed to WebP (`<= 500 KB`), hashed with SHA-256, and queued in an append-only local outbox with a client UUID `Idempotency-Key`. |
| **FR-02** | **Solidarity Group Guarantee Linking** | **Must** | System links loan applications to a solidarity group (`tbl_solidarity_groups`) and records joint-and-several guarantor consent (`tbl_group_guarantees`). Loans requiring group guarantees are rejected if active quorum `< min_quorum`. |
| **FR-03** | **Configurable Strategy DTI Scoring** | **Must** | Edge client performs provisional DTI pre-qualification offline; upon sync, the server executes the active version-pinned `ScoringStrategy` (`StandardDTI`, `GroupGuaranteeDTI`, `SeasonalCashFlowDTI`) and persists the rule version ID. |
| **FR-04** | **Automated Underwriting & Maker-Checker SoD** | **Must** | Low-risk loans below policy threshold auto-route; grey-zone or high-value loans require Branch Underwriter or Risk Committee approval. System enforces `maker_id != checker_id` (HTTP `403` on violation). |
| **FR-05** | **Dynamic Amortization & Disbursement** | **Must** | Upon final Checker approval, Finance/Treasury triggers idempotent disbursement and dynamically generates `tbl_amortization_schedules` supporting `flat`, `declining`, and `seasonal` repayment profiles. |
| **FR-06** | **Offline Repayment Capture & Auto-Recon** | **Must** | Field Officer captures repayments offline with Ed25519 receipt signatures. Upon sync, the Automated Reconciliation Engine matches receipts to due installments, updating remaining balances and flagging discrepancies. |
| **FR-07** | **Immutable Hash-Chained Audit Export** | **Should** | Every state-changing financial and underwriting action appends to `tbl_audit_logs` with `row_hash = SHA256(prev_hash || payload)`. Central Bank Auditors can verify chain integrity and export CSV/JSON. |
| **FR-08** | **Scoring Strategy Hot-Swap Governance** | **Could** | Authorized Risk & Credit Committee members can switch the active scoring strategy (`PUT /api/v1/mfi/strategies/active`) without code deployment, with full audit logging. |

### 3.2 Non-Functional Requirements (`NFR-01`–`NFR-06`)

| ID | Category | Measurable Target | Verification Method |
| :--- | :--- | :--- | :--- |
| **NFR-01** | **Offline Autonomy** | Field client operates **14 consecutive days** offline with encrypted local storage and zero data loss. | Local outbox persistence & offline simulation tests |
| **NFR-02** | **Sync Idempotency** | Replaying an identical sync batch **10x–100x** produces **0 duplicate** borrowers, loans, or repayments. | Automated `TC-01` idempotent replay test |
| **NFR-03** | **Bandwidth Efficiency** | Collateral photos compressed to **<= 500 KB** WebP; 3NF database stores URI + SHA-256 hash only (no BLOBs). | Frontend Canvas compressor & API payload assertion |
| **NFR-04** | **Turnaround Performance** | End-to-end loan origination-to-decision reduced from **10 days to <= 24 hours** (auto-approve `< 5s` post-sync). | BPMN KPI delta & API latency benchmarks |
| **NFR-05** | **Security & SoD Integrity** | **0** Maker-Checker SoD bypasses; Ed25519 device signature validation; TLS 1.3 in transit, AES-256/SQLCipher at rest. | `TC-04` SoD negative test & STRIDE verification |
| **NFR-06** | **Auditability & Tamper Detection** | **100%** detection of any altered/deleted row in `tbl_audit_logs` via linear SHA-256 hash-chain verification. | `TC-07` tamper-simulation test |

### 3.3 Assumptions & Constraints

- **Assumptions:** Field Credit Officers carry Android/Web-capable tablets with hardware-backed keystore or WebCrypto support; rural 2G/3G connectivity is available at least once every 14 days at village centers or branch hubs.
- **Constraints:** Compressed 8-week delivery schedule; strict 3NF/BCNF relational schema without binary media BLOBs in transactional tables; Central Bank regulatory mandate requiring deterministic reproducibility of historical credit scores.

---

## Deliverable D4: As-Is Bottlenecks & To-Be BPMN Re-Engineering (Ch. 4)

### 4.1 As-Is Process Bottlenecks (Paper-First)

1. **Bottleneck B1 (Paper Transit & Re-Entry — +7 to 10 Days):** FCOs carry physical forms back to branch offices where clerks re-key KYC and scan collateral photos, introducing transcription errors.
2. **Bottleneck B2 (Ad-Hoc Branch DTI Scoring):** Underwriters use local spreadsheets with inconsistent DTI thresholds, causing branch-to-branch risk drift.
3. **Bottleneck B3 (Manual Friday Reconciliation):** Finance/Treasury manually reconciles paper field receipts once per week, creating a 5-day blind spot on overdue accounts.

```mermaid
flowchart LR
    A["1. Borrower Submits\nPaper Form"] --> B["2. FCO Collects\nPaper + Camera"]
    B -->|"BOTTLENECK B1:\nPhysical Transit + Re-Entry (10 Days)"| C["3. Branch Clerk\nManual Data Entry"]
    C -->|"BOTTLENECK B2:\nAd-Hoc Branch DTI Spreadsheet"| D["4. Branch Underwriter\nManual Review"]
    D --> E["5. Finance Disburses\nStatic Schedule"]
    E --> F["6. FCO Collects\nPaper Receipts"]
    F -->|"BOTTLENECK B3:\nManual Weekly Recon (Friday)"| G["7. Finance Manual\nLedger Matching"]

    style B fill:#FEE2E2,stroke:#B91C1C,color:#7F1D1D
    style C fill:#FEE2E2,stroke:#B91C1C,color:#7F1D1D
    style F fill:#FEE2E2,stroke:#B91C1C,color:#7F1D1D
```

### 4.2 To-Be Automated BPMN Workflow (Offline-First + Strategy Engine)

```mermaid
flowchart TD
    subgraph Lane_FCO["Lane 1: Field Credit Officer (Offline-First Edge)"]
        T01["T-01: Capture KYC, Group Consent\n& WebP Photo (<=500KB)"]
        T01B["Edge DTI Pre-Qualification\n(Cached Strategy Rules)"]
        T06["T-06: Capture Offline Repayment\n(Ed25519 Receipt)"]
    end

    subgraph Lane_Engine["Lane 2: Automated Sync & Underwriting Engine"]
        SYNC["Idempotent Event Sync\n(UUID Key + SHA-256)"]
        T03["T-03: Authoritative Strategy/Rules\nDTI Scoring (Version-Pinned)"]
        GW1{"Auto-Approve\nThreshold?"}
        RECON["Automated Repayment\nReconciliation Engine"]
    end

    subgraph Lane_Branch["Lane 3: Branch Underwriter & Risk Committee"]
        T04["T-04: Checker Co-Sign\n(Enforce maker_id != checker_id)"]
        GW2{"Approved?"}
    end

    subgraph Lane_Finance["Lane 4: Finance / Treasury & Central Bank"]
        T05["T-05: Idempotent Disbursement\n& Dynamic Amortization"]
        T07["T-07: Hash-Chained Audit Log\n& Regulatory Export"]
    end

    T01 --> T01B
    T01B -->|"Connectivity Restored"| SYNC
    SYNC --> T03
    T03 --> GW1
    GW1 -->|"Low Risk (Pass)"| T05
    GW1 -->|"Grey Zone / High Value"| T04
    T04 --> GW2
    GW2 -->|"Yes"| T05
    GW2 -->|"No (Declined)"| T07
    T05 --> T06
    T06 -->|"Sync"| RECON
    RECON --> T07
    T05 -.-> T07

    style SYNC fill:#D1FAE5,stroke:#047857,color:#064E3B
    style T03 fill:#D1FAE5,stroke:#047857,color:#064E3B
    style RECON fill:#D1FAE5,stroke:#047857,color:#064E3B
```

### 4.3 As-Is vs. To-Be KPI Delta

| Operational Metric | As-Is (Paper-First) | To-Be (Offline-First MFI) | Improvement |
| :--- | :--- | :--- | :--- |
| **Loan Approval Turnaround** | 10 days | <= 24 hours (`< 5s` auto-approve post-sync) | **~90% faster** |
| **Data Re-Entry Error Rate** | 12–18% manual transcription | 0% (capture once at edge, idempotent sync) | **Eliminated** |
| **DTI Scoring Consistency** | Branch-dependent spreadsheets | 100% version-pinned `ScoringStrategy` | **100% reproducible** |
| **Repayment Reconciliation** | Weekly manual batch (Friday) | Real-time automated matching on sync | **5-day lag -> < 1 min** |

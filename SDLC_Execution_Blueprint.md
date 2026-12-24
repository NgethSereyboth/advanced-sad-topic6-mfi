# SDLC Execution Blueprint: Microfinance Loan System (MFI) — Assignment Mode

> **Course:** Advanced System Analysis & Design (SAD) — **Topic Card 06**  
> **Domain:** Inclusive Finance & Offline-First Field Operations (Pure Assignment Scope)  
> **Methodology:** Hybrid RUP + Weekly Agile Sprints (4 Phase Gates, 8 One-Week Sprints, Living RTM)  
> **Team Size:** 6 Members (M1–M6) | **Defense Format:** 15-Minute Executive Presentation (14:30 target) + 5-Minute Q&A  

---

## 1. Executive Summary & Topic Card 06 Project Charter

This blueprint defines the end-to-end Software Development Life Cycle (SDLC) for **Topic Card 06: Microfinance Loan System (MFI)** in **Assignment Mode**, focused 100% on solving the rural microfinance bottlenecks specified in [Advanced_SAD_Group_Project_Guide_Topic6.pdf](file:///f:/Project/MSIT/Y2/semester%201/Course%20Material_Advaced%20SAD/Assignment/Advanced_SAD_Group_Project_Guide_Topic6.pdf):

- **Core Problem:** Rural borrowers rely on Field Credit Officers collecting paper loan applications and collateral photos. Data re-entry at branch offices causes a **10-day approval delay**, debt-to-income (DTI) risk scoring varies inconsistently across branches, and field repayments are reconciled manually at the end of each week.
- **Key Stakeholders (6):** Rural Borrowers, Field Credit Officers, Branch Underwriters, Risk & Credit Committee, Finance/Treasury Team, and Central Bank Regulators.
- **Core Scope & SAD Focus (3 Pillars):**
  1. **Offline-First & Distributed Design:** Edge-caching mobile sync model allowing credit officers to capture KYC and collateral photos offline and reconcile securely when online.
  2. **Data & Process Modeling:** Comprehensive 3NF/BCNF ERD for borrower profiles, group guarantees, collateral registries, and dynamic amortization schedules; automated underwriting BPMN workflows.
  3. **Patterns & Compliance:** Strategy/Rules pattern for configurable credit-scoring models and strict financial audit trails.

### 1.1 Adapted Assignment-Mode End-to-End MFI Loan Process Flow

| Stage | Card 06 Actor / Swimlane | Assignment-Mode Process & Problem Solved |
| :---: | :--- | :--- |
| **1** | **Rural Borrower** | Submits digital loan request, KYC details, and group guarantee consent via Field Credit Officer's offline-first mobile app (replaces paper forms). |
| **2** | **Field Credit Officer (Offline Edge)** | Captures KYC, group guarantee links, and geotagged collateral photos into an encrypted local store (SQLite/Realm), eliminating the **10-day branch data re-entry delay**. |
| **3** | **Field Credit Officer (Offline Edge)** | Runs edge-local **Strategy/Rules** DTI pre-qualification for instant provisional eligibility while offline. |
| **4** | **Automated Underwriting & Sync Engine** | Upon connectivity, syncs append-only event logs idempotently and executes the authoritative, versioned **Strategy/Rules** DTI credit-scoring model (eliminating inconsistent branch scoring). |
| **5** | **Branch Underwriter & Risk/Credit Committee** | Auto-approves low-risk loans below policy threshold; escalates grey-zone/high-value loans to Branch Underwriter & Risk/Credit Committee with Maker-Checker Segregation of Duties (SoD). |
| **6** | **Finance/Treasury Team** | Executes loan disbursement and generates a **dynamic amortization schedule** linked to borrower profile, collateral registry, and group guarantee status. |
| **7** | **Field Credit Officer (Offline Edge)** | Collects field repayments offline and logs digital receipts; upon sync, the **Automated Reconciliation Engine** matches collections against schedules (eliminating manual weekly reconciliation). |
| **8** | **Central Bank Regulators (Compliance)** | Receives immutable, hash-chained financial audit trails and rule-version history for regulatory compliance and forensic verification. |

### 1.2 End-to-End MFI Loan Process Flowchart (Assignment Mode)

```mermaid
flowchart TD
    RB["Rural Borrower (Applicant)"] -->|"1. Loan Request & Group Consent"| FCO["Field Credit Officer (Offline Edge)"]
    FCO -->|"2. Offline KYC & Collateral Photos"| FCO
    FCO -->|"3. Edge DTI Pre-Qualification"| SYNC["Automated Underwriting & Sync Engine"]
    SYNC -->|"4. Idempotent Sync & Strategy DTI Score"| GATE{"Auto-Approve Threshold?"}
    GATE -->|"Below Limit (Pass)"| FT["Finance/Treasury Team (Disbursement)"]
    GATE -->|"Grey Zone / High Value"| RCC["Branch Underwriter & Risk/Credit Committee"]
    RCC -->|"5. Maker-Checker Approval"| FT
    RCC -->|"Declined"| RB
    FT -->|"6. Disburse & Dynamic Amortization"| FCO
    FCO -->|"7. Offline Repayment Capture & Auto-Recon"| FT
    SYNC -.->|"8. Hash-Chained Audit Trail"| CBR["Central Bank Regulators (Compliance)"]
    FT -.->|"8. Regulatory Ledger & Audit Export"| CBR
```

---

## 2. SDLC Methodology Selection & Justification

### 2.1 Why Hybrid RUP + Weekly Agile Sprints

Delivering a regulated, offline-first microfinance specification over a **compressed 8-week term** requires balancing two pressures:
- **Governance & Compliance Rigor:** Central Bank auditability, Maker-Checker Segregation of Duties (SoD), 3NF/BCNF data integrity, and Chapter 1–13 SAD traceability demand structured phase-gate reviews (Inception, Elaboration, Construction, Transition).
- **Iterative Rapid Delivery:** Offline-first mobile sync, Strategy/Rules scoring, and a Phase 4 working prototype cannot wait until Week 7 to be validated—late integration would guarantee failure in an 8-week schedule.

**Hybrid RUP + Weekly Agile Sprints** resolves both:
- **4 RUP Phase Gates** map 1:1 to **Phases 1–4 (Chapters 1–13)** and all **16 required deliverables (`D1`–`D16`)**.
- **8 One-Week Agile Sprints** (2 sprints per phase) deliver vertical, reviewable increments every week.
- **8 Weekly 10-Minute Gate Reviews** enforce the **Living Requirements Traceability Matrix (RTM)** and Definition of Done (DoD) before the next sprint opens.

### 2.2 Living 8-Week Phase-Gate & RTM Flow

```mermaid
flowchart TD
    Term["Compressed 8-Week Term (Phases 1-4 / Ch. 1-13)"] --> P1["Phase 1: Inception (Weeks 1-2 / Ch. 1-4)"]
    P1 --> S1["Sprint 1: Problem, Rich Picture & Stakeholders (D1-D2)"]
    S1 --> G1["Weekly Gate 1 (10 min): RTM Seed & Scope Check"]
    G1 --> S2["Sprint 2: IEEE SRS & As-Is/To-Be BPMN (D3-D4)"]
    S2 --> PG1["Phase Gate 1: Inception Sign-Off (End Wk 2)"]

    PG1 --> P2["Phase 2: Elaboration (Weeks 3-4 / Ch. 5-7)"]
    P2 --> S3["Sprint 3: Extended Use Cases & UML Class (D5-D6)"]
    S3 --> G3["Weekly Gate 3 (10 min): Domain & Use Case Check"]
    G3 --> S4["Sprint 4: Behavioral UML & 3NF/BCNF ERD (D7-D8)"]
    S4 --> PG2["Phase Gate 2: Elaboration Sign-Off (End Wk 4)"]

    PG2 --> P3["Phase 3: Construction (Weeks 5-6 / Ch. 9-13)"]
    P3 --> S5["Sprint 5: Architecture, GoF Patterns & OpenAPI (D9-D11)"]
    S5 --> G5["Weekly Gate 5 (10 min): Sync & Pattern Check"]
    G5 --> S6["Sprint 6: Security/Threat Model & Cloud Deploy (D12-D13)"]
    S6 --> PG3["Phase Gate 3: Construction Sign-Off (End Wk 6)"]

    PG3 --> P4["Phase 4: Transition (Weeks 7-8 / Defense)"]
    P4 --> S7["Sprint 7: Master Spec & Hybrid Demo Build (D14-D15)"]
    S7 --> G7["Weekly Gate 7 (10 min): Dry-Run Demo & RTM Audit"]
    G7 --> S8["Sprint 8: 15-Min Deck & Rehearsal (D16)"]
    S8 --> PG4["Phase Gate 4: Final Defense & Q&A (End Wk 8)"]

    PG1 -.->|"Living RTM Feedback"| RTM[("Living RTM (rtm/living_rtm.csv)")]
    PG2 -.->|"Living RTM Feedback"| RTM
    PG3 -.->|"Living RTM Feedback"| RTM
    RTM -.->|"Traceability Delta Check"| G1
    RTM -.->|"Traceability Delta Check"| G3
    RTM -.->|"Traceability Delta Check"| G5
    RTM -.->|"Traceability Delta Check"| G7
```

---

## 3. Core Technical & Compliance Baselines (Pure MFI)

1. **(a) Offline Event-Log Sync & Edge Caching:** The field mobile app stores KYC data, group guarantees, and compressed WebP collateral photos in an encrypted local store (SQLite/SQLCipher/Realm) using append-only event logs. Upon connectivity restoration, an idempotent REST sync daemon replays events with client UUID idempotency keys and SHA-256 payload/media hashes, guaranteeing zero duplicate records.
2. **(b) Strategy/Rules Configurable DTI Credit Scoring:** Edge pre-qualification runs locally on the mobile device using cached, versioned rulesets. Upon online sync, the central underwriting engine executes the authoritative **Strategy/Rules Pattern** scoring model (DTI, cash-flow, group-guarantee weight) and logs the exact rule version ID for Central Bank auditability.
3. **(c) Dynamic Amortization & Group Guarantee Integrity:** Amortization schedules are computed dynamically from disbursed principal, term, and interest bands, linked to joint-and-several group guarantee records and collateral registry entries in a 3NF/BCNF relational schema.
4. **(d) Deferred Cryptographic Maker-Checker SoD & Hash-Chained Audit Trail:** Offline Field Officer actions are signed locally with Ed25519 device keys (*Maker*). Upon sync, a Branch Underwriter or Risk & Credit Committee member co-signs (*Checker*), enforcing Segregation of Duties (`maker_id != checker_id`). Every financial event appends to an immutable, hash-chained `audit_logs` table.
5. **(e) Automated Field Repayment Reconciliation Engine:** Offline field repayment receipts sync to the central MFI ledger and are algorithmically matched against active amortization schedules—eliminating manual end-of-week branch reconciliation and auto-flagging discrepancies for Finance/Treasury review.

---

## 4. Compressed 8-Week Master Schedule & 4-Phase Gate Plan

### 4.1 8-Week / 8-Sprint Delivery Map

| Week / Sprint | Phase & Chapters | Deliverables (D1–D16) | Entry Criteria | Sprint Goal & Exit Criteria (Definition of Done) |
| :--- | :--- | :--- | :--- | :--- |
| **Wk 1 (S1)** | **Phase 1: Inception** (Ch. 1–2) | **D1:** Problem Statement & Rich Picture<br>**D2:** Stakeholder Power-Interest Matrix | Topic Card 06 Charter | Iceberg/5 Whys root-cause analysis completed; Rich Picture & Power-Interest Matrix (6 Card 06 stakeholders) peer-reviewed and committed to Git. |
| **Wk 2 (S2)** | **Phase 1: Inception** (Ch. 3–4) | **D3:** IEEE-style SRS (FR, NFR, MoSCoW)<br>**D4:** As-Is & To-Be BPMN Diagrams | D1–D2 signed off at Gate 1 | SRS v1.0 with measurable NFRs; As-Is vs. To-Be BPMN (pools, lanes, XOR/AND gateways) validated; Living RTM seeded. |
| **Wk 3 (S3)** | **Phase 2: Elaboration** (Ch. 5–6) | **D5:** Extended Use Case Specifications<br>**D6:** UML Class Diagram | Phase Gate 1 passed; D3–D4 baselined | Fully dressed Use Cases (pre/post-conditions, offline sync exceptions); UML Class Diagram with associations, aggregation, composition, and `ScoringStrategy` interfaces. |
| **Wk 4 (S4)** | **Phase 2: Elaboration** (Ch. 6–7) | **D7:** Behavioral UML Suite (Sequence, Activity, State-Machine)<br>**D8:** Normalized ERD (3NF/BCNF) & Data Dictionary | D5–D6 signed off at Gate 3 | Sequence, Activity, and Loan Lifecycle State-Machine aligned with Class Diagram; 3NF/BCNF ERD (borrowers, group guarantees, collateral, amortization) & Data Dictionary audited. |
| **Wk 5 (S5)** | **Phase 3: Construction** (Ch. 9–11) | **D9:** System Architecture & Component Diagram<br>**D10:** Design Patterns Justification<br>**D11:** API Specification (REST/OpenAPI) | Phase Gate 2 passed; D7–D8 baselined | Edge-caching + modular backend architecture; GoF Strategy, Observer, Factory justifications; OpenAPI 3.0 spec for MFI Sync & Core Ledger linted. |
| **Wk 6 (S6)** | **Phase 3: Construction** (Ch. 12–13) | **D12:** Security & Threat Model (RBAC, encryption, audit)<br>**D13:** Cloud Deployment Diagram | D9–D11 signed off at Gate 5 | STRIDE threat model, RBAC/SoD matrix, hash-chained audit spec, and Cloud Deployment diagram (containers, LB, failover) approved. |
| **Wk 7 (S7)** | **Phase 4: Transition** (Integration) | **D14:** Final Master System Specification Document<br>**D15:** Interactive Prototype / Live Demo (Hybrid) | Phase Gate 3 passed; D9–D13 baselined | Master Spec compiled with 100% RTM traceability; clickable UI + lightweight mocked OpenAPI backend running "MFI Loan in 3 Acts" end-to-end. |
| **Wk 8 (S8)** | **Phase 4: Transition** (Defense) | **D16:** 15-Minute Executive Presentation Deck | D14–D15 verified at Gate 7 | 14-slide scannable deck (Zoom-In Rule applied), 2 timed dry-runs finishing at 14:30, Q&A defense sheet ready. |

### 4.2 Phase Gate Verification Evidence

- **Phase Gate 1 (End of Week 2):** Signed-off D1–D4, Living RTM seeded with all `Must-Have` SRS IDs mapped to To-Be BPMN tasks, Gate Review 2 minutes logged.
- **Phase Gate 2 (End of Week 4):** Signed-off D5–D8, 3NF/BCNF normalization check passed, State-Machine transitions verified against Maker-Checker & group guarantee rules.
- **Phase Gate 3 (End of Week 6):** Signed-off D9–D13, OpenAPI 3.0 spec passes validator, STRIDE mitigations mapped to RTM Security Controls.
- **Phase Gate 4 (End of Week 8):** Signed-off D14–D16, 100% RTM closure verified, live Hybrid Demo recorded as backup, final 14:30 timed rehearsal passed.

---

## 5. 6-Member Team Role Allocation & RACI Matrix

### 5.1 Team Role Definitions

| Member | Role Title | Primary Chapter Scope | Core Ownership |
| :--- | :--- | :--- | :--- |
| **M1** | Lead Systems Analyst | Chapters 1–3 | Problem Statement, Iceberg/5 Whys, Rich Picture, Power-Interest Matrix, IEEE SRS (D1–D3) |
| **M2** | Business Process Architect | Chapter 4 | As-Is & To-Be BPMN Diagrams for MFI Field & Automated Underwriting (D4) |
| **M3** | UML & Behavioral Modeler | Chapters 5–6 | Extended Use Cases, UML Class Diagram, Sequence/Activity/State-Machine Suite (D5–D7) |
| **M4** | Data & API Integration Engineer | Chapters 7 & 11 | 3NF/BCNF ERD, Data Dictionary, MFI Sync & Core Ledger REST/OpenAPI Contracts (D8, D11) |
| **M5** | Solutions, Security & Cloud Architect | Chapters 9, 10, 12, 13 | System Architecture, GoF Patterns, STRIDE/RBAC/Audit Threat Model, Cloud Deployment (D9, D10, D12, D13) |
| **M6** | UX, Prototype & QA/RTM Lead | Cross-Chapter & Phase 4 | Living RTM Governance, Weekly 10-Min Gate Master, Hybrid Demo/Prototype, Master Spec & Deck Integration (D14–D16) |

### 5.2 Deliverable & Governance RACI Matrix

| ID | Deliverable / Governance Activity | M1 | M2 | M3 | M4 | M5 | M6 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **D1** | Problem Statement & Rich Picture | **R/A** | C | I | I | I | C |
| **D2** | Stakeholder Power-Interest Matrix | **R/A** | C | I | I | C | I |
| **D3** | IEEE-style SRS (FR, NFR, MoSCoW) | **R/A** | C | C | C | C | C |
| **D4** | As-Is & To-Be BPMN Diagrams | C | **R/A** | C | I | C | I |
| **D5** | Extended Use Case Specifications | C | C | **R/A** | I | I | C |
| **D6** | UML Class Diagram | I | I | **R/A** | C | C | I |
| **D7** | Behavioral UML Suite (Seq, Act, State) | I | C | **R/A** | C | C | I |
| **D8** | Normalized ERD (3NF/BCNF) & Data Dict | I | I | C | **R/A** | C | I |
| **D9** | System Architecture & Component Diagram | I | C | C | C | **R/A** | I |
| **D10** | Design Patterns Justification (GoF) | I | I | C | C | **R/A** | I |
| **D11** | API Specification (REST/OpenAPI Sync & Ledger) | I | I | C | **R/A** | A | C |
| **D12** | Security & Threat Model (RBAC, Audit) | I | I | I | C | **R/A** | C |
| **D13** | Cloud Deployment Diagram | I | I | I | C | **R/A** | I |
| **D14** | Final Master System Specification Doc | C | C | C | C | C | **R/A** |
| **D15** | Interactive Prototype / Live Hybrid Demo | I | I | C | R | C | **R/A** |
| **D16** | 15-Minute Executive Presentation Deck | R | R | R | R | R | **R/A** |
| **G1** | Living RTM Maintenance & Delta Audit | C | C | C | C | C | **R/A** |
| **G2** | Weekly 10-Min Gate Review Facilitation | I | I | I | I | I | **R/A** |
| **G3** | Git PR Review & Diagram Lint Audit | C | C | C | C | **A** | **R** |

*(R = Responsible, A = Accountable, C = Consulted, I = Informed)*

---

## 6. Living Requirements Traceability Matrix (RTM) & Weekly 10-Min Gate Protocol

### 6.1 RTM Governance Rules

- **Bidirectional Schema:** `SRS_ID (Ch. 3) | BPMN_Task (Ch. 4) | UML_Artifact (Ch. 5–6) | 3NF_DB_Table (Ch. 7) | API_Endpoint (Ch. 11) | Security_Control (Ch. 12) | Test_Demo_Case (Phase 4)`
- **24-Hour Propagation Rule:** Any SRS requirement change requires an RTM update within 24 hours; PRs modifying BPMN, ERD, or OpenAPI specs without a matching RTM row are blocked from merge.
- **Single Source of Truth:** Stored at `rtm/living_rtm.csv` and audited at every weekly 10-minute gate review.

### 6.2 Pure-MFI Seed RTM Table (7 Core Rows)

| SRS ID (Ch. 3) | BPMN Task (Ch. 4) | UML Artifact (Ch. 5–6) | 3NF DB Table (Ch. 7) | API Endpoint (Ch. 11) | Security Control (Ch. 12) | Test / Demo Case |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-01:** Offline KYC & Collateral Capture | `T-01`: Field Origination & Photo Capture | `UC-01`, `SD-01` (Offline Event Sync) | `tbl_borrowers`, `tbl_collateral_assets` | `POST /api/v1/mfi/sync/events` | `CTRL-01`: SQLCipher at-rest + SHA-256 photo hash | `TC-01`: Replay sync 10x -> 0 duplicates (Act 1) |
| **FR-02:** Group Guarantee Linking | `T-02`: Group Attestation & Guarantors | `UC-02`, `CD-01` (`GroupGuarantee`) | `tbl_group_guarantees` | `POST /api/v1/mfi/groups/{id}/members` | `CTRL-02`: Borrower biometric/PKI consent | `TC-02`: Reject loan if group quorum < min (Act 1) |
| **FR-03:** Configurable Strategy DTI Scoring | `T-03`: Strategy/Rules DTI Appraisal | `UC-03`, `CD-02` (`ScoringStrategy`) | `tbl_loan_strategies`, `tbl_credit_scores` | `POST /api/v1/mfi/underwriting/score` | `CTRL-03`: Rule version pinning for audit | `TC-03`: Switch scoring strategy without deploy (Act 2) |
| **FR-04:** Automated Underwriting & Escalation | `T-04`: Threshold Gate & Committee Review | `UC-04`, `SM-01` (`LoanLifecycle`) | `tbl_loans`, `tbl_approval_logs` | `POST /api/v1/mfi/underwriting/approve` | `CTRL-04`: RBAC SoD (`maker_id != checker_id`) | `TC-04`: Same-user Maker+Checker returns 403 (Act 2) |
| **FR-05:** Dynamic Amortization & Disbursement | `T-05`: Schedule Generation & Release | `UC-05`, `CD-03` (`AmortizationSchedule`) | `tbl_amortization_schedules`, `tbl_disbursements` | `POST /api/v1/mfi/loans/{id}/disburse` | `CTRL-05`: Idempotency key + approval gate | `TC-05`: Schedule recalculates on disbursement (Act 2) |
| **FR-06:** Offline Field Repayment & Auto-Recon | `T-06`: Field Collection & Auto-Recon | `UC-06`, `AD-01` (Repayment Recon) | `tbl_repayments`, `tbl_recon_batches` | `POST /api/v1/mfi/repayments/capture` | `CTRL-06`: Ed25519 receipt signature + hash | `TC-06`: Offline collection auto-reconciles on sync (Act 3) |
| **NFR-01:** Immutable Financial Audit Trail | `T-07`: Audit & Regulatory Export | `UC-07`, `SD-02` (Audit Append) | `tbl_audit_logs` | `GET /api/v1/mfi/audit/export` | `CTRL-07`: Append-only hash-chained ledger | `TC-07`: Tamper check detects altered row (Act 3) |

### 6.3 Fixed 3-3-3-1 Weekly 10-Minute Gate Review Agenda

| Time Block | Focus | Lead | Required Output |
| :--- | :--- | :--- | :--- |
| **Min 0–3** | **RTM Delta Check:** Inspect added/modified rows in `rtm/living_rtm.csv` and flag any unlinked artifacts. | **M6** (Gate Master) | Approved RTM delta / flagged trace gaps |
| **Min 3–6** | **Working Artifact Demo:** Live walkthrough of the week's primary deliverable (BPMN, ERD, OpenAPI, or Prototype—never status slides). | Deliverable Owner (**M1–M5**) | Gate pass/fail notes + defect list |
| **Min 6–9** | **Blocker & Architecture Decision:** Resolve 1–2 cross-team blockers (e.g., sync conflict rules, DTI rule schema). | **M5** + Team | Logged decision + owner |
| **Min 9–10** | **Next-Sprint DoR:** Lock Definition of Ready for next week's sprint backlog. | **M6** | Signed sprint commitment |

---

## 7. Repository, Diagramming & Phase 4 Hybrid Demo Standards

### 7.1 GitHub Repository Structure & Audit Rules

```text
/
├── docs/                  # Master Spec (D14), SRS (D3), Security Threat Model (D12)
├── diagrams/
│   ├── mermaid/           # *.mmd editable sources (CI-validated)
│   └── drawio/            # *.drawio editable sources + exported SVG/PNG
├── specs/
│   └── openapi/           # OpenAPI 3.0 YAML (MFI Sync, Underwriting & Core Ledger API)
├── prototype/             # Clickable Field/Underwriter UI + lightweight mocked OpenAPI backend
├── rtm/                   # living_rtm.csv + weekly gate review logs
├── presentation/          # 15-min slide deck + zoomed-in diagram exports
└── .github/workflows/     # CI checks: Mermaid syntax lint, OpenAPI schema validation
```

- **Branching & PR Audit:** `main` is protected; work happens on `feature/<deliverable-id>-<short-name>`. Every PR requires **1 peer review** from a consulted/accountable teammate and must reference the affected **Deliverable ID** and **RTM Row**.

### 7.2 Phase 4 Hybrid Demo Specification ("MFI Loan in 3 Acts")

The Phase 4 demo runs on a clickable Field Officer / Branch Underwriter UI backed by a lightweight mocked OpenAPI server:
1. **Act 1 — Offline KYC, Group Guarantee & Collateral Photo Capture + Idempotent Sync (1.5 min):** Field Credit Officer captures borrower KYC, group guarantee consent, and compressed collateral photo in **Offline Mode**; connectivity restores and the append-only event log syncs idempotently (`POST /api/v1/mfi/sync/events`) with zero duplicates.
2. **Act 2 — Strategy/Rules DTI Credit Scoring, Dynamic Amortization & Underwriter/Committee Approval (2.0 min):** Engine runs configurable **Strategy/Rules** DTI scoring, routes grey-zone cases to Branch Underwriter / Risk Committee (demonstrating Maker-Checker SoD rejection if same user), and generates a dynamic amortization schedule upon approval.
3. **Act 3 — Offline Field Repayment Capture, Automated Branch Reconciliation & Audit Export (1.5 min):** Field Officer logs an offline repayment receipt; upon sync, the Automated Reconciliation Engine matches it against the amortization schedule and exports an immutable, hash-chained audit trail for Central Bank compliance.

---

## 8. SDLC Risk & Quality Register

| ID | Risk | Likelihood | Impact | Mitigation | Owner | NFR / QA Target |
| :--- | :--- | :---: | :---: | :--- | :---: | :--- |
| **R1** | **Offline sync conflicts / duplicate loans** | High | High | Append-only event log + UUID idempotency keys + server conflict queue. | **M4** | 0 duplicate bookings across 100x retry test |
| **R2** | **Collateral photo/media bloat in DB** | Medium | Medium | Compress photos to WebP; store media in object store and only SHA-256 hash + URI in 3NF tables. | **M4** | Payload <= 500 KB/app; 3NF/BCNF preserved |
| **R3** | **DTI rule drift across branches** | Medium | High | Centralized, version-pinned **Strategy/Rules** repository pushed on sync; rule version logged per score. | **M5** | 100% score reproducibility by rule version |
| **R4** | **Deferred Maker-Checker SoD bypass** | High | High | Ed25519 device signing (Maker) + mandatory online Checker co-sign (`maker_id != checker_id`). | **M5** | 0 SoD bypasses in security test suite |
| **R5** | **8-week compressed scope creep** | High | High | Strict MoSCoW prioritization + 10-min weekly gates + RTM change freeze after Wk 6. | **M6** | >= 95% Must-Have RTM coverage by Wk 7 |
| **R6** | **Diagram-to-code/API drift** | Medium | Medium | Single ID convention across BPMN, UML, ERD, OpenAPI, and `living_rtm.csv`. | **M3 / M6** | 0 broken RTM traces at Phase Gates 2, 3, 4 |

**System Quality Targets (D14/D15):** Prototype API availability >= 99.5% during demo window; sync conflict MTTR <= 15 minutes; >= 85% unit/integration test coverage on scoring, sync, reconciliation, and SoD paths.

---

## 9. Grading Rubric Alignment & 15-Minute Defense Playbook

### 9.1 Grading Rubric Coverage (100%)

| Evaluation Criterion | Weight | Mapped Deliverables | Mastery Evidence |
| :--- | :---: | :--- | :--- |
| **Problem Analysis & SRS (Ch. 1–3)** | **20%** | D1, D2, D3 | Iceberg/5 Whys root causes, Power-Interest Matrix (6 Card 06 stakeholders), measurable FR/NFRs |
| **BPMN Process Re-Engineering (Ch. 4)** | **20%** | D4 | Valid pools/lanes/gateways; red As-Is bottlenecks (10-day re-entry, weekly recon) vs. green To-Be automation |
| **UML & Database Design (Ch. 5–7)** | **25%** | D5, D6, D7, D8 | Consistent Class/Sequence/Activity/State-Machine + 3NF/BCNF ERD (borrowers, group guarantees, collateral, amortization) |
| **Architecture, Security & Cloud (Ch. 9–13)** | **20%** | D9, D10, D11, D12, D13 | Justified edge-sync architecture, GoF Strategy/Observer/Factory, OpenAPI spec, RBAC/SoD/audit, Cloud |
| **Slide Craft, Demo & Q&A Defense** | **15%** | D14, D15, D16 | Zoom-In Rule diagrams, smooth 6-speaker handoffs, 14:30 pacing, live "MFI Loan in 3 Acts" Hybrid Demo |

### 9.2 15-Minute / 6-Speaker Presentation Run-of-Show (Target: 14:30 + 0:30 Buffer)

| Slide | Time | Speaker | Content Focus & Zoom-In Rule Application |
| :---: | :---: | :---: | :--- |
| **1** | 0:30 | **M1** | Title, Topic Card 06 Rural MFI Context, and 6-Member Role Assignments |
| **2–3** | 2:00 | **M1** | Problem Context (10-day delay, DTI drift, manual recon), Iceberg Root-Cause, Rich Picture & Power-Interest Matrix |
| **4** | 1:00 | **M1** | Core MoSCoW Requirements & Measurable NFR Targets (14-day offline, idempotent sync, SoD, auditability) |
| **5–6** | 2:30 | **M2** | As-Is vs. To-Be BPMN (Zoom-In on red 10-day re-entry & weekly recon bottlenecks -> green edge sync & Strategy scoring) |
| **7–9** | 3:00 | **M3 & M4** | UML Class/State-Machine (M3, 1:30) + 3NF/BCNF Core ERD Zoom-In on `tbl_group_guarantees` & `tbl_amortization_schedules` (M4, 1:30) |
| **10–12** | 3:00 | **M5** | Edge-Sync Architecture, GoF Strategy/Observer/Factory Patterns, OpenAPI Sync/Ledger Spec, RBAC/SoD & Cloud Topology |
| **13** | 2:00 | **M6** | Live Hybrid Demo ("MFI Loan in 3 Acts") + Living RTM & Quality Metrics Summary |
| **14** | 0:30 | **M6** | Key Takeaways & Handoff to 5-Minute Q&A |

**Total Pacing:** `0:30 + 2:00 + 1:00 + 2:30 + 3:00 + 3:00 + 2:00 + 0:30 = 14:30` (leaves 30s transition buffer before the 15:00 cap).

### 9.3 Top 5 Q&A Defense Prompts & Model Answers

1. **"How do you prevent duplicate loans when a field officer syncs twice on flaky rural 3G?"** — *Every offline action is written to an append-only event log with a client-generated UUID idempotency key and SHA-256 payload hash. Replaying the same sync batch 10 times produces exactly one record.*
2. **"Why use the Strategy Pattern for credit scoring instead of hardcoding DTI rules?"** — *Branches previously scored DTI inconsistently. The Strategy/Rules pattern lets Risk & Credit Committee swap or version scoring models centrally without redeploying the mobile app, while pinning the rule version ID on every loan for Central Bank audits.*
3. **"How can Maker-Checker Segregation of Duties work if the Field Officer is offline?"** — *We use deferred cryptographic SoD: the Field Officer signs locally with their Ed25519 device key as Maker, and a separate Branch Underwriter or Risk Committee member co-signs online as Checker (`maker_id != checker_id`) before disbursement.*
4. **"How do you store collateral photos without bloating the 3NF relational database?"** — *Photos are compressed to WebP on the edge and uploaded to immutable object storage; the 3NF `tbl_collateral_assets` table stores only the object URI, metadata, and SHA-256 integrity hash.*
5. **"How did a 6-person team stay aligned over a compressed 8-week schedule?"** — *We paired 4 RUP phase gates with 1-week sprints and a mandatory 10-minute weekly gate review anchored by `rtm/living_rtm.csv`, ensuring every SRS requirement traced cleanly through BPMN, UML, ERD, and the demo.*

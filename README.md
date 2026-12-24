# Topic Card 06: Microfinance Loan System (MFI) — Offline-First Field Operations & Automated Underwriting

> **Course:** Advanced System Analysis & Design (SAD) — **Topic Card 06**  
> **Domain:** Inclusive Finance & Offline-First Rural Microfinance Operations  
> **Methodology:** Hybrid RUP + Weekly Agile Sprints (4 Phase Gates, 8 One-Week Sprints, Living RTM)  
> **Team Size:** 6 Members (`M1`–`M6`) | **Defense Format:** 15-Minute Executive Presentation (14:30 target) + 5-Minute Q&A

---

## 1. Project Overview & Topic Card 06 Context

Rural Microfinance Institutions (MFIs) operate in low-connectivity environments where Field Credit Officers collect paper loan applications, manually photograph collateral, and return to branch offices for data re-entry. This paper-first workflow creates three systemic bottlenecks:

1. **10-Day Approval Delay:** Manual paper collection and branch re-entry stall loan origination and disbursement for rural borrowers.
2. **Inconsistent Branch DTI Risk Scoring:** Without centralized, version-pinned scoring rules, Debt-to-Income (DTI) and group-guarantee evaluations drift across branches.
3. **Manual Weekly Repayment Reconciliation:** Field repayments are collected on paper receipts and reconciled manually at the end of each week, delaying delinquency detection and increasing error rates.

### Three Core SAD Pillars

| Pillar | Architectural & Modeling Focus | Core Solution Mechanism |
| :--- | :--- | :--- |
| **1. Offline-First & Distributed Design** | Edge-caching mobile sync model for low/no-connectivity rural zones | Append-only local event outbox, client UUID `Idempotency-Key`, WebP media compression (`<= 500 KB`) + SHA-256 hash, idempotent REST sync |
| **2. Data & Process Modeling** | 3NF/BCNF relational integrity & automated underwriting BPMN | 12-table 3NF/BCNF schema (`tbl_borrowers`, `tbl_group_guarantees`, `tbl_collateral_assets`, `tbl_amortization_schedules`, `tbl_audit_logs`), To-Be BPMN with automated threshold gateways |
| **3. Patterns & Compliance** | Configurable credit scoring & regulatory auditability | GoF **Strategy**, **Observer**, **Factory**, and **Command-Outbox** patterns; deferred cryptographic Maker-Checker SoD (`maker_id != checker_id`); SHA-256 hash-chained audit ledger |

---

## 2. 16-Deliverable Index (`D1`–`D16`)

| ID | Deliverable | Phase / Ch. | Owner | Primary Artifact Location |
| :---: | :--- | :--- | :---: | :--- |
| **D1** | Problem Statement, Iceberg, 5 Whys & Rich Picture | Phase 1 (Ch. 1) | `M1` | [docs/01_phase1_discovery_srs_bpmn.md](docs/01_phase1_discovery_srs_bpmn.md) |
| **D2** | Stakeholder Power-Interest Matrix (6 Card 06 Actors) | Phase 1 (Ch. 2) | `M1` | [docs/01_phase1_discovery_srs_bpmn.md](docs/01_phase1_discovery_srs_bpmn.md) |
| **D3** | IEEE-Style SRS (`FR-01`..`FR-08` MoSCoW + `NFR-01`..`NFR-06`) | Phase 1 (Ch. 3) | `M1` | [docs/01_phase1_discovery_srs_bpmn.md](docs/01_phase1_discovery_srs_bpmn.md) |
| **D4** | As-Is Bottlenecks & To-Be Automated BPMN Diagrams | Phase 1 (Ch. 4) | `M2` | [docs/01_phase1_discovery_srs_bpmn.md](docs/01_phase1_discovery_srs_bpmn.md) |
| **D5** | Extended Use Case Specifications (`UC-01`..`UC-04`) | Phase 2 (Ch. 5) | `M3` | [docs/02_phase2_uml_erd.md](docs/02_phase2_uml_erd.md) |
| **D6** | UML Class Diagram & `ScoringStrategy` Hierarchy | Phase 2 (Ch. 6) | `M3` | [docs/02_phase2_uml_erd.md](docs/02_phase2_uml_erd.md) |
| **D7** | Behavioral UML Suite (`SD-01`, `AD-01`, `SM-01`) | Phase 2 (Ch. 6) | `M3` | [docs/02_phase2_uml_erd.md](docs/02_phase2_uml_erd.md) |
| **D8** | Normalized 12-Table 3NF/BCNF ERD & Data Dictionary | Phase 2 (Ch. 7) | `M4` | [docs/02_phase2_uml_erd.md](docs/02_phase2_uml_erd.md) |
| **D9** | System Architecture & Trade-Off Analysis | Phase 3 (Ch. 9) | `M5` | [docs/03_phase3_arch_api_security_cloud.md](docs/03_phase3_arch_api_security_cloud.md) |
| **D10** | GoF Design Patterns (Strategy, Observer, Factory, Command-Outbox) | Phase 3 (Ch. 10) | `M5` | [docs/03_phase3_arch_api_security_cloud.md](docs/03_phase3_arch_api_security_cloud.md) |
| **D11** | REST / OpenAPI 3.0 Contracts (Sync, Underwriting, Ledger) | Phase 3 (Ch. 11) | `M4` | [docs/03_phase3_arch_api_security_cloud.md](docs/03_phase3_arch_api_security_cloud.md) |
| **D12** | STRIDE Threat Model, RBAC, Deferred SoD & Hash-Chained Audit | Phase 3 (Ch. 12) | `M5` | [docs/03_phase3_arch_api_security_cloud.md](docs/03_phase3_arch_api_security_cloud.md) |
| **D13** | Multi-AZ Cloud Deployment Topology & DR Plan | Phase 3 (Ch. 13) | `M5` | [docs/03_phase3_arch_api_security_cloud.md](docs/03_phase3_arch_api_security_cloud.md) |
| **D14** | Master System Specification Document (`.docx`) | Phase 4 | `M6` | `Master_System_Specification_Topic6_MFI.docx` |
| **D15** | Interactive Offline-First Prototype & FastAPI Backend | Phase 4 | `M6` | `prototype/backend/` & `prototype/frontend/` |
| **D16** | 15-Minute Executive Defense Presentation (`.pptx`) | Phase 4 | `M6` | `presentation/MFI_Topic6_Executive_Defense.pptx` |

---

## 3. 6-Member Team Roles (`M1`–`M6`)

| Member | Role Title | Primary Chapter Scope | Core Deliverables & Governance Ownership |
| :---: | :--- | :--- | :--- |
| **M1** | Lead Systems Analyst | Chapters 1–3 | Problem Statement, Iceberg/5 Whys, Rich Picture, Power-Interest Matrix, IEEE SRS (`D1`–`D3`) |
| **M2** | Business Process Architect | Chapter 4 | As-Is & To-Be BPMN Diagrams for MFI Field & Automated Underwriting (`D4`) |
| **M3** | UML & Behavioral Modeler | Chapters 5–6 | Extended Use Cases, UML Class Diagram, Sequence/Activity/State-Machine Suite (`D5`–`D7`) |
| **M4** | Data & API Integration Engineer | Chapters 7 & 11 | 3NF/BCNF ERD, Data Dictionary, MFI Sync & Core Ledger REST/OpenAPI Contracts (`D8`, `D11`) |
| **M5** | Solutions, Security & Cloud Architect | Chapters 9, 10, 12, 13 | System Architecture, GoF Patterns, STRIDE/RBAC/Audit Threat Model, Cloud Deployment (`D9`, `D10`, `D12`, `D13`) |
| **M6** | UX, Prototype & QA/RTM Lead | Cross-Chapter & Phase 4 | Living RTM Governance, Weekly 10-Min Gate Master, Hybrid Demo/Prototype, Master Spec & Deck (`D14`–`D16`) |

---

## 4. Quickstart Commands

### 4.1 Run the Live FastAPI Backend + Offline-First Web UI

```bash
uvicorn prototype.backend.app:app --port 8000
```

Open `http://127.0.0.1:8000` in your browser to access the Offline-First MFI Web Application and run the **"MFI Loan in 3 Acts"** tour:
- **Act 1 (Field Edge):** Capture Borrower KYC, Solidarity Group quorum, and WebP-compressed collateral photo offline, then sync idempotently (including **Replay Same Sync 10x**).
- **Act 2 (Underwriting & Maker-Checker):** Hot-swap `ScoringStrategy` (`StandardDTI`, `GroupGuaranteeDTI`, `SeasonalCashFlowDTI`), verify HTTP `403` Maker-Checker SoD enforcement, and generate a dynamic amortization schedule (`flat`, `declining`, `seasonal`).
- **Act 3 (Repayment & Central Bank Audit):** Capture offline repayments, run Auto-Reconcile Batch, verify the SHA-256 hash chain, and test tamper detection.
- **Settings & Dark Mode:** Open the **Settings** drawer (`Light` / `Dark` / `System` Midnight Forest WCAG AA theme, WebP quality slider, Auto-Sync toggle, and Ed25519 device identity).

### 4.2 Run Automated Test Suite (`TC-01`–`TC-10`)

```bash
pytest
```

### 4.3 Verify Living Requirements Traceability Matrix (RTM)

```bash
python rtm/verify_rtm.py
```

### 4.4 Rebuild Executive Deliverables (`.docx` & `.pptx`)

```bash
# Rebuild Master System Specification (.docx)
python scripts/build_master_spec_docx.py

# Capture live Light & Dark Mode UI screenshots (Playwright)
python presentation/capture_app_screenshots.py

# Rebuild 20-slide Animated & Interactive Executive Defense Deck (.pptx) & verify OOXML
python presentation/build_deck.py
python presentation/verify_pptx_xml.py
```

---

## 5. Repository Structure

```text
/
├── README.md                              # Project overview, deliverable index & quickstart
├── SDLC_Execution_Blueprint.md            # 8-week Hybrid RUP + Agile governance blueprint
├── docs/
│   ├── 01_phase1_discovery_srs_bpmn.md    # Phase 1: D1–D4 (Discovery, Stakeholders, SRS, BPMN)
│   ├── 02_phase2_uml_erd.md               # Phase 2: D5–D8 (Use Cases, UML, 12-Table 3NF/BCNF ERD)
│   └── 03_phase3_arch_api_security_cloud.md # Phase 3: D9–D13 (Arch, GoF, OpenAPI, STRIDE, Cloud)
├── diagrams/                              # Mermaid sources & rendered PNG diagrams
├── specs/openapi/                         # OpenAPI 3.0 YAML specification
├── prototype/
│   ├── backend/                           # FastAPI application, Strategy engine, SQLite/hash chain
│   └── frontend/                          # Offline-First WCAG 2.1 AA web client
├── tests/                                 # Automated pytest suite (TC-01..TC-10)
├── rtm/                                   # living_rtm.csv & verify_rtm.py
├── masterdoc/                             # Master System Specification (.docx) builder
└── presentation/                          # 15-Minute Executive Defense (.pptx) builder & notes
```

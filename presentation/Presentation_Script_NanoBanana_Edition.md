# Presentation Script — Offline-First Microfinance Loan System (MFI)
**Edition:** Nano Banana Editorial Edition (`MFI_Topic6_NanoBanana_Edition.pptx`)  
**Course:** Advanced System Analysis & Design (MSIT Y2 S1) — Topic Card 06  
**Format:** 14:30 Main Defense (15 Slides, 6 Speakers `M1`–`M6`) + 5:00 Panel Q&A (5 Backup Slides `Slides 16–20`)  
**Delivery Rule:** Speak at ~130–140 words per minute. Pause 1 second after every slide advance so the native PowerPoint transition and entrance build complete cleanly before speaking.

---

## 1. Six-Speaker Pacing & Rubric Alignment (`0:00–14:30`)

| Time Window | Duration | Slide(s) | Speaker | Section & Action Title Focus | Rubric Pillar (Weight) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `0:00–0:30` | `0:30` | Slide 1 | **M1** — Lead & PM | Hero Cover: Offline-First Microfinance Loan System (MFI) | Problem & Scope (20%) |
| `0:30–1:30` | `1:00` | Slide 2 | **M1** — Lead & PM | Paper Capture Costs 10 Days, 18% Risk Drift, and Blind Recon | Problem & Scope (20%) |
| `1:30–2:30` | `1:00` | Slide 3 | **M1** — Lead & PM | Six Card 06 Stakeholders Anchor Our Offline-to-Regulator Ecosystem | Problem & Scope (20%) |
| `2:30–3:30` | `1:00` | Slide 4 | **M1** — Lead & PM | Eight MoSCoW Requirements & Six Hard SLAs Lock Scope | Problem & Scope (20%) |
| `3:30–4:45` | `1:15` | Slide 5 | **M2** — Process & BPMN | As-Is BPMN Exposes Three Quantified Paper Bottlenecks | Process & Req Modeling (20%) |
| `4:45–6:00` | `1:15` | Slide 6 | **M2** — Process & BPMN | To-Be BPMN Cuts Turnaround 80% via Edge Sync & Gateways | Process & Req Modeling (20%) |
| `6:00–6:45` | `0:45` | Slide 7 | **M3** — Domain & UML | UML Class Model Isolates Pluggable `ScoringStrategy` Rules | Process & Req Modeling (20%) |
| `6:45–7:30` | `0:45` | Slide 8 | **M3** — Domain & UML | State-Machine Enforces `maker_id != checker_id` Before Approval | Process & Req Modeling (20%) |
| `7:30–9:00` | `1:30` | Slide 9 | **M4** — Data & 3NF | 12-Table 3NF/BCNF Schema Enforces Integrity in SQL | System Design & Architecture (25%) |
| `9:00–10:00` | `1:00` | Slide 10 | **M5** — Architect & Sec | Three-Tier Edge-Sync Architecture Balances Speed & Governance | System Design & Architecture (25%) |
| `10:00–11:00` | `1:00` | Slide 11 | **M5** — Architect & Sec | Four GoF Patterns Power 15 Contract-First OpenAPI Endpoints | System Design & Architecture (25%) |
| `11:00–12:00` | `1:00` | Slide 12 | **M5** — Architect & Sec | Cryptographic SoD & Multi-AZ Cloud Deliver <5m RPO | System Design & Architecture (25%) |
| `12:00–13:00` | `1:00` | Slide 13 | **M6** — QA & Demo | Three-Act Live Demo Proves 100% Living RTM Closure | Live Demo & Testing (20%) |
| `13:00–14:00` | `1:00` | Slide 14 | **M6** — QA & Demo | Prototype Peek View: Live Offline-First Operations Console | Live Demo & Testing (20%) |
| `14:00–14:30` | `0:30` | Slide 15 | **M6** — QA & Demo | Faster Rural Credit. Zero Compliance Compromise. | Delivery & Presentation (15%) |
| `15:00–20:00` | `5:00` | Slides 16–20 | **All (`M1`–`M6`)** | Panel Q&A Backup Slides (`Q&A 1`–`Q&A 5`) | Defense Q&A |

---

## 2. Main Defense Script (Slides 1–15, `0:00–14:30`)

### Slide 1 — Hero Cover (`0:00–0:30` | Duration: `0:30` | Speaker: **M1**)
- **Visual & Transition Cue:** Slide 1 opens with the Nano Banana editorial cover artwork (`nb_01_hero_cover.png`) and fades in the 6-member team roster table (`M1`–`M6`).
- **Stage Cue:** Stand center-left, make eye contact with the evaluation panel, and gesture briefly toward the roster table as you introduce the team.

> **M1 (Verbatim):**  
> "Good morning, esteemed panel. We are presenting our Advanced System Analysis and Design defense for Topic Card 06: the **Offline-First Microfinance Loan System**.  
> Microfinance institutions serve rural borrowers where cellular connectivity drops mid-intake, yet regulators demand strict segregation of duties and zero-loss audit trails.  
> Over the next fourteen minutes and thirty seconds, our six-person team—covering Product Scope, BPMN Process Engineering, UML Domain Modeling, 3NF Data Architecture, Cloud Security, and Live QA Verification—will walk you from root-cause analysis to a verified working prototype. Let us begin with the problem."

---

### Slide 2 — Problem Root Cause & Impact (`0:30–1:30` | Duration: `1:00` | Speaker: **M1**)
- **Visual & Transition Cue:** Advance to Slide 2 (`nb_02_problem_bottleneck.png` alongside the Iceberg Impact & 5-Whys breakdown). Pause 1 second for the build.
- **Gesture Cue:** Point to the editorial bottleneck illustration on the left, then sweep to the three quantified metrics on the right.

> **M1 (Verbatim):**  
> "Paper capture costs a microfinance institution three measurable failures: **a 10-day loan turnaround**, **18% risk-scoring drift**, and **blind end-of-month reconciliation**.  
> Look at the iceberg on screen. Above the waterline, branch managers only see slow loan approvals. Below the waterline, our Five Whys analysis traced why: field officers collect paper dossiers and heavy camera photos in zero-signal villages, re-type them days later at the branch, and apply inconsistent spreadsheet formulas without an immutable audit trail.  
> By the time head office reconciles repayments, duplicate client records and unverified overrides have already entered the ledger. Replacing paper with a generic online web form fails in rural zones—the system must be **offline-first by design**."

---

### Slide 3 — Stakeholder Ecosystem (`1:30–2:30` | Duration: `1:00` | Speaker: **M1**)
- **Visual & Transition Cue:** Advance to Slide 3 (`nb_03_ecosystem_isometric.png` + Power-Interest Matrix).
- **Gesture Cue:** Trace the four quadrants of the Power-Interest grid from high-power/high-interest down to keep-informed.

> **M1 (Verbatim):**  
> "To bound the system cleanly, we mapped all **six Topic Card 06 stakeholders** across an offline-to-regulator ecosystem, shown in this isometric architecture and Power-Interest matrix.  
> In the **Manage Closely** quadrant sit our **Credit Committee** and **Branch Risk Managers**, who hold approval authority and enforce policy limits. In **Keep Satisfied**, our **Central Bank Regulators** and external auditors require tamper-evident logs and strict maker-checker proof.  
> In **Keep Informed**, **Field Loan Officers** need sub-second mobile capture in zero-signal zones, while **Rural Borrowers**—our ultimate beneficiaries—need transparent schedules and fair, explainable scoring. Every requirement we locked traces directly to these six actors."

---

### Slide 4 — MoSCoW Requirements & SLAs (`2:30–3:30` | Duration: `1:00` | Speaker: **M1**)
- **Visual & Transition Cue:** Advance to Slide 4 (`FR-01`–`FR-08` MoSCoW matrix and `NFR-01`–`NFR-06` hard SLAs).
- **Handoff Cue:** Step back cleanly after the final sentence and nod toward `M2`.

> **M1 (Verbatim):**  
> "We locked scope using **eight functional requirements (`FR-01` to `FR-08`)** prioritized via MoSCoW and backed by **six non-negotiable SLAs (`NFR-01` to `NFR-06`)**.  
> Our Must-Haves cover offline client intake with WebP photo compression, idempotent edge synchronization, deterministic credit scoring, enforced maker-checker underwriting, automated repayment schedules, and immutable audit logging.  
> Every SLA is measurable: **under 200 milliseconds** for offline local save, **under 50 kilobytes** per compressed KYC image, **zero duplicate submissions** via UUIDv4 idempotency keys, and **100% enforcement** of `maker_id != checker_id`.  
> Now I will hand over to **M2** to show how our BPMN redesign eliminates the paper bottlenecks."

---

### Slide 5 — As-Is BPMN Bottleneck Analysis (`3:30–4:45` | Duration: `1:15` | Speaker: **M2**)
- **Visual & Transition Cue:** Advance to Slide 5 (`fig2a_as_is_bpmn.png` + `zoom_bpmn_bottleneck.png`). Pause 1 second for the zoom callout to settle.
- **Gesture Cue:** Highlight the three red bottleneck badges in the zoomed BPMN inset.

> **M2 (Verbatim):**  
> "Thank you, M1. Before designing software, we modeled the **As-Is BPMN process** across four swimlanes—Field Officer, Branch Clerk, Credit Committee, and Finance.  
> In the zoomed inset, you can see **three quantified paper bottlenecks**. First, **48 hours** are lost just physically transporting paper folders and raw multi-megabyte photos from villages back to the branch. Second, **36 hours** are consumed by manual re-keying and spreadsheet scoring, where 18% of applications suffer formula drift or missing KYC fields. Third, **another 48 to 96 hours** stall in manual email or paper sign-offs without automated Segregation of Duties checks.  
> Combined, a routine rural loan takes **10 business days**—long enough for borrowers to turn to predatory informal lenders."

---

### Slide 6 — To-Be BPMN Redesign (`4:45–6:00` | Duration: `1:15` | Speaker: **M2**)
- **Visual & Transition Cue:** Advance to Slide 6 (`fig2b_to_be_bpmn.png`).
- **Handoff Cue:** Gesture across the horizontal sync flow from left (Edge) to right (Finance), then turn to `M3`.

> **M2 (Verbatim):**  
> "Our **To-Be BPMN** cuts end-to-end turnaround by **80%—from 10 days down to under 48 hours**—using edge synchronization and deterministic gateways.  
> At the left, the Field Officer captures borrower KYC and compresses ID photos client-side into lightweight WebP payloads in under 200 milliseconds, queuing an idempotent packet locally. The moment 3G or Wi-Fi returns, the Edge Sync Gateway validates the UUIDv4 key and deduplicates retries automatically.  
> Next, the **Rule-Based Scoring Gateway** evaluates the borrower deterministically in milliseconds and routes the dossier straight to the Underwriting Queue. Only the Credit Committee Checker—who is strictly distinct from the Maker—can trigger disbursement, emitting an immutable ledger event.  
> **M3** will now walk through the UML domain and state-machine guarantees behind these gateways."

---

### Slide 7 — UML Domain & Class Model (`6:00–6:45` | Duration: `0:45` | Speaker: **M3**)
- **Visual & Transition Cue:** Advance to Slide 7 (`fig3_uml_class.png` + `UC-01`–`UC-04` summary).
- **Gesture Cue:** Point directly to the `ScoringStrategy` interface and concrete strategy subclasses in the UML diagram.

> **M3 (Verbatim):**  
> "Thank you, M2. Translating our four core use cases (`UC-01` through `UC-04`) into object-oriented design, our **UML Class Model** isolates volatile business rules behind a clean **`ScoringStrategy` interface**.  
> Rather than hardcoding credit weights inside the `LoanApplication` entity, each `CreditScoreRecord` binds to a versioned strategy implementation—such as `RuralMicrobizScoringV1`—and records the exact `rule_version` alongside the input features.  
> Meanwhile, `Borrower`, `LoanApplication`, `RepaymentSchedule`, and `AuditEvent` maintain strict ownership boundaries so regulatory policy updates never require schema rewrites or break historical loan audits."

---

### Slide 8 — Loan Lifecycle State-Machine (`6:45–7:30` | Duration: `0:45` | Speaker: **M3**)
- **Visual & Transition Cue:** Advance to Slide 8 (`fig5_loan_statemachine.png` + `zoom_sod_state.png`).
- **Handoff Cue:** Point to the guard condition on the `UNDER_REVIEW -> APPROVED` transition, then hand off to `M4`.

> **M3 (Verbatim):**  
> "To prevent unauthorized approvals or skipped reviews, every loan obeys this **deterministic Finite State Machine**.  
> A dossier moves from `DRAFT` to `SYNCED`, into `SCORED` and `UNDER_REVIEW`. Look closely at the zoomed guard condition between `UNDER_REVIEW` and `APPROVED`: the transition is **mathematically blocked** unless `maker_id != checker_id` and a valid `CreditScoreRecord` exists.  
> Self-approval is not merely discouraged in the UI—it is rejected at the domain and API boundary with an HTTP `403 Forbidden` and logged as a security audit event.  
> **M4** will now show how we enforce these same invariants down at the relational database layer."

---

### Slide 9 — 12-Table 3NF/BCNF Data Architecture (`7:30–9:00` | Duration: `1:30` | Speaker: **M4**)
- **Visual & Transition Cue:** Advance to Slide 9 (`zoom_erd_guarantees.png` + 3NF/BCNF integrity table).
- **Gesture Cue:** Emphasize the four SQL integrity guarantees on screen (`CHECK`, `UNIQUE`, Foreign Keys, Append-Only Trigger).
- **Handoff Cue:** Step aside and invite `M5` forward.

> **M4 (Verbatim):**  
> "Thank you, M3. Application code can have bugs, so our **12-table 3NF/BCNF schema** enforces financial and compliance integrity directly in SQL.  
> First, **Zero-Drift Normalization**: borrower profiles, loan applications, scoring records, repayment installments, and audit events live in separate normalized tables—eliminating update anomalies and partial writes.  
> Second, **Idempotent Edge Sync**: `loan_applications.client_uuid` carries a database-level `UNIQUE` constraint, guaranteeing that flaky rural retries never create duplicate loans.  
> Third, **Relational Segregation of Duties**: `CHECK (maker_id != checker_id)` is enforced inside the database engine itself, so even a direct SQL write cannot bypass maker-checker separation.  
> Fourth, **Immutable Audit Trail**: `audit_events` is protected by an append-only SQL trigger that rejects `UPDATE` and `DELETE` operations, preserving cryptographic chain hashes for regulators.  
> **M5** will now present the three-tier architecture and GoF patterns that bring this schema to life."

---

### Slide 10 — Three-Tier Edge-Sync Architecture (`9:00–10:00` | Duration: `1:00` | Speaker: **M5**)
- **Visual & Transition Cue:** Advance to Slide 10 (`nb_04_offline_sync_arch.png` + 3 architectural trade-off cards).
- **Gesture Cue:** Move left-to-right across the Nano Banana three-tier architectural flow: Edge Device -> Sync Gateway -> Core Ledger.

> **M5 (Verbatim):**  
> "Thank you, M4. Our **Three-Tier Edge-Sync Architecture** deliberately balances rural field speed with central governance across three explicit trade-offs.  
> On **Tier 1—the Field Edge**, we chose browser-native IndexedDB paired with client-side WebP compression instead of requiring a native app store binary. Field officers get sub-200ms saves and 12.3-kilobyte ID photos over zero-install HTTPS.  
> On **Tier 2—the Sync & API Gateway**, we chose **UUIDv4 idempotent replay** over complex distributed two-phase commit locks, allowing mobile devices to reconnect asynchronously without holding server connections open.  
> On **Tier 3—the Core Ledger**, we chose a modular monolith backed by strict 3NF SQL transactions over premature microservices, ensuring ACID consistency across scoring, approval, and repayment generation."

---

### Slide 11 — GoF Patterns & Contract-First OpenAPI (`10:00–11:00` | Duration: `1:00` | Speaker: **M5**)
- **Visual & Transition Cue:** Advance to Slide 11 (Four GoF Patterns grid + 15 Contract-First OpenAPI 3.0.3 endpoints).
- **Gesture Cue:** Count off the four patterns cleanly (`Strategy`, `Factory`, `Observer`, `Command/Outbox`).

> **M5 (Verbatim):**  
> "Inside the FastAPI service layer, **four Gang-of-Four patterns** structure our **15 contract-first OpenAPI 3.0.3 endpoints**.  
> First, **`Strategy`** decouples our deterministic credit-scoring rules so new agricultural or micro-retail policies swap in without touching controller logic.  
> Second, **`Factory`** constructs standardized annuity and flat-rate `RepaymentSchedule` installments the instant a loan is approved.  
> Third, **`Observer`** decouples domain transitions from side effects—every state change emits a structured `AuditEvent` automatically.  
> Fourth, **`Command / Outbox`** wraps each offline field submission as a self-contained, retry-safe command packet with deterministic conflict detection. Every endpoint is strictly typed and schema-validated before execution."

---

### Slide 12 — Security & Multi-AZ Cloud Topology (`11:00–12:00` | Duration: `1:00` | Speaker: **M5**)
- **Visual & Transition Cue:** Advance to Slide 12 (`nb_05_crypto_security.png` + `fig7_cloud_architecture.png`).
- **Handoff Cue:** Point to the cryptographic chain shield, then the Multi-AZ cloud diagram, and hand over to `M6`.

> **M5 (Verbatim):**  
> "Security and resilience are built into every layer. Each `AuditEvent` computes a **SHA-256 hash chained to the previous event**, making post-hoc log tampering mathematically detectable during regulator inspections. Role-Based Access Control enforces separate JWT scopes for `FieldOfficer`, `CreditChecker`, and `Auditor`.  
> In production deployment, shown on the right, TLS-terminated traffic enters an active-active Multi-AZ API tier backed by synchronous primary-standby database replication and encrypted off-site snapshots—delivering a **Recovery Point Objective under 5 minutes** and **Recovery Time Objective under 15 minutes**.  
> Now **M6** will prove these guarantees end-to-end with our live prototype verification."

---

### Slide 13 — 3-Act Live Demo & RTM Verification (`12:00–13:00` | Duration: `1:00` | Speaker: **M6**)
- **Visual & Transition Cue:** Advance to Slide 13 (3-Act Live Demo flow + `TC-01`–`TC-10` / `14/14` Living RTM closure).
- **Gesture Cue:** Walk through Act 1, Act 2, and Act 3 in sequence while pointing to the verified `10/10 pytest` and `14/14 RTM` badges.

> **M6 (Verbatim):**  
> "Thank you, M5. We did not stop at diagrams—we built the working FastAPI, SQLite 3NF, and offline-first web prototype, verified by **10 automated end-to-end tests** and **14-of-14 Living Requirements Traceability Matrix closure**.  
> Our validation runs in **three acts**:  
> In **Act 1 — Offline Field Capture**, the officer disconnects from the network, captures a borrower dossier, compresses a KYC ID image to **12.3 kilobytes WebP**, and queues it locally in IndexedDB.  
> In **Act 2 — Idempotent Sync & Scoring**, connectivity resumes; replaying the exact same UUIDv4 packet twice returns the original record with zero duplicates, and our `ScoringStrategy` computes a **5/3 quorum decision** deterministically.  
> In **Act 3 — SoD Rejection & Approval**, when the same Maker attempts to approve their own loan, the server blocks it with **HTTP `403 Forbidden`** and logs the violation; only a distinct Checker succeeds, generating the full repayment schedule."

---

### Slide 14 — Prototype Peek View (`13:00–14:00` | Duration: `1:00` | Speaker: **M6**)
- **Visual & Transition Cue:** Advance to Slide 14 (`app_01_field_edge_light.png` + `app_02_underwriting_sod_light.png`). Pause 1 second for both retina screenshots to build cleanly.
- **Gesture Cue:** Point first to the left screenshot (Offline Field Edge Capture & Sync Queue), then to the right screenshot (Underwriting Maker-Checker SoD Console).

> **M6 (Verbatim):**  
> "Here is a **live Peek View** of the actual running application captured directly from our Playwright verification suite.  
> On the left is the **Field Edge Capture Console**: notice the offline status indicator, the compressed **12.3-kilobyte WebP KYC preview**, and the persistent local sync queue ready for intermittent rural networks.  
> On the right is the **Underwriting & Segregation-of-Duties Console**: you can see the deterministic **5/3 scoring breakdown**, the immutable audit timeline, and the live **HTTP `403` Segregation-of-Duties guard** blocking self-approval while enabling an independent Checker to disburse with one click. Everything shown here runs against our real 12-table 3NF database."

---

### Slide 15 — Closing Impact & Panel Q&A Handoff (`14:00–14:30` | Duration: `0:30` | Speaker: **M6**)
- **Visual & Transition Cue:** Advance to Slide 15 (`nb_06_closing_impact.png` + Final Impact Scorecard).
- **Stage Cue:** All six team members step slightly forward into a unified line, facing the panel cleanly.

> **M6 (Verbatim):**  
> "To summarize our impact: we cut rural loan turnaround by **80%—from 10 days to under 48 hours**; we eliminated **18% manual scoring drift** through versioned deterministic strategies; and we achieved **100% SQL- and API-enforced Segregation of Duties** with **14-of-14 RTM traceability**.  
> **Faster rural credit. Zero compliance compromise.**  
> Thank you for your attention. Our team is now ready for your questions."

---

## 3. Live 3-Act Demo Click-by-Click Runbook (If Panel Requests Live Browser Walkthrough)

*Use this only if the panel asks to switch from Slide 14's Peek View to the live browser window (`http://127.0.0.1:8000`).*

1. **Pre-Flight Check (Before Entering Room):**
   - Start server: `uvicorn prototype.backend.main:app --host 127.0.0.1 --port 8000`
   - Confirm `pytest -v prototype/tests/test_mfi_e2e.py` passes (`10 passed`).
2. **Act 1 — Offline Field Capture (`M6`):**
   - Open Field Edge tab -> Toggle **Simulate Offline** -> Enter Borrower Name, National ID, Loan Amount (`$1,200`), Tenor (`12 months`), and attach sample ID image -> Click **Save to Edge Queue**.
   - Point out **<200ms local save** and **~12.3 KB WebP** badge in the queue card.
3. **Act 2 — Idempotent Sync & Scoring (`M6`):**
   - Toggle **Online** -> Click **Sync Queued Packets** -> Click **Sync** a second time to show idempotent replay (`duplicate prevented`, same `loan_id` returned) -> Point to the computed **`5/3` quorum score**.
4. **Act 3 — SoD Rejection & Checker Approval (`M6`):**
   - Switch to Underwriting Console -> Attempt **Approve** using the original Maker profile -> Show the **HTTP `403 Forbidden` SoD violation banner** and new `audit_events` entry -> Switch to distinct **Checker** profile -> Click **Approve & Generate Schedule** -> Show the 12-row `RepaymentSchedule` and chained SHA-256 audit hash.

---

## 4. Panel Q&A Backup Scripts (Slides 16–20, `15:00–20:00`)

*Advance directly to the matching backup slide (`Slides 16–20`) whenever a panelist asks a deep-dive question.*

### Slide 16 — `Q&A 1`: Idempotent Sync & Conflict Resolution (Lead: **M5**, Support: **M4**)
> **Panel Trigger:** *"What happens if a field officer's phone loses signal mid-sync and retries, or two officers edit the same borrower?"*  
> **M5 (Verbatim):**  
> "Great question—let us jump to **Backup Slide 16**. Every mobile submission generates a client-side **UUIDv4 `client_uuid`** before leaving IndexedDB. On the server, `loan_applications.client_uuid` has a **`UNIQUE` SQL constraint**. If the network drops after the server commits but before the phone receives the `201 Created` ACK, the retry sends the exact same `client_uuid`, hits our idempotency check, and returns the already-created `loan_id` with HTTP `200`—zero duplicate loans. For concurrent borrower edits, we enforce optimistic concurrency via `version` row checks and server-wins timestamps on conflict, surfacing any diff in the Sync Conflict Drawer."

---

### Slide 17 — `Q&A 2`: Credit Scoring Strategy Versioning & Drift Prevention (Lead: **M3**, Support: **M5**)
> **Panel Trigger:** *"How do you prevent historical loans from breaking when the Credit Committee changes scoring rules?"*  
> **M3 (Verbatim):**  
> "On **Backup Slide 17**, you can see how our **`ScoringStrategy` pattern** solves policy evolution. Every concrete strategy carries an immutable **`rule_version`** string—such as `v1.0-rural-microbiz`. When a loan is scored, `credit_score_records` stores both the `rule_version` and a JSON snapshot of the input features and weighted breakdown. Updating policy simply registers `v1.1` in the Strategy registry for new applications—historical audits can always replay and explain why a past loan received its exact `5/3` quorum score."

---

### Slide 18 — `Q&A 3`: Deferred Offline Segregation of Duties (Lead: **M4**, Support: **M5**)
> **Panel Trigger:** *"If a Maker submits a loan offline, how do you guarantee they cannot tamper with the local state to become the Checker?"*  
> **M4 (Verbatim):**  
> "As shown on **Backup Slide 18**, **authorization never happens offline**. The offline edge device only holds `FieldOfficer` capture permissions to create `DRAFT` packets—it has zero approval authority. When synced, the server authenticates the JWT role and enforces **`CHECK (maker_id != checker_id)` inside the 3NF SQLite/PostgreSQL schema** as well as in the FastAPI domain guard. Even if a local client payload tried to spoof `checker_id`, the server overwrites actor identity from the verified JWT and returns **HTTP `403 Forbidden`** while writing an immutable `SOD_VIOLATION` record to `audit_events`."

---

### Slide 19 — `Q&A 4`: Client-Side WebP Compression vs. 3NF Blob Separation (Lead: **M4**, Support: **M6**)
> **Panel Trigger:** *"Why store KYC images as WebP metadata instead of raw BLOBs inside the 3NF loan table?"*  
> **M4 (Verbatim):**  
> "Let us look at **Backup Slide 19**. Rural 2G/3G links choke on 4-to-8 megabyte smartphone photos. By compressing KYC images on an HTML5 Canvas to **WebP under 50 KB**—our prototype measured **12.3 KB**—payloads shrink by over 95%. Architecturally, we store binary objects in dedicated document storage and keep only the **`media_uri`, `sha256_checksum`, and `byte_size`** inside the normalized `kyc_documents` table. That keeps our 3NF core tables lean for fast indexing while preserving cryptographic tamper detection."

---

### Slide 20 — `Q&A 5`: 8-Week Implementation Roadmap & Quality Gates (Lead: **M1**, Support: **M6**)
> **Panel Trigger:** *"Is an 8-week rollout realistic for a microfinance institution, and what are your release gates?"*  
> **M1 (Verbatim):**  
> "**Backup Slide 20** details our 8-week delivery roadmap across four gated sprints. Weeks 1–2 lock the 3NF schema, OpenAPI contract, and CI harness; Weeks 3–4 deliver offline IndexedDB capture and WebP compression; Weeks 5–6 implement `ScoringStrategy`, Maker-Checker SoD, and repayment scheduling; and Weeks 7–8 execute full Playwright E2E, security hardening, and pilot UAT. No sprint advances without **100% `pytest` E2E pass**, **zero `ruff`/`tsc` errors**, and **14/14 Living RTM closure**."

---

## 5. Pre-Defense Rehearsal Checklist

- [ ] **Deck File Verified:** Open `presentation/MFI_Topic6_NanoBanana_Edition.pptx` in Microsoft PowerPoint (Desktop) and test Slide Show (`F5`) to confirm smooth native transitions and entrance builds on Slides 1–20.
- [ ] **Zero Legacy Artifacts:** Confirm zero mentions of external bank names, zero artificial navigation buttons, and light-mode executive visual consistency across all 20 slides.
- [ ] **Timing Drill:** Run one full 6-speaker timed rehearsal with a stopwatch: `M1` ends by `3:30`, `M2` by `6:00`, `M3` by `7:30`, `M4` by `9:00`, `M5` by `12:00`, `M6` by `14:30`.
- [ ] **Live Fallback Ready:** Keep `http://127.0.0.1:8000` running in a background tab in case the panel requests a live click-through after Slide 14.
- [ ] **Backup Slide Hotkeys:** Memorize slide numbers `16`–`20` (`16 + Enter` through `20 + Enter` in PowerPoint Presenter View) for instant Q&A jumps.

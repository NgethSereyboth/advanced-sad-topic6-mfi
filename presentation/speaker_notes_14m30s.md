# 15-Minute Executive Defense Speaker Script (14:30 Target + 0:30 Buffer)

> **Topic:** Topic Card 06 — Offline-First Microfinance Loan System (MFI)  
> **Deck:** [MFI_Topic6_Executive_Defense.pptx](file:///f:/Project/MSIT/Y2/semester%201/Course%20Material_Advaced%20SAD/Assignment/presentation/MFI_Topic6_Executive_Defense.pptx) (19 Slides: 14 Main + 5 Backup Q&A)  
> **Total Pacing:** `14:30` main presentation + `0:30` transition buffer before `15:00` cap, followed by `5:00` Panel Q&A.

---

## Run-of-Show Pacing Summary

| Slides | Time Window | Duration | Speaker | Focus |
| :--- | :--- | :---: | :--- | :--- |
| **S1** | `0:00 – 0:30` | `0:30` | **M1** | Title, Topic Card 06 Context & 6-Member Team Roles |
| **S2** | `0:30 – 1:30` | `1:00` | **M1** | Pain Points, Iceberg / 5 Whys & Rich Picture |
| **S3** | `1:30 – 2:30` | `1:00` | **M1** | Stakeholder Power-Interest Matrix (6 Card 06 Actors) |
| **S4** | `2:30 – 3:30` | `1:00` | **M1** | IEEE SRS: MoSCoW `FR-01`..`FR-08` & `NFR-01`..`NFR-06` |
| **S5** | `3:30 – 4:45` | `1:15` | **M2** | As-Is BPMN & Red Bottlenecks |
| **S6** | `4:45 – 6:00` | `1:15` | **M2** | To-Be BPMN, Green Gateways & KPI Delta |
| **S7** | `6:00 – 6:45` | `0:45` | **M3** | UML Class Diagram & `ScoringStrategy` |
| **S8** | `6:45 – 7:30` | `0:45` | **M3** | Loan Lifecycle State-Machine (`SM-01`) & SoD Guards |
| **S9** | `7:30 – 9:00` | `1:30` | **M4** | Core 3NF/BCNF ERD Zoom-In (Guarantees, Collateral, Schedules) |
| **S10** | `9:00 – 10:00` | `1:00` | **M5** | Edge-Sync Architecture & Trade-Off Decisions |
| **S11** | `10:00 – 11:00` | `1:00` | **M5** | GoF Design Patterns & OpenAPI 3.0 Contracts |
| **S12** | `11:00 – 12:00` | `1:00` | **M5** | STRIDE Security, Deferred SoD & Multi-AZ Cloud Topology |
| **S13** | `12:00 – 14:00` | `2:00` | **M6** | Live Hybrid Demo ("MFI Loan in 3 Acts") + `TC-01`..`TC-10` & Living RTM |
| **S14** | `14:00 – 14:30` | `0:30` | **M6** | Key Impact Takeaways & Q&A Handoff |
| **S15–S19** | `Q&A` | `5:00` | **Panel** | 5 Backup Defense Slides (Sync, Strategy, SoD, WebP/3NF, 8-Wk Gates) |

---

## Detailed Speaker Script & Handoffs

### Slide 1 — `0:00 – 0:30` (0:30) | **M1 (Lead Systems Analyst)**
Good morning, panel. We are presenting Topic Card 06: our Offline-First Microfinance Loan System (MFI), engineered across an 8-week Hybrid RUP and Weekly Agile cadence covering all 16 SAD deliverables.

Our solution targets three core pillars: resilient offline-first edge synchronization for rural field officers, 3NF/BCNF relational integrity with automated BPMN underwriting, and Strategy/Rules credit scoring backed by cryptographic Maker-Checker Segregation of Duties.

As shown on screen, each of our six specialists—M1 through M6—owns a distinct vertical slice of the SDLC and will walk you through our 14-minute-30-second defense, ending with a live 3-Act hybrid prototype demonstration. Let's begin with the rural microfinance problem context and root-cause analysis.

---

### Slide 2 — `0:30 – 1:30` (1:00) | **M1 (Lead Systems Analyst)**
Rural microfinance branches face three acute operational bottlenecks: a 10-day approval delay caused by paper KYC and manual branch re-entry, inconsistent Debt-to-Income scoring across branches, and manual end-of-week repayment reconciliation.

Applying the Iceberg Model and 5 Whys reveals that the root cause is not staff inefficiency—it is a structural assumption that underwriting requires continuous branch connectivity. Because rural 3G drops frequently, field officers fall back to paper, creating duplicate records and un-auditable spreadsheet scoring.

Our Rich Picture maps these friction zones across rural borrowers, field officers, branch underwriters, treasury, and regulators, pointing directly to an offline-first edge architecture. Next, I'll examine how our six stakeholder groups shape the system's governance.

---

### Slide 3 — `1:30 – 2:30` (1:00) | **M1 (Lead Systems Analyst)**
Slide 3 maps all six Topic Card 06 stakeholders on a Power-Interest Matrix.

In the Manage Closely quadrant sit the Risk & Credit Committee, Finance/Treasury, and Branch Underwriters—who govern DTI policy, Maker-Checker approvals, and disbursements. Central Bank Regulators hold high power with periodic audit interest, requiring tamper-evident hash-chained logs. Meanwhile, Field Credit Officers and Rural Borrowers have high daily interest and drive our offline UX and sub-48-hour SLA.

The central stakeholder tension is speed versus compliance: field officers need instant offline capture, while regulators forbid single-user loan approval. We resolve this with deferred cryptographic Segregation of Duties. Now let's translate these stakeholder needs into formal MoSCoW functional and non-functional requirements.

---

### Slide 4 — `2:30 – 3:30` (1:00) | **M1 (Lead Systems Analyst)**
Our IEEE SRS locks seven Must-Have functional requirements—`FR-01` through `FR-07`—covering offline KYC and collateral capture, solidarity group quorum checks, Strategy DTI scoring, Maker-Checker SoD, dynamic amortization, automated repayment reconciliation, and Central Bank audit export, plus `FR-08` as a Should-Have.

Every NFR has a hard verification threshold: 14 days of offline endurance, zero duplicates across 100x sync replays, WebP payloads under 500 kilobytes, zero SoD bypasses, and a reduction in approval turnaround from 10 days to under 48 hours.

> **Handoff:** "With our requirements baselined, I'll hand over to **M2** to walk through our As-Is bottlenecks and To-Be BPMN process re-engineering."

---

### Slide 5 — `3:30 – 4:45` (1:15) | **M2 (Business Process Architect)**
Thank you, M1. Slide 5 presents our As-Is BPMN across four swimlanes: Rural Borrower, Field Credit Officer, Branch Underwriter, and Finance/Treasury.

We highlighted three red bottleneck zones. First, paper KYC and physical collateral photos force a physical trip back to the branch for manual re-entry, driving the 10-day approval delay. Second, branch underwriters calculate DTI using inconsistent local spreadsheets with zero rule-version traceability. Third, field repayments sit unrecorded in the central ledger until manual Friday reconciliation.

Now let's look at how our To-Be BPMN eliminates every one of these manual handoffs.

---

### Slide 6 — `4:45 – 6:00` (1:15) | **M2 (Business Process Architect)**
In our To-Be BPMN, green automation gateways replace every red bottleneck.

Field Credit Officers capture KYC, solidarity group consent, and compressed WebP collateral photos offline, receiving instant edge DTI pre-qualification. Upon connectivity, the sync engine replays append-only events idempotently, executes the authoritative Strategy DTI model, and routes loans through an XOR policy gateway—auto-approving low-risk loans or escalating grey-zone cases for Maker-Checker review. Finally, field repayments auto-reconcile against dynamic amortization schedules.

This cuts approval turnaround by 80%—from 10 days to under 48 hours—and eliminates manual Friday reconciliation.

> **Handoff:** "I'll now pass to **M3** to present our UML domain and behavioral models."

---

### Slide 7 — `6:00 – 6:45` (0:45) | **M3 (UML & Behavioral Modeler)**
Thank you, M2. Slide 7 shows our UML Class Diagram grounded in four fully dressed Extended Use Cases—`UC-01` through `UC-04`.

At the center is `LoanApplication`, composed with `CollateralAsset` and `AmortizationSchedule`, and linked to `SolidarityGroup` to enforce minimum guarantor quorum. Crucially, credit appraisal delegates to the `ScoringStrategy` interface, realized by `StandardDTI`, `GroupGuaranteeDTI`, and `SeasonalCashFlowDTI`. This lets the Risk & Credit Committee swap or version scoring models without touching mobile client code.

Next, let's see how loan states and Segregation of Duties are enforced dynamically.

---

### Slide 8 — `6:45 – 7:30` (0:45) | **M3 (UML & Behavioral Modeler)**
Slide 8 zooms into our Loan Lifecycle State-Machine, `SM-01`, which works alongside our Sequence and Activity diagrams.

A loan originates in `DraftOffline` with the Field Officer's Ed25519 Maker signature and cannot advance unless solidarity group quorum is met. Once synced and scored, low-risk loans below policy threshold transition to `AutoApproved`, while grey-zone or high-value loans enter `PendingChecker`.

Transitioning to `Disbursed` is strictly guarded by `maker_id != checker_id`—any same-user approval attempt is rejected with HTTP 403.

> **Handoff:** "I'll now hand over to **M4** to show how these domain invariants are persisted in our 3NF/BCNF database."

---

### Slide 9 — `7:30 – 9:00` (1:30) | **M4 (Data & API Integration Engineer)**
Thank you, M3. Slide 9 zooms into the core of our 12-table 3NF/BCNF Entity-Relationship Diagram.

We separated solidarity group attestations into `tbl_group_guarantees` to enforce joint-and-several liability and quorum without repeating columns. Scoring rule definitions live in `tbl_loan_strategies` and are pinned by version ID inside `tbl_credit_scores`, eliminating transitive dependencies and guaranteeing 100% score reproducibility.

To prevent relational database bloat from rural collateral photos, we compress images to WebP on the edge, store them in immutable object storage, and persist only the object URI and SHA-256 integrity hash in `tbl_collateral_assets`. Finally, `tbl_amortization_schedules`, `tbl_repayments`, `tbl_recon_batches`, and hash-chained `tbl_audit_logs` close the financial loop.

> **Handoff:** "I'll now hand over to **M5** for system architecture, design patterns, security, and cloud topology."

---

### Slide 10 — `9:00 – 10:00` (1:00) | **M5 (Solutions, Security & Cloud Architect)**
Thank you, M4. Slide 10 outlines our three-tier Edge-Sync Architecture.

On the left, the Field Officer's device operates fully offline using an encrypted SQLCipher store and an append-only event outbox, signing actions with an Ed25519 key. When 3G returns, the Sync Gateway validates UUID idempotency keys and SHA-256 media hashes before handing events to our modular MFI core services.

We made three deliberate trade-offs: append-only idempotent events over complex CRDTs to guarantee zero duplicate loans; WebP object storage over database BLOBs; and a modular monolith over microservices so loan approval, schedule generation, and audit logging share ACID transactions.

Next, let's examine our GoF design patterns and OpenAPI contracts.

---

### Slide 11 — `10:00 – 11:00` (1:00) | **M5 (Solutions, Security & Cloud Architect)**
Slide 11 connects our GoF design patterns directly to our OpenAPI 3.0 contracts.

We apply four patterns: Strategy for hot-swappable DTI scoring models, Observer to trigger hash-chained audit entries on every state change, Factory to build flat, declining, or seasonal amortization schedules, and Command-Outbox to serialize offline mutations safely.

On the right, our seven core REST endpoints under `/api/v1/mfi` enforce strict contract headers—`X-User-Role`, `X-User-Id`, `Idempotency-Key`, and `X-Device-Signature`—ensuring every API call is both idempotent and attributable. Next, let's review our STRIDE security controls and Multi-AZ cloud deployment.

---

### Slide 12 — `11:00 – 12:00` (1:00) | **M5 (Solutions, Security & Cloud Architect)**
Slide 12 summarizes our STRIDE threat model and Multi-AZ Cloud Topology.

To counter spoofing, tampering, and privilege escalation, field devices use SQLCipher AES-256 encryption and Ed25519 Maker signatures, while the server enforces `maker_id != checker_id` and chains every financial event into an immutable SHA-256 audit log.

Our Multi-AZ deployment places stateless API containers behind a TLS 1.3 WAF and load balancer across two availability zones, backed by a synchronous-standby PostgreSQL cluster and immutable object storage for WebP collateral and Central Bank audit exports.

> **Handoff:** "I'll now hand over to **M6** for our live 3-Act Hybrid Demo and Living RTM verification."

---

### Slide 13 — `12:00 – 14:00` (2:00) | **M6 (UX, Prototype & QA/RTM Lead)**
Thank you, M5. I will now run our live Hybrid Demo—"MFI Loan in 3 Acts"—running on our FastAPI backend and Offline-First web client.

- **Act 1 (0:40):** We switch to Offline Mode, capture borrower KYC, verify solidarity group quorum (`4/3`), compress a collateral photo to WebP under 500 kilobytes with a live SHA-256 hash, and hit **Replay Same Sync 10x**—proving zero duplicate bookings (`TC-01`, `TC-02`).
- **Act 2 (0:40):** We hot-swap the `ScoringStrategy` (`TC-03`), demonstrate a live HTTP 403 Segregation of Duties block when the Maker tries to self-approve (`TC-04`), then switch to Checker to disburse and generate a dynamic amortization schedule (`TC-05`).
- **Act 3 (0:40):** We capture an offline repayment, run automated reconciliation (`TC-06`), and trigger a simulated tamper attack on `tbl_audit_logs`—proving our SHA-256 hash chain catches it instantly (`TC-07`–`TC-10`). All ten test cases trace 100% in `rtm/living_rtm.csv`.

---

### Slide 14 — `14:00 – 14:30` (0:30) | **M6 (UX, Prototype & QA/RTM Lead)**
To summarize: our Topic Card 06 MFI architecture cuts rural loan approval turnaround by 80%—from 10 days to under 48 hours—eliminates branch DTI scoring drift through version-pinned Strategy rules, automates field repayment reconciliation, and enforces cryptographic Maker-Checker Segregation of Duties with a tamper-evident SHA-256 audit chain.

All 16 deliverables are complete and 100% traced in our Living RTM. We are right at 14 minutes and 30 seconds, and our team is ready for your questions.

---

## Backup Q&A Defense Talking Points (Slides 15–19)

1. **Slide 15 — Idempotent Sync (Lead: M4 / M5):** Every offline action writes to an append-only event log with a client-generated UUID `Idempotency-Key` and SHA-256 payload hash. Replaying the same sync batch 10x or 100x returns the cached response and produces exactly one loan record.
2. **Slide 16 — Strategy Pattern Versioning (Lead: M3 / M5):** Branches previously scored DTI inconsistently. `ScoringStrategy` lets the Risk & Credit Committee hot-swap models via `PUT /api/v1/mfi/strategies/active` without mobile redeployment, while pinning `strategy_version_id` in `tbl_credit_scores` for Central Bank audits.
3. **Slide 17 — Deferred Offline SoD (Lead: M5):** Field Officers sign locally with Ed25519 device keys as *Maker*; a separate Branch Underwriter or Risk Committee member co-signs online as *Checker* (`maker_id != checker_id`) before disbursement. Same-user attempts fail closed with HTTP 403.
4. **Slide 18 — WebP Media vs. 3NF (Lead: M4):** Collateral photos are compressed to WebP (`<= 500 KB`) on the edge via HTML5 Canvas and stored in immutable object storage; `tbl_collateral_assets` stores only `object_uri` and `sha256_hash`, preserving 3NF/BCNF.
5. **Slide 19 — 8-Week Gate Governance (Lead: M6):** We paired 4 RUP phase gates with 8 one-week Agile sprints and a fixed `3-3-3-1` 10-minute weekly gate review anchored by `rtm/living_rtm.csv`, ensuring zero unlinked artifacts.

# CCM MFI-DLMS — Complete Website Function Guide

**Cambodia Community Microfinance (CCM) · Microfinance Digital Loan Management System**

This document explains every screen, button, form, modal, frontend helper, and backend API endpoint in the live CCM MFI-DLMS web application (`ccm_system/`).

---

## 1. Quick Start & One-Click Launch

### One-Click Local Launch (Windows)
- **Double-click** `launch_ccm_website.bat` in the repository root, **or** run in PowerShell:
  ```powershell
  .\launch_ccm_website.ps1
  ```
- What the launcher does:
  1. Sets the working directory to the repository root.
  2. Verifies `python` is installed and checks `fastapi` + `uvicorn` (auto-installing from `prototype/backend/requirements.txt` if missing).
  3. Checks `http://127.0.0.1:8000/api/v1/ccm/health`. If already running, it opens the browser directly; otherwise, it launches `python -m uvicorn ccm_system.backend.app:app --host 127.0.0.1 --port 8000` in a dedicated window, waits for `/api/v1/ccm/health` to return HTTP 200, and opens `http://127.0.0.1:8000`.
- **Live URL:** `http://127.0.0.1:8000`

### Demo Accounts (Password: `ccm2026`)
| Username | Role | Lifecycle Role | Branch | Primary Responsibilities |
| :--- | :--- | :--- | :--- | :--- |
| `fco.sokha` | `field_officer` | `maker` | `BR-PP` | Origination, KYC, appraisal, offer/collateral, repayments, offline capture |
| `uw.dara` | `underwriter` | `checker` | `BR-PP` | CBC Bureau & AML screening, credit approval (SoD), monitoring, closure |
| `rcc.vanna` | `committee` | `checker` | `BR-PP` | Credit committee approval & credit policy rule updates (`dti_limit`, `dscr_min`) |
| `fin.bopha` | `finance` | `checker` | `BR-PP` | FLEXCUBE booking, disbursement & schedule generation, repayment reconciliation |
| `admin.kosal` | `admin` | `checker` | `BR-PP` | User management, credit rules, audit tamper simulation, demo database reset |
| `aud.nbc` | `auditor` | `readonly` | `BR-PP` | Read-only NBC portfolio reports & SHA-256 audit chain verification |

---

## 2. Global Header & Navigation Controls

Rendered by `header()` and `sidebar()` in `ccm_system/frontend/js/app.js`:

| Control | Element / Function | Behavior |
| :--- | :--- | :--- |
| **Online / Offline Pill** | `.pill` (`CCMApi.isOffline()`) | Displays `Online` or `Offline` depending on client-side offline simulation state. |
| **User Role Badge** | `.rolemeta` | Displays `full_name · role · lifecycle_role · branch_id` for the signed-in user. |
| **Language Toggle** | `#lang` (`CCM_I18N.set()`) | Switches UI workspace labels between English (`EN`) and Khmer (`KH`), persisted in `localStorage` (`ccm.lang`). |
| **Currency Toggle** | `#currency` (`money()`) | Switches all monetary amounts between `USD` (`$`) and `KHR` (`៛` at `4,100 KHR/USD`), persisted in `localStorage` (`ccm.currency`). |
| **Theme Toggle** | `#theme` | Toggles Light mode and Dark mode (`document.documentElement.dataset.theme = 'dark'`), persisted in `localStorage` (`ccm.theme`). |
| **Sign Out** | `#logout` (`CCMApi.logout()`) | Calls `POST /api/v1/ccm/auth/logout`, deletes server session rows, removes `ccm.token` from `localStorage`, and returns to the login screen. |
| **Sidebar Workspaces** | `[data-page]` (`NAV`) | Switches between the 8 workspaces: `dashboard`, `lifecycle`, `borrowers`, `accounts`, `offline`, `repayments`, `strategies`, `reports`. |

---

## 3. Authentication Screen

Rendered by `render()` when `user === null`:
- **Manual Sign-In (`#loginForm`)**: Submits `username` and `password` to `POST /api/v1/ccm/auth/login`, stores the bearer token in `localStorage['ccm.token']`, sets `user`, and calls `load()` + `render()`.
- **One-Click Demo Buttons (`.demo`)**: Populated from `GET /api/v1/ccm/auth/demo-users` (fallback list of all 6 demo usernames). Clicking any button calls `login(username, 'ccm2026')`.
- **Automatic Session Restore**: On page load, if `ccm.token` exists in `localStorage`, calls `GET /api/v1/ccm/auth/me` to restore the active session.

---

## 4. Workspace-by-Workspace Function Guide

### Workspace 1: Dashboard (`dashboard()`)
Loaded via `GET /api/v1/ccm/dashboard/stats`:
- **6 KPI Cards**:
  1. `Total Portfolio` — Sum of `amount_usd` for `active`/`disbursed` loans (formatted in `USD` or `KHR`).
  2. `Active Loans` — Count of loans with status `active` or `disbursed`.
  3. `Pending Approvals` — Count of loans with status `pending`.
  4. `PAR >30d %` — Portfolio-at-Risk ratio percentage.
  5. `Authorized CASA` — Count of Checker-authorized customer bank accounts (`tbl_customer_accounts`).
  6. `GL Postings` — Count of double-entry GL journal records (`tbl_gl_entries`).
- **Branch Breakdown Table**: Lists `branch_id`, loan count, and total portfolio per branch.
- **Recent Audit Events Table**: Displays the 6 most recent entries from `tbl_audit_logs` (`event_type`, `entity_id`, `actor_id`).

### Workspace 2: 12-Step Loan Lifecycle (`lifecycle()`)
Implements the sequential Maker/Checker workflow with Segregation of Duties (SoD):
- **Toolbar Controls**:
  - **Loan Selector (`#loanSelect`)**: Lists all loans from `GET /api/v1/ccm/lifecycle/loans` and loads full details (`GET /api/v1/ccm/lifecycle/loans/{loan_id}`) via `loadLoanDetail()`.
  - **New Loan (Step 1) (`#newLoanBtn`)**: Clears `selectedLoanId` and resets the rail to Step 1 (`stepIdx = 0`) for new origination.
- **12-Step Left Rail (`[data-step]`)**:
  - **Track 1 — Business & Credit Risk (Steps 1–7)**
  - **Track 2 — Operations & Core Banking (Steps 8–12)**
  - Clicking any step selects it in the detail panel; backend enforces sequential completion (`409 Prerequisite step incomplete`) and role ownership (`403` via `enforce_lifecycle_owner`).
- **Action Buttons**:
  - **Create / Submit / Re-submit Step (`#submitStep`)**: Calls `submitStep(false)`. On Step 1 with no selected loan, posts to `/api/v1/ccm/lifecycle/steps/1-origination`; otherwise posts to `/api/v1/ccm/lifecycle/loans/{loan_id}/steps/{step.slug}`.
  - **Next (`#nextStep`)**: Advances `stepIdx` to the next step in the rail.
  - **Switch to Owner (`#switchRole`)**: Logs in as the expected owner (`fco.sokha` for `maker`, `uw.dara` for `checker`) so you can continue the workflow in one click.
  - **Test 403 (`#test403`)**: Logs in as the *wrong* lifecycle role and calls `submitStep(true)` to demonstrate live RBAC/SoD enforcement (`403` / `409`).
- **Amortization Schedule Table**: Automatically displayed once Step 9 generates `tbl_schedules` rows (`installment_no`, `due_date`, `principal_usd`, `interest_usd`, `total_due_usd`, `paid_usd`, `status`).

#### Exact 12-Step Specification
| Step | Slug & Endpoint | Owner | Form Inputs (`stepFormHtml`) | Backend Behavior (`run_step` / `originate`) |
| :---: | :--- | :---: | :--- | :--- |
| **1** | `1-origination`<br>`POST /lifecycle/steps/1-origination` | `maker` | `borrower_id`, `amount_usd`, `term_months`, `interest_rate_pct`, `repayment_method` (`declining`/`flat`/`seasonal`), `scoring_strategy` | Creates `tbl_loans` row (`status='pending'`, `current_step=1`, `maker_id`), seeds 12 `tbl_loan_workflow` rows (Step 1 `completed`, Steps 2–12 `pending`), writes audit log. |
| **2** | `2-kyc`<br>`POST /lifecycle/loans/{id}/steps/2-kyc` | `maker` | `notes` | Marks Step 2 completed, updates `current_step=2`, appends audit log. |
| **3** | `3-bureau-aml`<br>`POST /lifecycle/loans/{id}/steps/3-bureau-aml` | `checker` | `notes` | Requires Step 2 completed (`409` otherwise) and `checker` role; marks Step 3 completed. |
| **4** | `4-appraisal`<br>`POST /lifecycle/loans/{id}/steps/4-appraisal` | `maker` | `proposed_emi`, `notes` | Runs GoF `evaluate_credit(scoring_strategy, income, expense, debt, proposed_emi, 0)` and saves `dti_ratio`, `dscr_ratio`, and `risk_band` on `tbl_loans`. |
| **5** | `5-approval`<br>`POST /lifecycle/loans/{id}/steps/5-approval` | `checker` | `notes` | Enforces `checker` role **and** Segregation of Duties (`actor.user_id != loan.maker_id`, `403` if same user). |
| **6** | `6-offer-agreement`<br>`POST /lifecycle/loans/{id}/steps/6-offer-agreement` | `maker` | `notes` | Marks Step 6 completed (`maker`). |
| **7** | `7-collateral`<br>`POST /lifecycle/loans/{id}/steps/7-collateral` | `maker` | `collateral_type` (`land_title`/`guarantee`/`chattel`), `valuation_usd`, `document_ref`, `perfected` (`true`/`false`) | Inserts row into `tbl_collaterals` and marks Step 7 completed. |
| **8** | `8-booking`<br>`POST /lifecycle/loans/{id}/steps/8-booking` | `checker` | `notes` | Generates FLEXCUBE account number `FC-KH-<10 hex>` and saves `flexcube_account_no` on `tbl_loans`. |
| **9** | `9-disbursement`<br>`POST /lifecycle/loans/{id}/steps/9-disbursement` | `checker` | `notes` | Calls `generate_schedule(amount, rate, term, repayment_method)`, inserts rows into `tbl_schedules`, sets `status='active'` and `disbursed_at`. |
| **10** | `10-repayment`<br>`POST /lifecycle/loans/{id}/steps/10-repayment` | `maker` | `installment_no`, `amount_usd`, `channel` (`cash`/`wing`/`aba`), `reference_no` | Inserts `tbl_repayments` row and increments `tbl_schedules.paid_usd` (marking installment `paid` when `paid_usd >= total_due_usd`). |
| **11** | `11-monitoring`<br>`POST /lifecycle/loans/{id}/steps/11-monitoring` | `checker` | `notes` | Marks Step 11 DPD Aging & NPL Monitoring completed (`checker`). |
| **12** | `12-close-recover`<br>`POST /lifecycle/loans/{id}/steps/12-close-recover` | `checker` | `status` (`closed`/`recovered`), `notes` | Sets `tbl_loans.status` to `closed` or `recovered` and completes Step 12. |

### Workspace 3: Borrowers & Solidarity Groups (`borrowersView()`)
- **Search Filter (`#search`)**: Real-time case-insensitive filter across Borrower Directory and Solidarity Groups table rows.
- **New Borrower (`#newBorrower`)**: Opens `modal()` with `full_name`, `national_id`, `phone`, `branch_id`, `monthly_income_usd`, `monthly_expense_usd` → `POST /api/v1/ccm/borrowers`.
- **Verify KYC (`.verify-kyc`)**: Shown for borrowers whose `kyc_status !== 'verified'`; sends `PATCH /api/v1/ccm/borrowers/{borrower_id}/kyc` with `{ kyc_status: 'verified' }`.
- **Create Group (`#newGroup`)**: Opens `modal()` with `group_name`, `branch_id` → `POST /api/v1/ccm/groups`.

### Workspace 3B: Bank Accounts (`accountsView()` — FLEXCUBE `STDCUSAC`)
Manages Customer Settlement & CASA Bank Accounts linked to loans:
- **Open Bank Account (STDCUSAC) (`#newAccountBtn`)**: Maker opens a `SAV_KH`, `LOAN_SETTLE`, or `CUR_USD` account for any borrower/CIF with currency (`USD`/`KHR`), opening balance, nominee details, and standing instruction (`auto-debit`), starting as `Unauthorized`.
- **Authorize Account (`.auth-acc`)**: Checker-only (`POST /api/v1/ccm/accounts/{account_id}/authorize`) with SoD enforcement (`checker != maker`).
- **Deposit +$100 (`.dep-acc`)**: Deposits funds into an `Authorized` + `Active` CASA account (`POST /api/v1/ccm/accounts/{account_id}/deposit`) and posts a `DEPO` GL entry.
- **Verify for Loan (`.ver-acc`)**: Calls `GET /api/v1/ccm/accounts/{account_no}/verify` to confirm account existence, owner match, `Authorized` & `Active` status, and `Authorized` CIF.

### Workspace 4: Offline Sync Queue (`offlineView()`)
Demonstrates field-officer offline capture and idempotent server synchronization:
- **Enable / Disable Offline Mode (`#offlineToggle`)**: Calls `CCMApi.setOffline(!CCMApi.isOffline())`. When enabled, all `CCMApi.request()` calls throw `Offline mode is enabled`.
- **Queue Offline Borrower (`#queueBorrower`)**: Adds a `borrower_create` event with a unique `event_id` (used as `idempotency_key`) to `localStorage['ccm.offline.queue']` via `CCMQueue.add()`.
- **Queue Offline Repayment (`#queueRepayment`)**: Adds a `repayment_capture` event to `CCMQueue`.
- **Sync Now (`#syncBtn`)**: Calls `syncNow()`, which blocks if Offline Mode is still on, otherwise sends `{ events: [...] }` to `POST /api/v1/ccm/sync/events`. The backend deduplicates by `idempotency_key` in `tbl_sync_events`, returning `synced` or `duplicate` per item, and `CCMQueue.remove()` clears synced items from local storage.

### Workspace 5: Repayments & Ledger (`repaymentsView()`)
- **Record Repayment (`#newRepaymentBtn`)**: Opens `modal()` with `loan_id`, `installment_no`, `amount_usd`, `channel` (`cash`/`wing`/`aba`) → `POST /api/v1/ccm/repayments`.
- **Reconcile (`.recon-btn`)**: Shown on unreconciled repayments; calls `POST /api/v1/ccm/repayments/reconcile` to set `reconciled = 1` and `recon_status = 'reconciled'`.

### Workspace 6: Credit Rules & GoF Strategies (`strategiesView()`)
- **Active GoF Scoring Strategies**: Displays `STRATEGIES` returned by `GET /api/v1/ccm/strategies` (`StandardDTI`, `GroupGuaranteeDTI`, `SeasonalCashFlowDTI`).
- **Credit Policy Thresholds (`#rulesForm`)**: Allows `admin` or `committee` roles to update `dti_limit` and `dscr_min` via `PUT /api/v1/ccm/strategies/rules` (persisted in `tbl_credit_rules`).

### Workspace 7: Reports, Audit & Admin (`reportsView()`)
- **NBC Portfolio Summary**: Displays total portfolio USD and loan count from `GET /api/v1/ccm/reports/portfolio`.
- **Verify SHA-256 Chain (`#verifyAuditBtn`)**: Calls `GET /api/v1/ccm/audit/verify` to recompute and validate the entire SHA-256 hash chain in `tbl_audit_logs` (`VALID` vs `BROKEN`).
- **Simulate Tamper (Admin) (`#tamperBtn`)**: Calls `POST /api/v1/ccm/audit/simulate-tamper` (requires `admin`), mutating `payload_json` on the first `tbl_audit_logs` row and re-verifying to prove tamper detection breaks the chain (`BROKEN`).
- **Reset Demo Data (Admin) (`#resetDemoBtn`)**: Calls `POST /api/v1/ccm/demo/reset` (requires `admin`) to re-seed the SQLite database cleanly.
- **SHA-256 Hash-Chained Audit Log Table**: Displays the latest 20 audit entries (`log_id`, `event_type`, `entity_id`, `actor_id`, truncated `entry_hash`).
- **User Management Table (Admin)**: Visible when `user.role === 'admin'`; loads all users from `GET /api/v1/ccm/users`. (Backend also provides `POST /api/v1/ccm/users` and `PATCH /api/v1/ccm/users/{user_id}`.)

---

## 5. Frontend Module & Function Inventory

| File | Symbols / Functions | Responsibility |
| :--- | :--- | :--- |
| `ccm_system/frontend/js/api.js` | `CCMApi.request`, `health`, `login`, `demoUsers`, `me`, `logout`, `get`, `post`, `patch`, `put`, `setOffline`, `isOffline` | Fetch wrapper for `/api/v1/ccm/*` with Bearer token injection and client offline toggle. |
| `ccm_system/frontend/js/offline-queue.js` | `CCMQueue.all`, `CCMQueue.add`, `CCMQueue.remove` | `localStorage`-backed offline event queue (`ccm.offline.queue`) with UUID `event_id` idempotency keys. |
| `ccm_system/frontend/js/i18n.js` | `CCM_I18N.lang`, `CCM_I18N.t`, `CCM_I18N.set` | English (`en`) / Khmer (`kh`) dictionary for workspace titles. |
| `ccm_system/frontend/js/app.js` | `esc`, `money`, `toast`, `field`, `selectField`, `formFields`, `table`, `loadLoanDetail`, `load`, `header`, `sidebar`, `dashboard`, `stepFormHtml`, `lifecycle`, `borrowersView`, `offlineView`, `repaymentsView`, `strategiesView`, `reportsView`, `view`, `render`, `bind`, `modal`, `submitStep`, `syncNow`, `login` | Single-page application state, rendering, event binding, and 12-step lifecycle orchestration. |

---

## 6. Backend Module Inventory (`ccm_system/backend/`)

| File | Responsibility |
| :--- | :--- |
| `app.py` | FastAPI application, `_no_cache_static_assets` middleware, all `/api/v1/ccm/*` endpoints, and static mount of `ccm_system/frontend/` at `/`. |
| `db.py` | SQLite connection manager (`_ClosingConn` with `check_same_thread=False`, `PRAGMA busy_timeout=30000`, `init_db`, `new_id`, `utc_now`). |
| `schema.sql` | 14-table relational SQLite schema (`tbl_branches`, `tbl_users`, `tbl_sessions`, `tbl_borrowers`, `tbl_solidarity_groups`, `tbl_group_members`, `tbl_loans`, `tbl_loan_workflow`, `tbl_collaterals`, `tbl_schedules`, `tbl_repayments`, `tbl_credit_rules`, `tbl_audit_logs`, `tbl_sync_events`). |
| `security.py` | Password hashing/verification, token session creation/resolution (`resolve_actor`), `require_roles`, and `enforce_lifecycle_owner` (Maker/Checker + SoD). |
| `strategies.py` | GoF Strategy Pattern credit evaluation (`StandardDTI`, `GroupGuaranteeDTI`, `SeasonalCashFlowDTI` via `evaluate_credit`). |
| `amortization.py` | GoF Factory Method schedule generator (`generate_schedule` for `declining`, `flat`, `seasonal`). |
| `audit.py` | SHA-256 hash-chained audit logger (`append_audit`, `verify_hash_chain`). |
| `seed.py` | Idempotent database seeder (`seed_database(reset=False)`): 5 Cambodia branches, 6 users, 10 borrowers, 2 solidarity groups, 5 loans across lifecycle steps, repayments, and credit rules. |

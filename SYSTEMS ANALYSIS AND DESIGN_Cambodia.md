**SYSTEMS ANALYSIS AND DESIGN  
GROUP PROJECT**

**MFI DIGITAL LOAN  
MANAGEMENT SYSTEM**

**(MFI-DLMS)**

Final Master System Specification  
Condensed Edition

*Case Study: Cambodia Community Microfinance (CCM)  
A fictional institution for academic purposes*

Group members: [Name 1], [Name 2], [Name 3], [Name 4], [Name 5], [Name 6]  
Lecturer: [Lecturer name]  
Institution: [University name]  
Date: [Submission date]

CONTENTS

| **Chapter** | **Title**                                 | **Main deliverable**                                            |
|-------------|-------------------------------------------|-----------------------------------------------------------------|
| 1           | Introduction and Problem Analysis         | Problem, objectives, scope and solution overview                |
| 2           | Systems Thinking and Stakeholder Analysis | Iceberg model, rich picture and stakeholder analysis            |
| 3           | Requirements Engineering and SRS          | 43 functional requirements, NFRs, business rules and priorities |
| 4           | Business Process Modeling                 | As-Is/To-Be and four core processes                             |
| 5           | Extended Use Case Specifications          | Actors and five critical use cases                              |
| 6           | UML Class Diagram                         | Core classes and relationships                                  |
| 7           | Behavioral UML Modeling                   | Sequence, activity and state models                             |
| 8           | Database Design                           | ERD, normalization and core data dictionary                     |
| 9           | System Architecture                       | Layered architecture and offline-first design                   |
| 10          | Design Patterns                           | Five applicable software patterns                               |
| 11          | API Specification                         | REST endpoints and API controls                                 |
| 12          | Security and Threat Model                 | RBAC, security threats, audit and recovery                      |
| 13          | Cloud Deployment                          | Infrastructure, environments and deployment plan                |
| Final       | Conclusion                                | Overall project outcome                                         |

## Project at a Glance

MFI-DLMS is a proposed integrated platform for a fictional Cambodian microfinance institution. It combines an offline-capable mobile application for Field Credit Officers with a centralized web management system for underwriting, approval, finance, reporting and administration.

| **Current case problem**                                                       | **Proposed system response**                                                          |
|--------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| Paper applications and approximately 10-day approval delay (scenario baseline) | Digital borrower and loan application capture with centralized workflow               |
| Credit assessment varies between branches                                      | Centrally governed, configurable credit rules and DTI calculation                     |
| Weekly manual repayment reconciliation                                         | Digital repayment recording, synchronization, duplicate prevention and reconciliation |
| Field connectivity may be unreliable                                           | Encrypted local storage and secure synchronization when connectivity returns          |

Important scope note: CCM is fictional. The 10-day delay is a fact supplied by the assignment scenario, not a claim about all Cambodian MFIs. Credit thresholds and performance targets in this report are proposed design assumptions, not official regulatory standards.

> **Repository Synchronization Note:** This Cambodia-landscape specification (CCM / MFI-DLMS) is synchronized with the live Topic Card 06 FastAPI + SQLite prototype (`prototype/`), the OpenAPI 3.0.3 contract (`specs/openapi/mfi_api_v1.yaml`), the Living Requirements Traceability Matrix (`rtm/living_rtm.csv`), and the 12-Step Maker/Checker Loan Lifecycle Console (`prototype/frontend/`). It preserves CCM's Cambodia branches (Phnom Penh, Kampong Cham, Takeo, Battambang, Siem Reap — with Kampong Cham, Takeo, and Battambang seeded in `prototype/backend/seed.py`), USD/KHR dual-currency context, Khmer/English usability goals, and National Bank of Cambodia (NBC) regulatory framing.

# CHAPTER 1: INTRODUCTION AND PROBLEM ANALYSIS

## 1.1 Background and Problem Statement

Microfinance institutions provide financial services to individuals, farmers, households and small businesses. In the CCM case scenario, Field Credit Officers collect borrower details, KYC documents, income and expense information, existing debts and collateral evidence. Paper applications are then sent to branches for re-entry and assessment.

| **Problem**                                | **Root cause**                                         | **Effect**                                                |
|--------------------------------------------|--------------------------------------------------------|-----------------------------------------------------------|
| Application processing takes about 10 days | Paper forms and repeated branch data entry             | Delay, duplicated work and possible data-entry errors     |
| Credit assessment differs by branch        | No consistently applied central assessment rules       | Inconsistent evaluation of repayment capacity             |
| Repayments reconciled weekly by hand       | Field and central transaction records are disconnected | Late visibility and risk of missing or duplicated records |

## 1.2 Root Cause Analysis

The Five Whys analysis in the full report identifies three underlying causes: (1) no integrated digital application platform; (2) no standardized, centrally governed credit assessment framework; and (3) no integrated repayment recording and reconciliation mechanism. These are analytical conclusions based on the supplied scenario and should be validated through stakeholder research in a real institution.

## 1.3 Objectives

- Digitize borrower registration, KYC collection and loan application processing.

- Provide an offline-first mobile application with secure synchronization.

- Standardize DTI calculations and configurable credit assessment rules.

- Support approval workflows with delegated authority and committee escalation.

- Record disbursements, repayment schedules and repayments with auditability.

- Improve operational visibility through reports and centralized records.

## 1.4 Scope and Proposed Solution

| **In scope**                                                                                                                                                                                                               | **Out of scope for initial release**                                                                                                                                                             |
|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Borrower and KYC management; loan applications; collateral and group guarantees; offline capture and sync; credit assessment; approval; disbursement; repayment; reconciliation; reporting; audit; user access management. | Full internet banking; ATM/card services; foreign exchange; external credit bureau integration; legal enforcement; full payroll/accounting; direct integration with all banks/payment providers. |

The solution has two interfaces: (1) a mobile application for Field Credit Officers to register borrowers, capture documents/photos, create applications and record repayments offline or online; and (2) a centralized web portal for underwriters, the Risk & Credit Committee, Finance/Treasury, management and administrators.

## 1.5 Assumptions and Constraints

- CCM is a fictional academic case study with illustrative branches in Phnom Penh, Kampong Cham, Takeo, Battambang and Siem Reap.

- Users have compatible devices and approved access rights; internet connectivity may be intermittent in some operating areas.

- Credit rules, approval limits and loan terms must be approved by the institution.

- The system must protect personal and financial information and prevent duplicate synchronization or repayment posting.

Chapter 1 establishes the business need: an integrated, secure and offline-capable loan management platform.

# CHAPTER 2: SYSTEMS THINKING AND STAKEHOLDER ANALYSIS

## 2.1 Systems Thinking and Iceberg Model

The three case problems are interconnected. Paper-based collection delays information reaching underwriters; inconsistent assessment rules affect decision quality; disconnected repayment records delay financial visibility. A technology solution must therefore improve the end-to-end process, not merely replace paper forms.

| **Iceberg level** | **CCM case findings**                                                                | **System response**                                     |
|-------------------|--------------------------------------------------------------------------------------|---------------------------------------------------------|
| Events            | 10-day approval delay; manual re-entry; different assessments; weekly reconciliation | Digitize applications and repayments                    |
| Patterns          | Repeated data transfer, inconsistent calculations and periodic updates               | Standardize workflows and synchronize records           |
| Structures        | Disconnected field and branch processes; no central rule mechanism                   | Central platform, offline mobile app and governed rules |
| Mental models     | Possible preference for familiar paper processes (hypothesis only)                   | Training, user involvement and change management        |

## 2.2 Rich Picture – As-Is and To-Be

*Diagram: [SDLC Roadmap (Mermaid)](diagrams/mermaid/sdlc_roadmap.mmd) · [Rendered Figure 1](diagrams/rendered/fig1_sdlc_roadmap.png) (see also Rich Picture in `Master_System_Specification_Topic6_MFI.docx`)*

**Figure 2.1. Rich Picture – Current CCM environment & SDLC roadmap**

As-Is: Borrower → Field Credit Officer → paper application/KYC/photos → branch re-entry → underwriter assessment → approval/rejection → disbursement → field repayment collection → weekly manual reconciliation.

To-Be: Borrower → Field Credit Officer/mobile app → encrypted local storage if offline → secure synchronization → central MFI-DLMS → credit assessment and underwriting → authorized approval → Finance disbursement → repayment recording and central reconciliation.

## 2.3 Stakeholders

| **Stakeholder**                | **Role / key need**                                                                         |
|--------------------------------|---------------------------------------------------------------------------------------------|
| Rural borrowers                | Provide information and documents; expect convenient application and clear status           |
| Field Credit Officers          | Register borrowers, capture KYC/collateral and record repayments; need simple offline tools |
| Branch Underwriters            | Verify information and assess applications; need complete, consistent records               |
| Risk & Credit Committee        | Decide escalated applications; need risk information and approval controls                  |
| Finance/Treasury               | Record disbursement and reconcile repayments; need accurate financial records               |
| Management / IT                | Monitor operations, security, access and performance                                        |
| Regulators / payment providers | External stakeholders for applicable reporting and possible future integrations             |

## 2.4 Power-Interest and Engagement

| **Category**   | **Proposed stakeholders**                             | **Engagement**                                                |
|----------------|-------------------------------------------------------|---------------------------------------------------------------|
| Manage closely | Management, Risk & Credit Committee, Finance/Treasury | Regular reviews, requirements approval and process validation |
| Keep satisfied | Relevant regulators                                   | Address applicable requirements and reporting needs           |
| Keep informed  | Borrowers, Field Officers, Underwriters, guarantors   | Training, demonstrations, user guides and feedback            |
| Monitor        | Potential payment providers                           | Review future integration needs                               |

These classifications are proposed for the fictional case and should be validated against an actual institution's governance structure. Potential conflicts include ease of use versus security, rapid processing versus careful verification, and branch flexibility versus standardized rules.

Chapter 2 confirms that successful implementation requires stakeholder participation, process standardization and user training.

# CHAPTER 3: REQUIREMENTS ENGINEERING AND SRS

## 3.1 Requirements Approach and Actors

The proposed requirements process includes elicitation, analysis, specification, validation and change management. Suggested elicitation methods are interviews, questionnaires, process observation, document analysis and workshops. These are proposed activities; no actual CCM interviews are claimed.

Main actors: Rural Borrower, Field Credit Officer, Branch Underwriter, Risk & Credit Committee, Finance/Treasury Officer, System Administrator, Central Bank Regulator and potential Payment Service Provider.

## 3.2 Functional Requirements (43)

The system contains 43 functional requirements grouped by module. The full requirement descriptions and priorities are retained in the source report; the condensed list below preserves the identifiers and scope.

| **Requirement IDs** | **Functions**                                                                                              |
|---------------------|------------------------------------------------------------------------------------------------------------|
| FR-01–03            | Login, role-based access control, user management                                                          |
| FR-04–07            | Borrower registration, profile, KYC documents, borrower search                                             |
| FR-08–12            | Create/select/submit loan application, status tracking, controlled modification                            |
| FR-13–15            | Collateral registration, collateral photo capture, group guarantees                                        |
| FR-16–21            | Offline capture, encrypted local storage, synchronization, status, duplicate prevention, conflict handling |
| FR-22–27            | Income/expense and debt recording, DTI calculation, credit scoring/results, rule configuration             |
| FR-28–32            | Underwriter review, approval, rejection, escalation, approval history                                      |
| FR-33–38            | Disbursement, repayment schedule, repayment recording/sync, reconciliation, outstanding balance            |
| FR-39–43            | Loan and repayment reports, audit trail, management dashboard, regulatory reporting support                |

## 3.3 Non-Functional Requirements

| **Area**                      | **Proposed requirement / target**                                                                                              |
|-------------------------------|--------------------------------------------------------------------------------------------------------------------------------|
| Performance                   | 95% of normal requests within 3 seconds under defined workload; begin pending sync within 60 seconds after stable connectivity |
| Security                      | Authentication, role-based authorization, encryption in transit/at rest, audit logging                                         |
| Availability                  | Proposed 99.5% monthly central service availability, excluding approved maintenance                                            |
| Offline operation             | Approved field activities remain usable without continuous connectivity                                                        |
| Usability                     | Simple mobile/web interfaces; Khmer and English support                                                                        |
| Maintainability / scalability | Modular components and support for additional branches and users                                                               |

All numerical targets are proposed design objectives, not measured results or regulatory requirements.

## 3.4 Core Business Rules and Priorities

*Priority breakdown: see MoSCoW table below and `docs/01_phase1_discovery_srs_bpmn.md`*

**Figure 3.1. MoSCoW prioritization for the initial release**

- Each borrower and application has a unique identifier; applications must reference a registered borrower.

- Only authorized personnel may approve or reject loans, following delegated authority; disbursement requires approval.

- Credit assessment uses institution-approved formulas and rules. No universal Cambodian DTI approval threshold is assumed.

- Every repayment has a unique reference; offline transactions must synchronize and duplicate submissions must not create duplicate postings.

- Audit history must be retained; important financial records must not be silently overwritten or deleted.

| **MoSCoW**              | **Examples**                                                                           |
|-------------------------|----------------------------------------------------------------------------------------|
| Must Have               | Borrower/KYC, applications, offline capture/sync, DTI, approval, repayment and audit   |
| Should Have             | Group guarantees, management dashboards, advanced reporting, configurable rules        |
| Could Have              | SMS notifications, enhanced language switching, digital payment integration, analytics |
| Won't Have this release | ATM, full internet banking, remittance and payroll                                     |

## 3.5 Acceptance Criteria and Traceability

Key acceptance tests: valid borrower registration; loan submission for a registered borrower; offline application capture; successful synchronization; duplicate retry prevention; correct DTI calculation; prevention of unauthorized approval; repayment recording; audit history; and role-based access enforcement.

Traceability links requirements to BPMN processes, use cases, UML diagrams, database entities and API endpoints. For example, FR-16/18 map to offline BPMN (`diagrams/mermaid/to_be_bpmn.mmd`), synchronization behavior (`diagrams/mermaid/seq_offline_sync.mmd`), `tbl_sync_idempotency` (`SyncLog`), and `POST /api/v1/mfi/sync/events`.

### Living RTM Crosswalk (CCM 43 FRs / 23 NFRs → Automated Living RTM)

To keep this Cambodia specification aligned with the repository's automated gate (`rtm/verify_rtm.py`), CCM's 43 functional and 23 non-functional requirements map onto the 14 Living RTM rows (`rtm/living_rtm.csv`) and automated test cases (`TC-01`..`TC-10` in `prototype/tests/test_mfi_e2e.py` and `prototype/tests/test_lifecycle_12_steps.py`):

| **CCM Requirement Range** | **Living RTM ID(s)** | **Verified Prototype & Test Coverage** |
| :--- | :--- | :--- |
| FR-01–07 (Auth, RBAC, Borrower, KYC) | FR-01 | `tbl_borrowers`, `POST /api/v1/mfi/sync/events`, `GET /api/v1/mfi/borrowers` (`TC-01`) |
| FR-08–15 (Applications, Collateral, Group Guarantees) | FR-02, FR-03 | `tbl_collateral_assets`, `tbl_groups`, `tbl_group_guarantees`, `POST /api/v1/mfi/groups` (`TC-02`, `TC-03`) |
| FR-16–21 (Offline Capture, Sync, Idempotency) | NFR-01, NFR-02, NFR-03 | `tbl_sync_idempotency`, `prototype/frontend/js/offline-db.js`, `POST /api/v1/mfi/sync/events` (`TC-01`, `TC-02`, `TC-09`) |
| FR-22–27 (Income/Debt, DTI, Scoring, Rules) | FR-04 | `tbl_loan_strategies`, `tbl_credit_scores`, `PUT /api/v1/mfi/strategies/active`, `POST /api/v1/mfi/underwriting/score` (`TC-04`) |
| FR-28–32 (Review, Approval, Rejection, Escalation) | FR-05 | `tbl_loans`, `tbl_approval_logs`, `POST /api/v1/mfi/underwriting/approve` (`TC-05`) |
| FR-33–38 (Disbursement, Schedule, Repayment, Recon) | FR-06, FR-07 | `tbl_amortization_schedules`, `tbl_repayments`, `tbl_recon_batches`, `POST /api/v1/mfi/loans/{loan_id}/disburse`, `POST /api/v1/mfi/repayments/capture`, `POST /api/v1/mfi/repayments/reconcile` (`TC-06`, `TC-07`) |
| FR-39–43 (Reports, Audit Trail, Dashboard) | FR-08 | `tbl_audit_logs`, `GET /api/v1/mfi/audit/export`, `GET /api/v1/mfi/audit/verify`, `GET /api/v1/mfi/dashboard/stats` (`TC-08`) |
| NFR-01–23 (Perf, Security, Offline, Availability) | NFR-01–NFR-06 | Hash-chain integrity, RBAC/SoD enforcement, circuit-breaker/retry readiness (`TC-01`, `TC-02`, `TC-08`, `TC-09`, `TC-10`) |

Chapter 3 defines 43 functional requirements, quality requirements, business rules and acceptance criteria that guide the design chapters.

# CHAPTER 4: BUSINESS PROCESS MODELING (BPMN)

## 4.1 As-Is Process

*Diagram: [As-Is BPMN (Mermaid)](diagrams/mermaid/as_is_bpmn.mmd) · [Rendered Figure 2a](diagrams/rendered/fig2a_as_is_bpmn.png) · [Draw.io Source](diagrams/drawio/as_is_to_be_bpmn.drawio)*

**Figure 4.1. As-Is loan process**

Borrower requests loan → Field Officer visits and collects paper information → documents sent to branch → staff re-enter data → underwriter assesses → authorized decision → disbursement if approved → officer collects repayments → weekly manual reconciliation.

Main bottlenecks are repeated data entry, delayed availability of application information, inconsistent assessment and delayed repayment consolidation.

## 4.2 To-Be Process

*Diagram: [To-Be BPMN (Mermaid)](diagrams/mermaid/to_be_bpmn.mmd) · [Rendered Figure 2b](diagrams/rendered/fig2b_to_be_bpmn.png) · [Draw.io Source](diagrams/drawio/as_is_to_be_bpmn.drawio)*

**Figure 4.2. To-Be offline-first loan process**

Borrower requests loan → officer captures information in mobile app → save locally if offline → synchronize securely → central validation and duplicate check → credit assessment → underwriter review → approval within delegated authority or committee escalation → Finance records disbursement → repayment schedule generated → repayments recorded and reconciled centrally.

## 4.3 Four Core BPMN Processes

| **Process**                          | **Main activities**                                                                                   | **Key control / outcome**                                                   |
|--------------------------------------|-------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| BPMN-01 Offline application          | Register borrower; capture KYC/collateral; create application; store offline; sync; validate          | Unique record ID, encrypted local storage, duplicate check, sync status     |
| BPMN-02 Credit and approval          | Calculate DTI; apply approved rules; underwriter review; request information; approve/reject/escalate | Approval authority, reason and decision history                             |
| BPMN-03 Disbursement                 | Verify approval; record amount/date/reference; create loan account; generate schedule                 | No disbursement without authorized approval; prevent duplicate disbursement |
| BPMN-04 Repayment and reconciliation | Record repayment; sync; validate; post transaction; compare against schedule; investigate differences | Unique transaction reference, duplicate prevention and audit trail          |

### 12-Step Sequential Loan Lifecycle Execution Map (Prototype Alignment)

In the live prototype (`prototype/backend/app.py`, aligned with `Loan_Process_Diagram_v1.pdf`), the four BPMN processes above execute sequentially across 12 gated steps (`tbl_loan_workflow`) governed by **Maker** (`USR-MAKER-01`) and **Checker** (`USR-CHECKER-02`) Segregation of Duties:

| **Phase** | **Step** | **Lifecycle Stage** | **Owner Role** | **Mapped BPMN Process** |
| :--- | :--- | :--- | :--- | :--- |
| Business & Credit Risk | 1 | Origination (`branch` / `rm` / `digital_lead`) | Maker | BPMN-01 Offline application |
| Business & Credit Risk | 2 | KYC & Document Verification | Maker | BPMN-01 Offline application |
| Business & Credit Risk | 3 | Credit Bureau & AML Screening | Checker | BPMN-02 Credit and approval |
| Business & Credit Risk | 4 | Appraisal, DTI/DSCR & Strategy Scoring | Maker | BPMN-02 Credit and approval |
| Business & Credit Risk | 5 | Credit Approval / Committee Decision | Checker | BPMN-02 Credit and approval |
| Business & Credit Risk | 6 | Offer Letter & Loan Agreement | Maker | BPMN-02 Credit and approval |
| Business & Credit Risk | 7 | Collateral Perfection & Lien Registration | Maker | BPMN-01 / BPMN-03 |
| Operations & Core Banking | 8 | Core Account Booking (FLEXCUBE) | Checker | BPMN-03 Disbursement |
| Operations & Core Banking | 9 | Disbursement & Amortization Schedule | Checker | BPMN-03 Disbursement |
| Operations & Core Banking | 10 | Repayment Capture & Auto-Reconciliation | Maker | BPMN-04 Repayment and reconciliation |
| Operations & Core Banking | 11 | Monitoring, Aging & NPL Provisioning | Checker | BPMN-04 Repayment and reconciliation |
| Operations & Core Banking | 12 | Closure, Collateral Release / Recovery | Checker | BPMN-04 Repayment and reconciliation |

## 4.4 Example DTI Calculation

Illustrative borrower: monthly income \$800; existing monthly debt \$150; proposed monthly repayment \$200. DTI = (150 + 200) ÷ 800 × 100 = 43.75%. The result supports review but does not automatically approve or reject the loan; the MFI's approved policy and other risk factors determine the decision.

## 4.5 Process Comparison and Measures

| **Measure**            | **As-Is scenario**                          | **To-Be measurement**                                     |
|------------------------|---------------------------------------------|-----------------------------------------------------------|
| Approval time          | Approximately 10 days (assignment baseline) | Average days from complete submission to decision         |
| Manual re-entry        | Branch re-entry required                    | Count of repeated data-entry steps                        |
| Assessment consistency | May vary by branch                          | Compliance with centrally approved rule set               |
| Repayment visibility   | Weekly manual reconciliation                | Time between collection, sync and central posting         |
| Data integrity         | Risk of missing/duplicate records           | Failed sync, duplicate and reconciliation exception rates |

Important: diagrams in this condensed document are process summaries. The final submission should include formal BPMN 2.0 diagrams with pools, lanes, events, tasks, gateways and message flows as required by the lecturer.

**CHAPTER 4 – BPMN NOTATION AND CONTROL DETAILS**

This supporting specification explains the BPMN elements used in the As-Is and To-Be process diagrams. In the final formal diagrams, each participant should be represented in a pool or lane and the sequence of work should be connected with the correct flow types.

| **BPMN element**        | **Application in MFI-DLMS**                                               | **Control / interpretation**                         |
|-------------------------|---------------------------------------------------------------------------|------------------------------------------------------|
| Start / end event       | Borrower requests a loan; process ends after rejection or activation      | Clearly identify the trigger and terminal outcome    |
| User task               | Officer captures KYC, underwriter reviews, Finance records disbursement   | Assign each task to the responsible role             |
| Service task            | System validates data, calculates DTI and generates schedule              | Distinguish automated actions from human work        |
| Exclusive gateway       | Connectivity available? Information complete? Approval within authority?  | Label outgoing paths with yes/no or named conditions |
| Message flow            | Mobile app synchronizes with central system; branch requests missing data | Show communication between separate participants     |
| Timer / exception event | Retry synchronization or follow up on missing information                 | Define timeout, retry and escalation handling        |
| Data object / store     | KYC evidence, loan application, repayment record                          | Show key information created or consumed by tasks    |

Key controls: an offline application is not centrally submitted until synchronization and validation succeed. Approval must follow delegated authority. Disbursement is permitted only after authorized approval. Repayment retries must be idempotent so repeated uploads do not create duplicate postings.

# CHAPTER 5: EXTENDED USE CASE SPECIFICATIONS

## 5.1 Actors and Main Use Cases

*Diagram: [Use Case Diagram (Mermaid)](diagrams/mermaid/use_case.mmd)*

**Figure 5.1. MFI-DLMS UML use case diagram**

| **Actor**               | **Main system interaction**                                                           |
|-------------------------|---------------------------------------------------------------------------------------|
| Borrower                | Provides personal, financial and supporting information                               |
| Field Credit Officer    | Register borrower, capture KYC/collateral, submit application, record repayment, sync |
| Branch Underwriter      | Review application, request information, recommend/decide within authority            |
| Risk & Credit Committee | Decide applications escalated beyond branch authority                                 |
| Finance/Treasury        | Record disbursement and reconcile repayments                                          |
| System Administrator    | Manage users, roles and configuration                                                 |

## 5.2 Five Critical Extended Use Cases

| **Use case**                        | **Preconditions**                                     | **Main success flow**                                                                                                                          | **Exceptions**                                                                                 |
|-------------------------------------|-------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------|
| UC-01 Register borrower/KYC         | Officer authenticated; permission granted             | Enter profile and ID details; capture documents; validate; check duplicates; save; assign Borrower ID                                          | Offline save as Pending Sync; duplicate warning; missing fields returned for completion        |
| UC-02 Submit application/assessment | Borrower registered; KYC and financial data available | Select borrower/product; enter amount, term, income, expenses, debts, collateral; submit; assign ID; calculate DTI and score; queue for review | Offline save and later sync; invalid data; missing rules; duplicate application flagged        |
| UC-03 Review/approve/reject         | Application centrally received; reviewer authorized   | Review borrower, documents and assessment; request information if needed; check authority; decide or escalate; record decision                 | Pending information; committee escalation; rejection reason; unauthorized action blocked       |
| UC-04 Disburse/generate schedule    | Application approved; finance authorized              | Verify terms; record disbursement; prevent duplicate; create loan account and repayment schedule                                               | Invalid details or duplicate disbursement blocked; schedule failure flagged                    |
| UC-05 Record repayment/reconcile    | Active loan; officer authorized                       | Enter amount/date/method; create unique reference; sync; validate; post; compare with schedule; record reconciliation                          | Offline pending sync; duplicate transaction flagged; invalid amount or difference investigated |

## 5.3 Business Rules

- Borrower and application IDs must be unique.

- Only authorized users can approve, reject or disburse within delegated authority.

- Applications requiring higher authority are escalated to the Risk & Credit Committee.

- Offline records are not centrally confirmed until successfully synchronized and validated.

- Duplicate repayment submissions must not create duplicate financial postings.

- All important decisions and transactions must have user, timestamp and audit history.

These use cases define the expected user interactions and provide the basis for sequence, activity and state diagrams.

**CHAPTER 5 – USE CASE VALIDATION AND EXCEPTION RULES**

Use case specifications should be testable. The following examples translate the main use cases into concrete validation rules and expected outcomes.

| **Use case**             | **Validation rule**                                                                                  | **Expected result**                                                            |
|--------------------------|------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| UC-01 Register borrower  | Required profile fields and approved KYC evidence are present; possible duplicate is checked         | Borrower ID is created or duplicate is flagged for authorized review           |
| UC-02 Submit application | Borrower exists; requested product is active; amount and term are within configured product limits   | Application is saved and assigned a unique ID; incomplete records remain Draft |
| UC-03 Review decision    | Reviewer has correct role and delegated authority; assessment and supporting documents are available | Decision or escalation is recorded with approver, date and reason              |
| UC-04 Disbursement       | Application status is Approved; Finance user is authorized; disbursement reference is unique         | Loan account and repayment schedule are created once                           |
| UC-05 Repayment          | Loan account is Active; amount is valid; transaction reference has not already been posted           | Repayment is recorded once and balance/schedule are updated                    |

Exception handling must be consistent across the mobile and web interfaces. The system should explain validation errors in plain language, preserve entered information when possible, and record any override or exception with the responsible user's identity and timestamp.

# CHAPTER 6: UML CLASS DIAGRAM

## 6.1 Core Classes

| **Class group**        | **Main classes and responsibility**                                                               |
|------------------------|---------------------------------------------------------------------------------------------------|
| Borrower information   | Borrower, Address, KycDocument – profile, location and identity evidence                          |
| Loan origination       | LoanProduct, LoanApplication, Collateral, GroupGuarantee – product and application details        |
| Credit and decision    | CreditAssessment, CreditRuleSet, ApprovalHistory – assessment results, rule version and decisions |
| Users and security     | User, Role – accounts and access permissions                                                      |
| Loan servicing         | LoanAccount, RepaymentSchedule, RepaymentTransaction – disbursement, installments and collections |
| Control and operations | SyncLog, AuditLog – synchronization and traceability                                              |

## 6.2 Key Relationships

*Diagram: [UML Class Diagram (Mermaid)](diagrams/mermaid/uml_class.mmd) · [Rendered Figure 3](diagrams/rendered/fig3_uml_class.png) · [Draw.io Source](diagrams/drawio/uml_class_state.drawio)*

**Figure 6.1. Core UML class diagram**

| **Relationship**                   | **Multiplicity / meaning**                                                                |
|------------------------------------|-------------------------------------------------------------------------------------------|
| Borrower – LoanApplication         | One borrower may submit many applications; each application belongs to one borrower (1:M) |
| LoanProduct – LoanApplication      | One product may be selected by many applications (1:M)                                    |
| LoanApplication – Collateral       | An application may include multiple collateral records (1:M)                              |
| LoanApplication – CreditAssessment | An application may have multiple assessments over time (1:M)                              |
| LoanApplication – ApprovalHistory  | An application may have multiple decision records (1:M)                                   |
| LoanApplication – LoanAccount      | An approved application may result in one loan account (1:0..1)                           |
| LoanAccount – RepaymentSchedule    | One account contains multiple installments (1:M)                                          |
| User – Role                        | Many-to-many relationship implemented through UserRole                                    |

## 6.3 UML Relationship Concepts

- Association: classes are linked, such as Borrower and LoanApplication.

- Composition: a dependent record is logically owned by a parent, such as installments belonging to a loan account. Retention rules still apply; financial records should not be deleted simply because a parent closes.

- Aggregation: a weaker whole-part relationship; LoanProduct exists independently of individual applications.

- Multiplicity: indicates how many objects may participate in a relationship.

The final UML class diagram should show class names, important attributes, selected operations, association lines, multiplicities and the appropriate relationship notation. The class diagram describes software structure; it is not a database ERD.

**CHAPTER 6 – CLASS DESIGN RESPONSIBILITIES AND RELATIONSHIP RULES**

The class diagram provides the object-oriented view of the solution. Each class should have a clear responsibility and should not duplicate business logic owned by another service.

| **Class**            | **Responsibility**                                                 | **Important design rule**                                                        |
|----------------------|--------------------------------------------------------------------|----------------------------------------------------------------------------------|
| Borrower             | Maintain core identity and contact profile                         | Do not store multiple applications as repeating fields; link them by borrower_id |
| LoanApplication      | Represent a request before approval and disbursement               | Maintain status and requested terms; do not treat it as an active loan account   |
| CreditAssessment     | Store inputs, DTI, score, rule-set version and outcome             | Keep assessment history to support review and audit                              |
| ApprovalHistory      | Record approval, rejection, request for information and escalation | Append decisions; do not overwrite earlier decisions                             |
| LoanAccount          | Represent the financial obligation after disbursement              | Create only after required approval and disbursement confirmation                |
| RepaymentTransaction | Represent a payment actually received and posted                   | Use unique transaction reference and preserve reversal/adjustment history        |

Composition should be used only where the child object's lifecycle is controlled by its parent. Association is suitable where objects have independent lifecycles. The final UML should show multiplicities such as Borrower 1 to LoanApplication 0..\*, and LoanAccount 1 to RepaymentSchedule 1..\*.

# CHAPTER 7: BEHAVIORAL UML MODELING

## 7.1 Sequence Model – Offline Loan Submission

*Diagram: [Offline Sync Sequence (Mermaid)](diagrams/mermaid/seq_offline_sync.mmd) · [Rendered Figure 4](diagrams/rendered/fig4_seq_and_activity.png)*

**Figure 7.1. Sequence diagram – offline application synchronization**

Participants: Field Credit Officer → Mobile Application → Encrypted Local Storage → Synchronization Service → Central MFI-DLMS → Credit Assessment Service → Branch Underwriter.

1.  Officer enters borrower and application information and captures KYC/collateral evidence.

2.  The app validates mandatory fields. If offline, it saves the record securely and marks it Pending Sync.

3.  When connectivity returns, the synchronization service uploads the record with a unique client ID.

4.  The central system authenticates, validates and checks duplicates before saving.

5.  The credit service assesses the application and the central system creates an underwriting task.

6.  The underwriter opens the application and reviews the information.

## 7.2 Activity Model – Loan Approval

Start → borrower requests loan → officer registers borrower and collects KYC/financial/collateral data → completeness gateway. If incomplete, request missing data. If complete, create application → online/offline gateway → synchronize → central validation → credit assessment → underwriter review → authority gateway. Within authority: authorized decision. Above authority: committee review. Rejected: record reason and close. Approved: Finance records disbursement → generate schedule → activate loan.

## 7.3 State Machine – Application Lifecycle

*Diagram: [Repayment Activity (Mermaid)](diagrams/mermaid/activity_repayment_recon.mmd) · [Loan State Machine (Mermaid)](diagrams/mermaid/state_loan_lifecycle.mmd) · [Rendered Figure 5](diagrams/rendered/fig5_loan_statemachine.png)*

**Figure 7.2. Activity flow and application state lifecycle**

| **State**           | **Meaning / transition**                                               | **Implemented SQLite State (`tbl_loans.status` / `tbl_loan_workflow`)** |
|---------------------|------------------------------------------------------------------------|---------------------------------------------------------------------------|
| Draft               | Application being prepared                                             | `draft` (`current_step = 1`, `outcome = in_progress`)                     |
| PendingSync         | Saved locally while offline; moves to Submitted after successful sync  | Client outbox (`offline-db.js`) → `synced` upon `POST /sync/events`       |
| SyncFailed          | Sync attempt failed; retry returns to PendingSync                      | Outbox retry queue; `tbl_sync_idempotency` guards against duplicates      |
| Submitted           | Central system received and accepted the application                   | `synced` / Step 1–2 completed                                             |
| UnderReview         | Underwriter is reviewing                                               | `scored` / `pending` (Steps 3–4)                                          |
| PendingInformation  | Additional information requested; returns to UnderReview when provided | Tracked in `tbl_loan_workflow.stage_data_json` while `in_progress`        |
| CommitteeReview     | Escalated for committee decision                                       | `pending` with `verdict = COMMITTEE_REVIEW` in `tbl_credit_scores`        |
| Approved / Rejected | Authorized final decision recorded                                     | `approved` or `rejected` (`outcome = rejected` on Step 5 decline)         |
| DisbursementPending | Approved application awaiting Finance                                  | `approved` (Steps 6–8 before Step 9 disbursement)                         |
| Active              | Disbursement recorded and loan activated                               | `active` (Steps 9–11; `closed` / `defaulted` at Step 12)                  |
| Cancelled           | Application cancelled through an authorized process                    | `rejected` / `closed` (`closed_released` or `recovered_enforced`)         |

## 7.4 Repayment Behavior

Officer selects active loan → enters amount/date/method → system generates unique reference → online posting or encrypted offline storage → synchronization → central validation and duplicate check → financial posting → schedule comparison → reconciliation result or exception investigation.

The final behavioral UML diagrams should use standard UML sequence lifelines/messages, activity actions/gateways and state transitions. The textual flows here are concise design descriptions.

**CHAPTER 7 – BEHAVIORAL MODEL EXCEPTIONS AND TRANSITIONS**

The sequence, activity and state models should cover normal processing as well as exception paths. The following table records the principal conditions that developers and testers must verify.

| **Scenario**                           | **Expected system behavior**                                                              | **Expected state / evidence**                          |
|----------------------------------------|-------------------------------------------------------------------------------------------|--------------------------------------------------------|
| No connectivity during capture         | Save encrypted data locally; assign unique client record ID; show pending status          | PendingSync; local timestamp and device reference      |
| Synchronization fails                  | Retain local record; show failure reason; allow safe retry                                | SyncFailed or PendingSync; retry history in SyncLog    |
| Duplicate upload detected              | Do not create a second borrower, application or repayment posting; return existing result | Existing record retained; duplicate event logged       |
| Missing KYC or financial data          | Prevent submission or route to information-required status                                | Draft or PendingInformation; missing fields identified |
| Assessment exceeds delegated authority | Route application to Risk & Credit Committee                                              | CommitteeReview; escalation history recorded           |
| Approval rejected                      | Store decision, approver, timestamp and reason; do not create disbursement                | Rejected; decision is auditable                        |
| Repayment amount mismatch              | Flag exception for authorized Finance review; do not silently alter transaction           | Reconciliation exception; audit record                 |

Testing should include online/offline paths, failed and repeated synchronization, unauthorized actions, missing information, committee escalation and repayment exceptions. Users must not move an application directly to Active without required approval and disbursement.

# CHAPTER 8: DATABASE DESIGN – ERD AND DATA DICTIONARY

## 8.1 Main Entities (Physical 14-Table 3NF/BCNF Schema)

The relational database (`prototype/backend/schema.sql`) stores structured records for the full loan lifecycle across **14 normalized 3NF/BCNF tables** (mapped below to CCM's logical domain entities):

| **Area**        | **Physical SQLite Tables (`schema.sql`) & Logical CCM Entities**                                          |
|-----------------|------------------------------------------------------------------------------------------------------------|
| Borrower/KYC    | `tbl_borrowers` (`Borrower`), `tbl_groups`, `tbl_group_guarantees` (`GroupGuarantee` / `GroupMember`)       |
| Application     | `tbl_loan_strategies` (`LoanProduct` / `CreditRuleSet`), `tbl_loans` (`LoanApplication` & `LoanAccount`), `tbl_collateral_assets` (`Collateral`), `tbl_loan_workflow` (12-step state) |
| Credit/approval | `tbl_credit_scores` (`CreditAssessment`), `tbl_approval_logs` (`ApprovalHistory`)                          |
| Loan servicing  | `tbl_amortization_schedules` (`RepaymentSchedule`), `tbl_repayments` (`RepaymentTransaction`), `tbl_recon_batches` |
| Controls        | `tbl_sync_idempotency` (`SyncLog`), `tbl_audit_logs` (`AuditLog`)                                         |

## 8.2 Core Data Dictionary

*Diagram: [3NF/BCNF ERD (Mermaid)](diagrams/mermaid/erd_3nf.mmd) · [Rendered Figure 6](diagrams/rendered/fig6_erd_3nf.png) · [Draw.io Source](diagrams/drawio/erd_3nf.drawio)*

**Figure 8.1. Core relational entity-relationship diagram**

| **Physical Table** | **Key Fields (PK/FK)** | **Purpose** |
|---|---|---|
| `tbl_borrowers` | `borrower_id` (PK), `full_name`, `national_id` (UNIQUE), `phone`, `province`, `monthly_income`, `existing_monthly_debt`, `kyc_status`, `group_id` (FK), `photo_sha256` | Unique borrower profile & KYC status |
| `tbl_groups` / `tbl_group_guarantees` | `group_id` (PK), `min_quorum`; `guarantee_id` (PK), `group_id` (FK), `borrower_id` (FK), `guarantee_share_pct`, `consent_signature` | Solidarity groups & joint-liability shares |
| `tbl_loan_strategies` | `strategy_id` (PK), `strategy_type`, `rule_version`, `dti_threshold`, `committee_threshold`, `interest_rate`, `repayment_type`, `is_active` | Version-pinned credit scoring rulesets |
| `tbl_loans` | `loan_id` (PK), `borrower_id` (FK), `group_id` (FK), `strategy_id` (FK), `principal_amount`, `annual_interest_rate`, `term_months`, `repayment_type`, `status`, `idempotency_key`, `maker_id` | Loan application & active account state |
| `tbl_collateral_assets` | `asset_id` (PK), `loan_id` (FK), `webp_uri`, `sha256_hash`, `size_bytes` (<= 512 KB), `verified` | Compressed WebP collateral & SHA-256 hash |
| `tbl_credit_scores` | `score_id` (PK), `loan_id` (FK), `strategy_id` (FK), `dti_ratio`, `verdict`, `rule_version`, `breakdown_json`, `scored_by` | DTI assessment inputs, version & verdict |
| `tbl_approval_logs` | `log_id` (PK), `loan_id` (FK), `maker_id`, `checker_id` (`CHECK (maker_id <> checker_id)`), `decision`, `ed25519_sig`, `created_at` | Signed Maker-Checker decision history |
| `tbl_amortization_schedules` | `schedule_id` (PK), `installment_id` (UNIQUE), `loan_id` (FK), `installment_no`, `due_date`, `installment_amount`, `principal_component`, `interest_component`, `balance_after`, `status` | Dynamic installments (`flat` / `declining` / `seasonal`) |
| `tbl_repayments` / `tbl_recon_batches` | `repayment_id` (PK), `loan_id` (FK), `schedule_id` (FK), `amount`, `idempotency_key` (UNIQUE), `status`, `recon_batch_id` (FK); `batch_id` (PK), `batch_ref` | Field collections & auto-reconciliation batches |
| `tbl_sync_idempotency` / `tbl_audit_logs` | `idempotency_key` (PK), `payload_hash`, `response_json`; `audit_id` (PK), `event_type`, `actor_id`, `actor_role`, `prev_hash`, `event_hash` | Idempotent sync cache & hash-chained audit ledger |
| `tbl_loan_workflow` | `loan_id` (PK/FK), `current_step` (1..12), `completed_step` (0..12), `maker_id`, `checker_id`, `outcome`, `stage_data_json` | 12-step sequential Maker/Checker workflow state |

Note: `tbl_loans` stores monetary amounts rounded to 2 decimals (`REAL`), with USD/KHR dual-currency context supported at the application and reporting layer.

## 8.3 Normalization

| **Form** | **Application**                                                                                                             |
|----------|-----------------------------------------------------------------------------------------------------------------------------|
| 1NF      | Each field stores one value; repeating phone numbers/documents should be separate records.                                  |
| 2NF      | Non-key fields depend on the whole key; product details are separated from application details.                             |
| 3NF      | Non-key fields do not depend on other non-key fields; borrower and address details are stored separately from applications. |

## 8.4 Integrity and Offline Data

- Use primary keys and foreign keys to preserve relationships.

- Apply unique constraints to identifiers, user email and transaction references where appropriate.

- Use decimal types for money and store currency explicitly (e.g., USD or KHR).

- Use unique client-generated IDs/idempotency keys for offline submissions and repayment retries.

- Validate records centrally before treating them as confirmed; maintain sync status and conflict history.

- Restrict access to KYC files and audit records; encrypt sensitive data and backups.

The final ERD should show PK/FK fields, cardinalities and junction tables for many-to-many relationships. The full report's data dictionary can be retained as an appendix if the lecturer requires every field.

**CHAPTER 8 – DATA INTEGRITY AND NORMALIZATION DETAILS**

The database design separates borrower identity, applications, loan servicing and transaction history so information can be reused without unnecessary duplication. The following rules support consistency and auditability.

| **Data area**         | **Recommended integrity rule**                                                                               | **Reason**                                                        |
|-----------------------|--------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------|
| Borrower              | Use internal borrower_id as primary key; treat national ID as protected reference and apply duplicate checks | Avoid dependence on a changeable or sensitive external identifier |
| Loan application      | Each application references one borrower and one loan product through foreign keys                           | Prevent orphan applications and inconsistent product descriptions |
| Credit assessment     | Store rule-set version, assessment date and input values used                                                | Allow later review of why a score or DTI result was produced      |
| Loan account          | Create only after approved application and confirmed disbursement                                            | Separate a request from active debt                               |
| Repayment schedule    | Use unique installment numbers within each loan account                                                      | Prevent duplicate installment records                             |
| Repayment transaction | Use unique transaction reference and idempotency key                                                         | Prevent duplicate posting after offline retries                   |
| Audit and sync logs   | Append records rather than silently overwriting history; restrict access                                     | Preserve traceability for investigation and reconciliation        |

Normalization: 1NF requires atomic values and removes repeating groups; 2NF removes partial dependency on a composite key; 3NF removes transitive dependency between non-key attributes. Use fixed-precision decimal types for money and identify currency on every monetary record. Store sensitive documents separately with controlled access and database references.

# CHAPTER 9: SYSTEM ARCHITECTURE AND COMPONENT DESIGN

## 9.1 Proposed Layered Architecture

| **Layer**                    | **Components / responsibility**                                                                                                                     |
|------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------|
| Presentation                 | Field Officer mobile app; web portal for underwriting, committee, finance and administration; management dashboard                                  |
| Application / business logic | API gateway; authentication; borrower; loan application; credit assessment; approval workflow; repayment; synchronization; reporting/audit services |
| Data                         | Relational database; secure KYC/collateral document storage; audit/sync logs; backup storage                                                        |
| Integration                  | Potential payment provider, notification and regulatory reporting interfaces (subject to approval and future scope)                                 |

## 9.2 Main Data and Process Flow

Mobile App / Web Portal → API Gateway → Authentication and Authorization → Business Services → Relational Database / Secure Document Storage. The synchronization service transfers eligible offline records to the central system; the server validates each record and returns a result.

## 9.3 Offline-First Design

*Diagram: [System Architecture & Cloud (Mermaid)](diagrams/mermaid/system_architecture_cloud.mmd) · [Rendered Figure 7](diagrams/rendered/fig7_cloud_architecture.png) · [Draw.io Source](diagrams/drawio/cloud_architecture.drawio)*

**Figure 9.1. MFI-DLMS architecture and deployment view**

- Capture borrower, KYC, collateral and repayment data without continuous connectivity.

- Store approved offline data in encrypted local storage.

- Assign a unique client-generated identifier to every offline record.

- Show Pending, Synchronizing, Synchronized or Failed status.

- On reconnection, authenticate, validate, check duplicates and resolve conflicts under approved rules.

- Only mark a record centrally confirmed after successful server processing.

## 9.4 Architecture Qualities

Scalability: add branches and application instances as workload grows. Maintainability: separate services by responsibility. Security: use HTTPS/TLS, encryption and least-privilege access. Availability: monitor services and maintain backups/recovery. Consistency: process financial transactions centrally with duplicate prevention.

**CHAPTER 9 – COMPONENT INTERACTIONS AND ARCHITECTURE DECISIONS**

The architecture separates user interfaces, business services, data storage and integration boundaries. This reduces coupling and allows mobile synchronization and central processing to evolve independently.

| **Component**           | **Receives / sends**                                                     | **Design decision**                                                  |
|-------------------------|--------------------------------------------------------------------------|----------------------------------------------------------------------|
| Mobile application      | Receives user input; sends queued records to Sync API                    | Encrypted local cache; unique client IDs; visible sync status        |
| Web portal              | Calls APIs for review, approval, finance and reporting                   | No direct database access from browser clients                       |
| API gateway             | Receives authenticated requests and routes them to services              | TLS, request validation, rate limiting and centralized access checks |
| Credit service          | Receives application financial data; returns DTI and assessment result   | Versioned and configurable credit rules                              |
| Workflow service        | Receives assessment result; routes review and escalation tasks           | Enforces delegated authority and status transitions                  |
| Synchronization service | Receives offline batches; returns accepted, rejected or conflict results | Idempotency, duplicate detection and conflict logging                |
| Data/document services  | Persist structured records and KYC/collateral files                      | Private access, encryption, backup and retention controls            |

Key architecture decision: financial posting and approval remain server-controlled even when field capture is offline. The mobile app may queue a repayment, but central validation is required before the transaction is treated as posted and included in the official loan balance.

# CHAPTER 10: DESIGN PATTERNS JUSTIFICATION

| **Pattern** | **Use in MFI-DLMS (Implemented & Architectural)** | **Why appropriate** |
|-------------|---------------------------------------------------|---------------------|
| Strategy    | `prototype/backend/strategies.py`: `ScoringStrategy` (`StandardDTI`, `GroupGuaranteeDTI`, `SeasonalCashFlowDTI`) | Allows hot-swappable, version-pinned rulesets without rewriting the loan workflow |
| Observer    | `prototype/backend/audit.py`: `AuditObserver` / `emit_event` writing SHA-256 hash-chained `tbl_audit_logs` | Separates immutable audit logging and dashboard/notification hooks from core business services |
| Factory     | `prototype/backend/amortization.py`: `ScheduleFactory` generating `flat`, `declining`, and `seasonal` schedules | Centralizes schedule creation logic and supports product-specific repayment bands |
| Command-Outbox | `prototype/frontend/js/offline-db.js` + `tbl_sync_idempotency` for append-only offline event replay | Guarantees zero duplicate loans or repayments across retries using UUID `Idempotency-Key` |
| Repository *(Architectural)* | Planned data-access abstraction over SQLite/PostgreSQL tables | Separates persistence from business logic and improves testability |
| Adapter *(Future Scope)* | Planned external payment provider / NBC gateway adapter (outside initial release per Section 1.4) | Reduces dependency on a specific payment provider for future integrations |

## 10.1 Pattern Application Notes

The Strategy Pattern is the most important pattern for the case because credit assessment rules must be centrally governed and consistently applied. The Observer Pattern supports status notifications and audit events. Factory and Repository improve modularity. Adapter is useful only if external payment integration is approved; it is not a requirement for the initial release.

Patterns are design approaches, not standalone system features. Their implementation should follow the approved architecture and be tested.

# CHAPTER 11: API SPECIFICATION

## 11.1 API Design

The mobile app and web portal communicate with FastAPI backend services through versioned REST APIs using HTTPS/HTTP and JSON. Live prototype base path: `/api/v1/mfi` (local server `http://127.0.0.1:8000/api/v1/mfi`; OpenAPI 3.0.3 specification at `specs/openapi/mfi_api_v1.yaml`). APIs require role headers (`X-User-Role`, `X-User-Id`), device/payload signatures (`X-Device-Signature`), validation, audit logging, and `Idempotency-Key` for financial/sync mutations.

## 11.2 Main Endpoints

### Core MFI Operations & OpenAPI 3.0.3 Endpoints (`specs/openapi/mfi_api_v1.yaml`)

| **Method** | **Endpoint (`/api/v1/mfi/...`)** | **Purpose / Authorized Role** |
|------------|----------------------------------|-------------------------------|
| `POST`     | `/sync/events`                   | Batch-synchronize offline origination & repayment events idempotently (`202 Accepted`) |
| `GET`      | `/borrowers`                     | List or search registered borrowers |
| `GET/POST` | `/groups`                        | List or create solidarity groups and joint-liability guarantees |
| `GET`      | `/strategies`                    | List configured `ScoringStrategy` rulesets |
| `PUT`      | `/strategies/active`             | Hot-swap active scoring strategy (Committee / Checker) |
| `POST`     | `/underwriting/score`            | Execute authoritative Strategy DTI credit scoring |
| `POST`     | `/underwriting/approve`          | Record Maker-Checker approval/rejection (`maker_id != checker_id`) |
| `GET`      | `/loans`                         | List loans and statuses |
| `POST`     | `/loans/{loan_id}/disburse`      | Disburse approved loan and generate amortization schedule |
| `POST`     | `/repayments/capture`            | Capture field repayment idempotently (`201 Created`) |
| `POST`     | `/repayments/reconcile`          | Run automated batch reconciliation against schedules |
| `GET`      | `/audit/export`                  | Export hash-chained audit ledger (`json` / `csv`) |
| `GET`      | `/audit/verify`                  | Verify SHA-256 hash-chain integrity across `tbl_audit_logs` |
| `GET`      | `/dashboard/stats`               | Retrieve portfolio, sync, and delinquency KPIs |
| `POST`     | `/audit/simulate-tamper` & `/demo/reset` | Prototype utilities: test tamper detection and reset seeded demo state |

### 12-Step Maker/Checker Lifecycle Endpoints (`prototype/backend/app.py`)

| **Method** | **Endpoint (`/api/v1/mfi/...`)** | **Purpose / Role Gate** |
|------------|----------------------------------|-------------------------|
| `GET`      | `/lifecycle/loans`               | List all 12-step workflow loans (`Maker` / `Checker`) |
| `GET`      | `/lifecycle/loans/{loan_id}`     | Retrieve full 12-step dossier, schedule, and stage data |
| `POST`     | `/lifecycle/step/1-origination`  | Step 1: Create new loan origination (`Maker`) |
| `POST`     | `/lifecycle/loans/{loan_id}/step/{slug}` | Sequential gated steps `2-kyc` (`Maker`), `3-bureau-aml` (`Checker`), `4-appraisal` (`Maker`), `5-approval` (`Checker`), `6-offer-agreement` (`Maker`), `7-collateral` (`Maker`), `8-account-booking` (`Checker`), `9-disbursement` (`Checker`), `10-repayment` (`Maker`), `11-monitoring-npl` (`Checker`), `12-close-recover` (`Checker`) |

## 11.3 Example Payloads

Offline sync batch request (`POST /api/v1/mfi/sync/events`, headers `Idempotency-Key`, `X-Device-Signature`, `X-User-Role`, `X-User-Id`):

```json
{
  "idempotency_key": "SYNC-DEVICE01-000123",
  "events": [
    {
      "event_type": "loan_origination",
      "borrower_id": "BRW-1001",
      "principal_amount": 2000.00,
      "annual_interest_rate": 18.0,
      "term_months": 12,
      "repayment_type": "declining",
      "purpose": "Agricultural investment",
      "idempotency_key": "DEVICE01-LOCAL-000123"
    }
  ]
}
```

Repayment capture request (`POST /api/v1/mfi/repayments/capture`):

```json
{
  "loan_id": "MFI-2026-00001",
  "amount": 200.00,
  "channel": "field_cash",
  "idempotency_key": "PAY-DEVICE01-000123",
  "capture_timestamp": "2026-12-29T08:00:00Z"
}
```

## 11.4 Responses and Controls

| **HTTP code** | **Meaning**                                  |
|---------------|----------------------------------------------|
| 200 / 201     | Request successful / resource created        |
| 400 / 422     | Invalid request / business validation failed |
| 401 / 403     | Unauthenticated / not authorized             |
| 404 / 409     | Resource not found / conflict or duplicate   |
| 429           | Rate limit exceeded                          |
| 500 / 503     | Internal error / service unavailable         |

Use OpenAPI documentation for request/response schemas, authentication, validation rules and test cases. Repayment and disbursement APIs must be idempotent so a retry cannot create duplicate financial postings.

# CHAPTER 12: SECURITY AND THREAT MODEL

## 12.1 Security Objectives and Controls

| **Objective**   | **Controls**                                                                                                                |
|-----------------|-----------------------------------------------------------------------------------------------------------------------------|
| Confidentiality | Least-privilege RBAC; authentication; MFA for sensitive roles where supported; encryption; masking of sensitive identifiers |
| Integrity       | Input validation; approval authority checks; unique transaction references; idempotency; audit trail; controlled updates    |
| Availability    | Offline field capability; monitoring; backups; tested recovery and documented incident procedures                           |

## 12.2 Role-Based Access and Segregation of Duties

`prototype/backend/security.py` enforces least-privilege RBAC across **both** the 6-actor enterprise model and the 2-role operational Maker/Checker console, backed by database-level Segregation of Duties (`CHECK (maker_id <> checker_id)` in `tbl_approval_logs`) and SHA-256 hash-chained `tbl_audit_logs`:

| **Enterprise Role (`RBAC_MATRIX`)** | **Core Permissions / Restriction** |
|---------------------------------------|------------------------------------|
| `rural_borrower` | Read borrower profile, strategies, loans, and dashboard (`read_borrowers`, `read_loans`) |
| `field_credit_officer` | Sync offline events, manage groups, score loans, Maker approval, capture repayments (`cannot` Checker-approve or disburse) |
| `branch_underwriter` | Sync events, score loans, Maker or Checker approval (`maker_id <> checker_id` enforced per loan) |
| `risk_credit_committee` | Publish/hot-swap active `ScoringStrategy`, Checker approval, audit export/verify |
| `finance_treasury` | Disburse approved loans, capture repayments, run batch reconciliation, export/verify audit |
| `central_bank_auditor` | Read-only portfolio access, audit export/verify, tamper-detection simulation |

**2-Role Operational Mode (12-Step Lifecycle Console):**
- **`maker` (`USR-MAKER-01`):** Owns Steps 1 (Origination), 2 (KYC), 4 (Appraisal/DTI), 6 (Offer & Agreement), 7 (Collateral), and 10 (Repayment). Blocked (`403 Forbidden`) from Checker steps.
- **`checker` (`USR-CHECKER-02`):** Owns Steps 3 (Bureau & AML), 5 (Approval), 8 (FLEXCUBE Booking), 9 (Disbursement), 11 (Monitoring & NPL), and 12 (Close/Recover). Blocked (`403 Forbidden`) from Maker steps.

## 12.3 Threats and Mitigations

| **Threat**                      | **Impact**                                 | **Control**                                                        |
|---------------------------------|--------------------------------------------|--------------------------------------------------------------------|
| Unauthorized account access     | Exposure of borrower data                  | Strong authentication, MFA and access reviews                      |
| Lost/stolen device              | Offline data exposure                      | Encrypted local storage, app lock and device revocation            |
| Unauthorized record change      | Incorrect loan/financial data              | RBAC, validation and audit logging                                 |
| Duplicate repayment             | Incorrect balance                          | Unique references, idempotency and duplicate detection             |
| Network interception            | Data disclosure                            | HTTPS/TLS                                                          |
| Malicious upload                | Malware or unsafe files                    | File validation, scanning and isolated storage                     |
| Insider misuse                  | Fraud or privacy breach                    | Segregation of duties and monitoring                               |
| Database compromise / data loss | Exposure or loss of records                | Encryption, restricted access, backup and recovery                 |
| Sync conflict / API abuse       | Inconsistent records or service disruption | Server validation, conflict handling, rate limiting and monitoring |

## 12.4 Audit, Backup and Compliance

Audit records should capture user, action, affected entity, timestamp, result and relevant device/context. Logs must be protected against unauthorized alteration. Backups should be encrypted and restoration tested. Proposed academic recovery targets are RPO 15 minutes and RTO 4 hours; these require business and technical validation.

CCM must assess applicable National Bank of Cambodia requirements, KYC obligations, record retention, confidentiality and cybersecurity requirements before real deployment. This academic design does not itself establish regulatory compliance.

**CHAPTER 12 – SECURITY TESTING AND CONTROL CHECKLIST**

This checklist converts the security design into practical verification activities for the MFI-DLMS prototype and future implementation. Testing should use synthetic data and authorized test accounts.

| **Control area**  | **Test activity**                                                              | **Expected result**                                                                        |
|-------------------|--------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| Authentication    | Attempt login with valid, invalid and disabled accounts                        | Valid users authenticate; invalid/disabled accounts are denied and events logged           |
| Role-based access | Attempt approval, disbursement and user administration with unauthorized roles | Restricted action is blocked and recorded                                                  |
| Offline device    | Store test KYC data, lock device and revoke access                             | Local data remains encrypted; revoked device cannot continue authenticated synchronization |
| API security      | Send missing, malformed and unauthorized API requests                          | Request is rejected with safe error response; no sensitive data disclosed                  |
| Audit integrity   | Perform approval, rejection, repayment and role changes                        | User, timestamp, action and affected record are recorded                                   |
| Backup recovery   | Restore a test backup into a controlled recovery environment                   | Data is restored and recovery results are documented                                       |
| Synchronization   | Retry the same repayment request more than once                                | Only one financial posting is created                                                      |

Security acceptance should be based on recorded test evidence, not only a design description. Any failed control should be logged as a defect, assigned an owner and retested after remediation. The institution should approve retention periods, incident response responsibilities and access review frequency.

# CHAPTER 13: CLOUD DEPLOYMENT AND INFRASTRUCTURE

## 13.1 Proposed Deployment

A centralized cloud-hosted environment is proposed for the web portal, APIs, database, document storage and operations services. The cloud provider is not selected. The final choice must consider security, cost, availability, data governance and applicable regulatory requirements.

| **Infrastructure component**     | **Responsibility**                                          |
|----------------------------------|-------------------------------------------------------------|
| DNS and Web Application Firewall | Resolve system address and filter malicious traffic         |
| Load balancer                    | Distribute requests to healthy application instances        |
| Web/API instances                | Host portal and backend business services                   |
| Private database service         | Store structured borrower, loan and repayment data          |
| Encrypted object storage         | Store KYC and collateral documents                          |
| Identity/access management       | Control service and administrator access                    |
| Monitoring/logging               | Track performance, security events, errors and availability |
| Backup/DR storage                | Support recovery of database and documents                  |

## 13.2 Environment Separation

| **Environment** | **Purpose**                                        | **Access**                        |
|-----------------|----------------------------------------------------|-----------------------------------|
| Development     | Build and modify features; use synthetic/test data | Developers                        |
| UAT             | Validate workflows and requirements                | Business users, QA and IT         |
| Production      | Live operations and actual records                 | Authorized operational users only |

## 13.3 Availability, Scaling and Monitoring

- Use multiple application instances behind a load balancer where justified.

- Protect the database in a private network and restrict administrative access.

- Scale application instances as branches and transaction volumes grow.

- Monitor API response times, CPU/memory, database health, sync failures, security events, financial processing and backup completion.

- Maintain encrypted backups and a documented disaster recovery plan; test restoration regularly.

## 13.4 Deployment Stages and Risks

1.  Prepare cloud resources, network controls, environments, database, storage, backup and monitoring.

2.  Deploy backend services, web portal and mobile application; configure authentication and APIs.

3.  Complete functional, API, security, offline synchronization and UAT testing.

4.  Obtain approvals, deploy production release, verify service and monitor go-live.

5.  Provide post-go-live support, resolve defects and plan enhancements.

| **Risk**            | **Mitigation**                                     |
|---------------------|----------------------------------------------------|
| Internet disruption | Offline app and synchronization                    |
| Cloud outage        | Redundant application instances and recovery plan  |
| Data loss           | Automated encrypted backups and restoration tests  |
| Security incident   | Encryption, RBAC, monitoring and incident response |
| High cloud cost     | Resource monitoring and cost controls              |
| Deployment failure  | Tested release and rollback plan                   |

Chapter 13 completes the proposed technical design. Actual deployment topology, cloud region, replication and failover configuration must be selected during detailed implementation planning.

**CHAPTER 13 – DEPLOYMENT READINESS AND GO-LIVE CHECKLIST**

Before production launch, the project team should confirm that the cloud environment, application release, user training and operational support are ready. The following checklist provides a concise go-live control.

| **Workstream**     | **Readiness item**                                                                     | **Evidence required**                       |
|--------------------|----------------------------------------------------------------------------------------|---------------------------------------------|
| Infrastructure     | Production network, DNS, WAF, load balancing and private database are configured       | Approved architecture and deployment record |
| Security           | TLS, secrets management, RBAC, administrator access and logging are verified           | Security review and access matrix           |
| Data               | Migration, backup, restore and retention procedures are tested                         | Data validation and restore test results    |
| Application        | Functional, integration, offline sync, duplicate prevention and performance tests pass | Signed test report and defect status        |
| Business readiness | Loan products, credit rules, approval limits and templates are approved                | Business owner sign-off                     |
| People and support | Field officers, underwriters and Finance are trained; support escalation is defined    | Training attendance and support roster      |
| Release control    | Rollback plan, release approval and post-launch monitoring are ready                   | Change approval and go-live checklist       |

Production deployment should proceed only after business, IT, security and operational owners approve readiness. After launch, monitor application availability, synchronization failures, repayment exceptions, API errors, security alerts and user feedback. The team should conduct a post-implementation review and prioritize improvements based on evidence.

# FINAL CONCLUSION

The proposed MFI Digital Loan Management System is designed to address the three operational challenges in the CCM assignment scenario: slow paper-based loan processing, inconsistent credit assessment and manual repayment reconciliation. It combines an offline-capable mobile application with centralized web management, configurable assessment rules, controlled approval workflows, repayment tracking and audit trails.

The design provides a consistent foundation across requirements, BPMN, use cases, UML, database entities, architecture, APIs, security and deployment. The system is expected to reduce repeated manual work, improve information availability and strengthen financial accountability.

CCM is a fictional academic case study. Before real implementation, the design requires stakeholder validation, detailed technical feasibility assessment, regulatory and security review, approved credit policies, prototype testing and user acceptance.

## APPENDIX A: KEY REQUIREMENT TRACEABILITY

| **Requirement**                       | **Process / Model**     | **Physical Table / Live API (`rtm/living_rtm.csv`)** |
|---------------------------------------|-------------------------|------------------------------------------------------|
| FR-04 Borrower registration           | UC-01; BPMN-01          | `tbl_borrowers`; `GET /api/v1/mfi/borrowers` (`FR-01`) |
| FR-08 Loan application                | UC-02; BPMN-01          | `tbl_loans`, `tbl_loan_workflow`; `POST /api/v1/mfi/lifecycle/step/1-origination` |
| FR-14 Collateral photo                | UC-01/02; BPMN-01       | `tbl_collateral_assets`; `POST /api/v1/mfi/sync/events` (`FR-02`) |
| FR-16/18 Offline capture and sync     | Sequence model; BPMN-01 | `tbl_sync_idempotency`; `POST /api/v1/mfi/sync/events` (`NFR-01`, `NFR-02`) |
| FR-24/25 DTI and credit scoring       | UC-02; BPMN-02          | `tbl_loan_strategies`, `tbl_credit_scores`; `POST /api/v1/mfi/underwriting/score` (`FR-04`) |
| FR-29/31 Approval and escalation      | UC-03; BPMN-02          | `tbl_approval_logs`; `POST /api/v1/mfi/underwriting/approve` (`FR-05`) |
| FR-33/34 Disbursement and schedule    | UC-04; BPMN-03          | `tbl_loans`, `tbl_amortization_schedules`; `POST /api/v1/mfi/loans/{loan_id}/disburse` (`FR-06`) |
| FR-35/37 Repayment and reconciliation | UC-05; BPMN-04          | `tbl_repayments`, `tbl_recon_batches`; `POST /api/v1/mfi/repayments/capture`, `POST /api/v1/mfi/repayments/reconcile` (`FR-07`) |
| FR-41 Audit trail                     | All major processes     | `tbl_audit_logs`; `GET /api/v1/mfi/audit/verify`, `GET /api/v1/mfi/audit/export` (`FR-08`, `NFR-04`) |

## APPENDIX B: ITEMS TO COMPLETE BEFORE SUBMISSION

- Replace group member (6 members), lecturer, institution, and date placeholders.

- Verify rendered diagrams in `diagrams/rendered/` and `Master_System_Specification_Topic6_MFI.docx` match any final lecturer notation preferences.

- Confirm automated gates pass before submission (`python rtm/verify_rtm.py` and `python -m pytest prototype/tests -q`).

- Complete the full field-level data dictionary if required; this condensed version summarizes the 14 physical tables in `prototype/backend/schema.sql`.

- Add course-approved references and verify all Cambodia-specific legal/regulatory statements (NBC).

- Rehearse the live prototype demo (`uvicorn prototype.backend.app:app --port 8000`) and 15-minute presentation (`presentation/MFI_Topic6_Executive_Defense.pptx`).

End of condensed report.

# APPENDIX C: FUNCTIONAL REQUIREMENT REGISTER

The following register preserves all 43 functional requirement identifiers and concise descriptions from Chapter 3.

| **ID** | **Functional requirement**          | **Priority** |
|--------|-------------------------------------|--------------|
| FR-01  | User Login                          | Must Have    |
| FR-02  | Role-Based Access Control           | Must Have    |
| FR-03  | User Management                     | Must Have    |
| FR-04  | Borrower Registration               | Must Have    |
| FR-05  | Borrower Profile Management         | Must Have    |
| FR-06  | KYC Document Management             | Must Have    |
| FR-07  | Borrower Record Search              | Must Have    |
| FR-08  | Create Loan Application             | Must Have    |
| FR-09  | Loan Product Selection              | Must Have    |
| FR-10  | Loan Application Submission         | Must Have    |
| FR-11  | Application Status Tracking         | Must Have    |
| FR-12  | Application Modification            | Must Have    |
| FR-13  | Collateral Registration             | Must Have    |
| FR-14  | Collateral Photo Capture            | Must Have    |
| FR-15  | Group Guarantee Management          | Should Have  |
| FR-16  | Offline Data Capture                | Must Have    |
| FR-17  | Local Data Storage                  | Must Have    |
| FR-18  | Automatic Synchronization           | Must Have    |
| FR-19  | Synchronization Status              | Must Have    |
| FR-20  | Duplicate Prevention                | Must Have    |
| FR-21  | Synchronization Conflict Management | Must Have    |
| FR-22  | Income and Expense Recording        | Must Have    |
| FR-23  | Existing Debt Recording             | Must Have    |
| FR-24  | DTI Calculation                     | Must Have    |
| FR-25  | Credit Scoring                      | Must Have    |
| FR-26  | Credit Assessment Results           | Must Have    |
| FR-27  | Credit Rule Configuration           | Should Have  |
| FR-28  | Underwriter Review                  | Must Have    |
| FR-29  | Loan Approval                       | Must Have    |
| FR-30  | Loan Rejection                      | Must Have    |
| FR-31  | Approval Escalation                 | Must Have    |
| FR-32  | Approval History                    | Must Have    |
| FR-33  | Loan Disbursement Recording         | Must Have    |
| FR-34  | Repayment Schedule Generation       | Must Have    |
| FR-35  | Repayment Recording                 | Must Have    |
| FR-36  | Repayment Synchronization           | Must Have    |
| FR-37  | Repayment Reconciliation            | Must Have    |
| FR-38  | Outstanding Balance Tracking        | Must Have    |
| FR-39  | Loan Portfolio Reporting            | Must Have    |
| FR-40  | Repayment Reporting                 | Must Have    |
| FR-41  | Audit Trail                         | Must Have    |
| FR-42  | Management Dashboard                | Should Have  |
| FR-43  | Regulatory Reporting Support        | Should Have  |

# APPENDIX D: NON-FUNCTIONAL REQUIREMENT REGISTER

The numerical targets are proposed design objectives for the fictional case study and must be validated before implementation.

| **ID** | **Quality attribute**       | **Requirement**                                                                                                                                     |
|--------|-----------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------|
| NFR-01 | Response Time               | The central system should respond to 95% of normal user requests within 3 seconds under the defined expected workload.                              |
| NFR-02 | Data Synchronization        | The system should begin synchronizing pending records within 60 seconds after a stable internet connection becomes available.                       |
| NFR-03 | Concurrent Users            | The system should support at least 200 concurrent authenticated users under the initial design capacity.                                            |
| NFR-04 | Report Generation           | Standard operational reports should be generated within 10 seconds for the defined normal reporting workload.                                       |
| NFR-05 | Authentication              | The system must authenticate users before granting access to protected functions.                                                                   |
| NFR-06 | Authorization               | The system must enforce role-based access control to prevent unauthorized access to sensitive information.                                          |
| NFR-07 | Data Encryption             | Sensitive information must be encrypted during transmission and protected in local and central storage.                                             |
| NFR-08 | Audit Logging               | Important financial transactions, approval decisions and user activities must be recorded in tamper-resistant audit logs.                           |
| NFR-09 | Session Management          | The system must automatically expire inactive sessions according to configured security policies.                                                   |
| NFR-10 | Data Privacy                | Borrower personal and financial information must only be accessible to authorized users for legitimate business purposes.                           |
| NFR-11 | System Availability         | The central system should achieve at least 99.5% monthly availability, excluding approved maintenance windows.                                      |
| NFR-12 | Offline Availability        | Field credit officers must be able to perform approved offline activities without continuous internet connectivity.                                 |
| NFR-13 | Data Integrity              | The system must prevent incomplete, duplicated or inconsistent financial transactions.                                                              |
| NFR-14 | Backup and Recovery         | The central database must be backed up regularly and support recovery procedures.                                                                   |
| NFR-15 | Synchronization Reliability | Failed synchronization attempts must remain identifiable and retryable without creating duplicate transactions.                                     |
| NFR-16 | User-Friendly Interface     | The system should provide a simple interface suitable for employees with different levels of technical knowledge.                                   |
| NFR-17 | Language Support            | The system should support Khmer and English interfaces.                                                                                             |
| NFR-18 | Mobile Compatibility        | The mobile application should support the approved Android devices used by field credit officers.                                                   |
| NFR-19 | Error Messages              | The system should display clear messages when users enter invalid information or experience synchronization failures.                               |
| NFR-20 | Maintainability             | The system should use modular components so that individual functions can be updated without unnecessarily affecting other modules.                 |
| NFR-21 | Scalability                 | The architecture should support additional branches, users and loan applications as the institution expands.                                        |
| NFR-22 | Configurability             | Authorized administrators should be able to update approved loan products and credit assessment parameters without changing the entire application. |
| NFR-23 | Interoperability            | The system should support secure integration with approved external financial services through documented APIs.                                     |

# APPENDIX E: BUSINESS RULE REGISTER

This appendix consolidates the business rules defined in Chapter 3. Rules must be reviewed and approved by the institution before implementation.

| **Rule ID**                     | **Business rule**                                                                                                            |
|---------------------------------|------------------------------------------------------------------------------------------------------------------------------|
| BR-01                           | Each borrower must have a unique borrower identification number within the institution.                                      |
| BR-02                           | Required borrower identity information must be recorded before a loan application can be submitted.                          |
| BR-03                           | The system must check for potential duplicate borrower records using approved identification attributes.                     |
| BR-04                           | Only authorized personnel can create or modify borrower information.                                                         |
| BR-05                           | A loan application must be associated with an existing borrower profile.                                                     |
| BR-06                           | Each loan application must have a unique application reference number.                                                       |
| BR-07                           | The requested loan amount and repayment period must comply with the selected loan product's configured limits.               |
| BR-08                           | Required supporting documents must be attached or recorded before the application can be submitted.                          |
| BR-09                           | Submitted applications cannot be modified freely; changes must follow authorized amendment procedures.                       |
| BR-10                           | The system must calculate DTI using approved credit assessment formulas.                                                     |
| BR-11                           | Existing monthly debt obligations must be considered when assessing borrower repayment capacity.                             |
| BR-12                           | Credit scoring must follow centrally approved and configurable assessment rules.                                             |
| BR-13                           | Applications that fail configured assessment conditions must be flagged for authorized review.                               |
| BR-14                           | The credit assessment result must not automatically replace the institution's required human approval process.               |
| BR-15                           | Only authorized personnel can approve or reject loan applications.                                                           |
| BR-16                           | Loan approvals must follow the institution's delegated approval authority.                                                   |
| BR-17                           | Applications exceeding a user's approval authority must be escalated to the appropriate approving level.                     |
| BR-18                           | Rejected applications must contain a recorded reason for rejection.                                                          |
| BR-19                           | Every approval or rejection decision must be recorded in the audit trail.                                                    |
| BR-20                           | Loan disbursement can only be recorded after the required approval process is completed.                                     |
| BR-21                           | Every repayment transaction must have a unique transaction reference.                                                        |
| BR-22                           | The system must record the repayment amount, transaction date, borrower reference and responsible user.                      |
| BR-23                           | Repayment transactions recorded offline must be synchronized before they are included in the central reconciliation process. |
| BR-24                           | Duplicate repayment submissions must not result in duplicate financial postings.                                             |
| BR-25                           | The system must identify differences between expected and actual repayment records.                                          |
| BR-26                           | Financial transaction records must maintain an audit history and must not be silently deleted or overwritten.                |
| BR-27                           | Each offline transaction must have a unique identifier generated before synchronization.                                     |
| BR-28                           | Offline records must be stored securely on the mobile device.                                                                |
| BR-29                           | Synchronization must not create duplicate borrower, application or repayment records.                                        |
| BR-30                           | Conflicting updates to important records must be detected and resolved using approved rules or authorized review.            |
| BR-31                           | Users must be able to identify records that have not yet synchronized successfully.                                          |

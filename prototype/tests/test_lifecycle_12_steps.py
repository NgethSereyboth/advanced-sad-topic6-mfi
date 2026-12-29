"""End-to-end tests for the 12-step Loan Lifecycle flow (Maker / Checker)."""

from __future__ import annotations

from fastapi.testclient import TestClient

API = "/api/v1/mfi"
MAKER_HEADERS = {"X-User-Role": "Maker", "X-User-Id": "USR-MAKER-01"}
CHECKER_HEADERS = {"X-User-Role": "Checker", "X-User-Id": "USR-CHECKER-02"}


def _run_steps_1_to_9(client: TestClient, *, principal: float = 1500.0) -> str:
    # Step 1: Origination (Maker)
    r1 = client.post(
        f"{API}/lifecycle/step/1-origination",
        json={
            "channel": "branch",
            "branch_name": "Phnom Penh Main Branch",
            "principal_amount": principal,
            "term_months": 12,
            "annual_interest_rate": 18.0,
            "repayment_type": "declining",
            "purpose": "Farm pump",
        },
        headers=MAKER_HEADERS,
    )
    assert r1.status_code == 201, r1.text
    loan_id = r1.json()["loan_id"]
    assert r1.json()["workflow"]["completed_step"] == 1
    assert r1.json()["workflow"]["current_step"] == 2

    # Step 2: Application & KYC (Maker)
    r2 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/2-kyc",
        json={
            "full_name": "Sophea Chan",
            "national_id": f"KH-TEST-{loan_id}",
            "phone": "+855 12 111 222",
            "province": "Takeo",
            "monthly_income": 700.0,
            "existing_monthly_debt": 30.0,
            "docs_verified": {"id_card": True, "income_proof": True, "residence_cert": True},
            "consent_signed": True,
        },
        headers=MAKER_HEADERS,
    )
    assert r2.status_code == 200, r2.text
    assert r2.json()["workflow"]["completed_step"] == 2

    # Step 3: Bureau & AML check (Checker)
    r3 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/3-bureau-aml",
        json={
            "cbc_score": 730,
            "cbc_status": "clear",
            "aml_status": "clear",
            "blacklist_status": "clear",
            "decision": "clear",
        },
        headers=CHECKER_HEADERS,
    )
    assert r3.status_code == 200, r3.text
    assert r3.json()["workflow"]["completed_step"] == 3

    # Step 4: Credit appraisal — Cash flow & DSCR (Maker)
    r4 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/4-appraisal",
        json={
            "gross_monthly_income": 700.0,
            "monthly_expenses": 200.0,
            "existing_monthly_debt": 30.0,
            "strategy_id": "StandardDTI",
        },
        headers=MAKER_HEADERS,
    )
    assert r4.status_code == 200, r4.text
    s4 = r4.json()["workflow"]["stage_data"]["step_4"]
    assert s4["net_cash_flow"] == 500.0
    assert s4["dscr"] > 1.0

    # Step 5: Credit approval — By authority limit (Checker)
    r5 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/5-approval",
        json={"decision": "approved", "comments": "Within authority limit"},
        headers=CHECKER_HEADERS,
    )
    assert r5.status_code == 200, r5.text
    assert r5.json()["status"] == "approved"
    assert r5.json()["workflow"]["stage_data"]["step_5"]["authority_tier"].startswith("Branch Checker")

    # Step 6: Offer & agreement (Maker)
    r6 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/6-offer-agreement",
        json={
            "approved_rate": 18.0,
            "origination_fee_pct": 1.5,
            "repayment_type": "declining",
            "contract_ref": f"CTR-{loan_id}",
            "borrower_accepted": True,
        },
        headers=MAKER_HEADERS,
    )
    assert r6.status_code == 200, r6.text

    # Step 7: Collateral set-up (Maker)
    r7 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/7-collateral",
        json={
            "asset_type": "Land Title / Hard Title",
            "valuation_amount": 3000.0,
            "title_ref": f"TITLE-{loan_id}",
            "lien_status": "perfected",
        },
        headers=MAKER_HEADERS,
    )
    assert r7.status_code == 200, r7.text
    assert r7.json()["workflow"]["stage_data"]["step_7"]["ltv_pct"] == 50.0

    # Step 8: Account booking — FLEXCUBE (Checker)
    r8 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/8-account-booking",
        json={
            "flexcube_account_no": f"FC-{loan_id}",
            "gl_product_code": "MFI-GL-101",
            "booking_branch": "001-HQ",
        },
        headers=CHECKER_HEADERS,
    )
    assert r8.status_code == 200, r8.text

    # Step 9: Disbursement (Checker)
    r9 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/9-disbursement",
        json={
            "disbursement_channel": "BANK_TRANSFER",
            "transfer_ref": f"TXN-{loan_id}",
            "repayment_type": "declining",
        },
        headers=CHECKER_HEADERS,
    )
    assert r9.status_code == 200, r9.text
    assert r9.json()["status"] == "active"
    assert len(r9.json()["schedule"]) == 12
    return loan_id


def test_full_12_step_close_and_release_path(client: TestClient) -> None:
    loan_id = _run_steps_1_to_9(client)

    # Step 10: Repayment — pay off full loan (Maker)
    r10 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/10-repayment",
        json={"action": "pay_full"},
        headers=MAKER_HEADERS,
    )
    assert r10.status_code == 200, r10.text
    assert r10.json()["workflow"]["completed_step"] == 10

    # Step 11: Monitoring & NPL — Performing (Checker)
    r11 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/11-monitoring-npl",
        json={"days_past_due": 0, "classification": "PERFORMING"},
        headers=CHECKER_HEADERS,
    )
    assert r11.status_code == 200, r11.text
    assert r11.json()["workflow"]["stage_data"]["step_11"]["provisioning_pct"] == 1.0

    # Step 12: Close & Release (Checker)
    r12 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/12-close-recover",
        json={"resolution": "close_release", "lien_release_ref": f"REL-{loan_id}"},
        headers=CHECKER_HEADERS,
    )
    assert r12.status_code == 200, r12.text
    data = r12.json()
    assert data["status"] == "closed"
    assert data["workflow"]["completed_step"] == 12
    assert data["workflow"]["outcome"] == "closed_released"

    # Audit chain remains valid
    verify = client.get(f"{API}/audit/verify", headers=CHECKER_HEADERS)
    assert verify.status_code == 200
    assert verify.json()["valid"] is True


def test_full_12_step_npl_recover_path(client: TestClient) -> None:
    loan_id = _run_steps_1_to_9(client)

    # Step 10: Simulate overdue (Maker)
    r10 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/10-repayment",
        json={"action": "simulate_overdue"},
        headers=MAKER_HEADERS,
    )
    assert r10.status_code == 200, r10.text

    # Step 11: Monitoring & NPL — 95 DPD (Checker)
    r11 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/11-monitoring-npl",
        json={"days_past_due": 95, "classification": "LOSS_NPL"},
        headers=CHECKER_HEADERS,
    )
    assert r11.status_code == 200, r11.text
    assert r11.json()["status"] == "defaulted"
    assert r11.json()["workflow"]["stage_data"]["step_11"]["provisioning_pct"] == 100.0

    # Step 12: Recover & Enforce (Checker)
    r12 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/12-close-recover",
        json={"resolution": "recover_enforce", "recovery_amount": 1200.0},
        headers=CHECKER_HEADERS,
    )
    assert r12.status_code == 200, r12.text
    assert r12.json()["status"] == "defaulted"
    assert r12.json()["workflow"]["outcome"] == "recovered_enforced"


def test_sequential_gate_and_maker_checker_rbac(client: TestClient) -> None:
    # Step 1 as Maker
    r1 = client.post(
        f"{API}/lifecycle/step/1-origination",
        json={"channel": "digital_lead", "principal_amount": 1000.0},
        headers=MAKER_HEADERS,
    )
    assert r1.status_code == 201
    loan_id = r1.json()["loan_id"]

    # Trying to skip Step 2 and call Step 3 directly -> 409 Conflict
    r_skip = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/3-bureau-aml",
        json={"decision": "clear"},
        headers=CHECKER_HEADERS,
    )
    assert r_skip.status_code == 409

    # Complete Step 2 as Maker
    r2 = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/2-kyc",
        json={
            "full_name": "Test User",
            "national_id": f"KH-RBAC-{loan_id}",
            "monthly_income": 500,
            "consent_signed": True,
        },
        headers=MAKER_HEADERS,
    )
    assert r2.status_code == 200

    # Maker trying Checker-only Step 3 -> 403 Forbidden
    r_rbac = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/3-bureau-aml",
        json={"decision": "clear"},
        headers=MAKER_HEADERS,
    )
    assert r_rbac.status_code == 403

    # Same user ID as Maker trying to act as Checker -> 403 SoD Forbidden
    r_sod = client.post(
        f"{API}/lifecycle/loans/{loan_id}/step/3-bureau-aml",
        json={"decision": "clear"},
        headers={"X-User-Role": "Checker", "X-User-Id": "USR-MAKER-01"},
    )
    assert r_sod.status_code == 403

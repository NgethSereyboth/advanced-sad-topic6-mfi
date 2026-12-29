"""End-to-end verification of the MFI engine against TC-01..TC-10."""

from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from prototype.backend.amortization import ScheduleFactory
from prototype.backend.audit import GENESIS_HASH

API = "/api/v1/mfi"

FCO_HEADERS = {"X-User-Role": "Field Credit Officer", "X-User-Id": "USR-FCO-01"}
UW_HEADERS = {"X-User-Role": "Branch Underwriter", "X-User-Id": "USR-UW-02"}
RCC_HEADERS = {"X-User-Role": "Risk & Credit Committee", "X-User-Id": "USR-RCC-03"}
FIN_HEADERS = {"X-User-Role": "Finance / Treasury", "X-User-Id": "USR-FIN-04"}
AUD_HEADERS = {"X-User-Role": "Central Bank Auditor", "X-User-Id": "USR-AUD-05"}
RURAL_BORROWER_HEADERS = {"X-User-Role": "Rural Borrower", "X-User-Id": "USR-BRW-06"}

# Minimal valid 1x1 WebP (RIFF/WEBP/VP8 payload).
WEBP_B64 = "UklGRiIAAABXRUJQVlA4IBYAAAAwAQCdASoBAAEADsD+JaQAA3AAAAAA"
WEBP_BYTES = base64.b64decode(WEBP_B64, validate=True)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def open_db(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    return conn


def loan_origination_event(
    *,
    loan_id: str,
    idempotency_key: str,
    borrower_id: str = "BRW-1001",
    group_id: str = "GRP-101",
    principal_amount: float = 1200.0,
    annual_interest_rate: float = 18.0,
    term_months: int = 12,
    repayment_type: str = "declining",
    purpose: str = "TC e2e loan",
    webp_sha256: str | None = None,
    size_bytes: int = 512,
    strategy_id: str = "StandardDTI",
) -> dict:
    return {
        "event_type": "loan_origination",
        "idempotency_key": idempotency_key,
        "loan_id": loan_id,
        "borrower_id": borrower_id,
        "group_id": group_id,
        "principal_amount": principal_amount,
        "annual_interest_rate": annual_interest_rate,
        "term_months": term_months,
        "repayment_type": repayment_type,
        "purpose": purpose,
        "webp_sha256": webp_sha256 or sha256_hex(f"tc-collateral:{loan_id}".encode()),
        "size_bytes": size_bytes,
        "strategy_id": strategy_id,
    }


def audit_rows_for(conn: sqlite3.Connection, event_type: str) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM tbl_audit_logs WHERE event_type = ? ORDER BY audit_id",
        (event_type,),
    ).fetchall()


def test_tc01_sync_replay_10x_is_idempotent(client: TestClient, db_path: Path) -> None:
    event = loan_origination_event(
        loan_id="TC01-LOAN-001",
        idempotency_key="tc01-event-001",
        borrower_id="BRW-1001",
        group_id="GRP-101",
        principal_amount=1500.0,
    )
    batch = {"idempotency_key": "tc01-batch-001", "events": [event]}

    for attempt in range(10):
        res = client.post(f"{API}/sync/events", json=batch, headers=FCO_HEADERS)
        assert res.status_code == 202, res.text
        data = res.json()
        if attempt == 0:
            assert data["processed_count"] == 1
            assert data["duplicate_count"] == 0
            assert data["idempotent_replay"] is False
            assert data["status"] == "accepted"
            assert data["results"][0]["status"] == "synced"
            assert data["results"][0]["duplicate"] is False
        else:
            assert data["processed_count"] == 0
            assert data["duplicate_count"] == 1
            assert data["idempotent_replay"] is True

    # Replaying the same event in a new batch is also deduplicated by event key.
    new_batch = {"idempotency_key": "tc01-batch-002", "events": [event]}
    res = client.post(f"{API}/sync/events", json=new_batch, headers=FCO_HEADERS)
    assert res.status_code == 202, res.text
    data = res.json()
    assert data["processed_count"] == 0
    assert data["duplicate_count"] == 1
    assert data["idempotent_replay"] is False
    assert data["results"][0]["duplicate"] is True

    conn = open_db(db_path)
    try:
        loans = conn.execute(
            "SELECT COUNT(*) FROM tbl_loans WHERE loan_id = ?", ("TC01-LOAN-001",)
        ).fetchone()[0]
        borrowers = conn.execute("SELECT COUNT(*) FROM tbl_borrowers").fetchone()[0]
        collateral = conn.execute(
            "SELECT COUNT(*) FROM tbl_collateral_assets WHERE loan_id = ?",
            ("TC01-LOAN-001",),
        ).fetchone()[0]
    finally:
        conn.close()
    assert loans == 1
    assert borrowers == 12
    assert collateral == 1


def test_tc02_webp_sha256_integrity_valid_and_tampered(
    client: TestClient, db_path: Path
) -> None:
    good_sha = sha256_hex(WEBP_BYTES)
    valid_event = loan_origination_event(
        loan_id="TC02-LOAN-OK",
        idempotency_key="tc02-event-ok",
        borrower_id="BRW-1002",
        group_id="GRP-101",
        principal_amount=900.0,
        webp_sha256=good_sha,
        size_bytes=len(WEBP_BYTES),
    )
    valid_event["webp_base64"] = WEBP_B64

    res = client.post(
        f"{API}/sync/events",
        json={"idempotency_key": "tc02-batch-ok", "events": [valid_event]},
        headers=FCO_HEADERS,
    )
    assert res.status_code == 202, res.text
    data = res.json()
    assert data["processed_count"] == 1
    assert data["duplicate_count"] == 0
    assert data["results"][0]["collateral_count"] == 1

    conn = open_db(db_path)
    try:
        asset = conn.execute(
            "SELECT sha256_hash, size_bytes, verified FROM tbl_collateral_assets "
            "WHERE loan_id = ?",
            ("TC02-LOAN-OK",),
        ).fetchone()
    finally:
        conn.close()
    assert asset is not None
    assert asset["sha256_hash"] == good_sha
    assert asset["size_bytes"] == len(WEBP_BYTES)
    assert asset["verified"] == 1

    tampered_sha = sha256_hex(b"tampered-webp-bytes")
    tampered_event = loan_origination_event(
        loan_id="TC02-LOAN-BAD",
        idempotency_key="tc02-event-bad",
        borrower_id="BRW-1002",
        group_id="GRP-101",
        principal_amount=900.0,
        webp_sha256=tampered_sha,
        size_bytes=len(WEBP_BYTES),
    )
    tampered_event["webp_base64"] = WEBP_B64

    res = client.post(
        f"{API}/sync/events",
        json={"idempotency_key": "tc02-batch-bad", "events": [tampered_event]},
        headers=FCO_HEADERS,
    )
    assert res.status_code == 422, res.text
    detail = res.json()["detail"]
    assert "Collateral integrity check failed" in detail
    assert "sha256_mismatch" in detail

    conn = open_db(db_path)
    try:
        bad_loans = conn.execute(
            "SELECT COUNT(*) FROM tbl_loans WHERE loan_id = ?", ("TC02-LOAN-BAD",)
        ).fetchone()[0]
        bad_assets = conn.execute(
            "SELECT COUNT(*) FROM tbl_collateral_assets WHERE loan_id = ?",
            ("TC02-LOAN-BAD",),
        ).fetchone()[0]
        tamper_logs = [
            row
            for row in audit_rows_for(conn, "SECURITY_COLLATERAL_TAMPER")
            if row["entity_id"] == "TC02-LOAN-BAD"
        ]
    finally:
        conn.close()
    assert bad_loans == 0
    assert bad_assets == 0
    assert len(tamper_logs) == 1
    payload = json.loads(tamper_logs[0]["payload"])
    assert payload["reason"] == "sha256_mismatch"
    assert payload["claimed_sha256"] == tampered_sha
    assert payload["actual_sha256"] == good_sha


def test_tc03_group_quorum_rejects_below_three_and_accepts_three(
    client: TestClient, db_path: Path
) -> None:
    low_group = {
        "group_id": "GRP-TC03-LOW",
        "group_name": "TC03 Two Member Group",
        "province": "Takeo",
        "min_quorum": 3,
        "members": [{"borrower_id": "BRW-1006"}, {"borrower_id": "BRW-1007"}],
    }
    res = client.post(f"{API}/groups", json=low_group, headers=FCO_HEADERS)
    assert res.status_code == 201, res.text
    group_data = res.json()
    assert group_data["group_id"] == "GRP-TC03-LOW"
    assert group_data["member_count"] == 2
    assert group_data["meets_quorum"] is False

    rejected_event = loan_origination_event(
        loan_id="TC03-LOAN-REJECT",
        idempotency_key="tc03-event-reject",
        borrower_id="BRW-1006",
        group_id="GRP-TC03-LOW",
    )
    res = client.post(
        f"{API}/sync/events",
        json={"idempotency_key": "tc03-batch-reject", "events": [rejected_event]},
        headers=FCO_HEADERS,
    )
    assert res.status_code == 422, res.text
    detail = res.json()["detail"]
    assert "quorum" in detail.lower()

    conn = open_db(db_path)
    try:
        rejected_loans = conn.execute(
            "SELECT COUNT(*) FROM tbl_loans WHERE loan_id = ?", ("TC03-LOAN-REJECT",)
        ).fetchone()[0]
        quorum_logs = [
            row
            for row in audit_rows_for(conn, "SYNC_QUORUM_REJECTED")
            if row["entity_id"] == "GRP-TC03-LOW"
        ]
        accepted_members = conn.execute(
            "SELECT COUNT(*) FROM tbl_group_guarantees WHERE group_id = ?",
            ("GRP-103",),
        ).fetchone()[0]
    finally:
        conn.close()
    assert rejected_loans == 0
    assert len(quorum_logs) == 1
    assert accepted_members == 3

    accepted_event = loan_origination_event(
        loan_id="TC03-LOAN-OK",
        idempotency_key="tc03-event-ok",
        borrower_id="BRW-1009",
        group_id="GRP-103",
    )
    res = client.post(
        f"{API}/sync/events",
        json={"idempotency_key": "tc03-batch-ok", "events": [accepted_event]},
        headers=FCO_HEADERS,
    )
    assert res.status_code == 202, res.text
    data = res.json()
    assert data["processed_count"] == 1
    assert data["duplicate_count"] == 0

    conn = open_db(db_path)
    try:
        ok_loans = conn.execute(
            "SELECT COUNT(*) FROM tbl_loans WHERE loan_id = ?", ("TC03-LOAN-OK",)
        ).fetchone()[0]
    finally:
        conn.close()
    assert ok_loans == 1


def test_tc04_strategy_hot_swap_pins_rule_versions_and_changes_dti(
    client: TestClient, db_path: Path
) -> None:
    score_body = {
        "loan_id": "MFI-2026-00005",
        "monthly_income": 800,
        "existing_monthly_debt": 60,
        "principal_amount": 3000,
        "annual_interest_rate": 18,
        "term_months": 12,
        "repayment_type": "declining",
        "group_member_count": 5,
        "group_min_quorum": 3,
        "seasonal_factor": 0.5,
    }
    expected = [
        ("StandardDTI", "1.0", "COMMITTEE_REVIEW"),
        ("GroupGuaranteeDTI", "1.0", "AUTO_APPROVE"),
        ("SeasonalCashFlowDTI", "1.1", "DECLINE"),
    ]
    observed_dti: list[float] = []

    for strategy_id, rule_version, verdict in expected:
        swap = client.put(
            f"{API}/strategies/active",
            json={"strategy_id": strategy_id},
            headers=RCC_HEADERS,
        )
        assert swap.status_code == 200, swap.text
        swap_data = swap.json()
        assert swap_data["strategy_id"] == strategy_id
        assert swap_data["is_active"] is True
        assert swap_data["rule_version"] == rule_version
        assert swap_data["canonical_strategy"] == strategy_id

        scored = client.post(
            f"{API}/underwriting/score", json=score_body, headers=FCO_HEADERS
        )
        assert scored.status_code == 200, scored.text
        score_data = scored.json()
        assert score_data["strategy_id"] == strategy_id
        assert score_data["rule_version"] == rule_version
        assert score_data["verdict"] == verdict
        observed_dti.append(float(score_data["dti_ratio"]))

    assert len(set(observed_dti)) == 3

    conn = open_db(db_path)
    try:
        rows = conn.execute(
            "SELECT strategy_id, rule_version, verdict, dti_ratio "
            "FROM tbl_credit_scores WHERE loan_id = ? ORDER BY score_id DESC LIMIT 3",
            ("MFI-2026-00005",),
        ).fetchall()
        active_rows = conn.execute(
            "SELECT strategy_id FROM tbl_loan_strategies WHERE is_active = 1"
        ).fetchall()
    finally:
        conn.close()

    latest_three = list(reversed(rows))
    assert [
        (row["strategy_id"], row["rule_version"], row["verdict"])
        for row in latest_three
    ] == expected
    assert [float(row["dti_ratio"]) for row in latest_three] == observed_dti
    assert [row["strategy_id"] for row in active_rows] == ["SeasonalCashFlowDTI"]


def test_tc05_maker_checker_sod_blocks_same_user_then_distinct_checker_succeeds(
    client: TestClient, db_path: Path
) -> None:
    violation_body = {
        "loan_id": "MFI-2026-00005",
        "maker_id": "USR-FCO-01",
        "checker_id": "USR-FCO-01",
        "decision": "approved",
    }
    res = client.post(
        f"{API}/underwriting/approve", json=violation_body, headers=UW_HEADERS
    )
    assert res.status_code == 403, res.text
    assert "maker_id must differ from checker_id" in res.json()["detail"]

    conn = open_db(db_path)
    try:
        sod_logs = [
            row
            for row in audit_rows_for(conn, "SECURITY_SOD_VIOLATION")
            if row["entity_id"] == "MFI-2026-00005"
        ]
        approvals_before = conn.execute(
            "SELECT COUNT(*) FROM tbl_approval_logs WHERE loan_id = ?",
            ("MFI-2026-00005",),
        ).fetchone()[0]
        status_before = conn.execute(
            "SELECT status FROM tbl_loans WHERE loan_id = ?", ("MFI-2026-00005",)
        ).fetchone()[0]
    finally:
        conn.close()
    assert len(sod_logs) == 1
    sod_payload = json.loads(sod_logs[0]["payload"])
    assert sod_payload["maker_id"] == "USR-FCO-01"
    assert sod_payload["checker_id"] == "USR-FCO-01"
    assert approvals_before == 0
    assert status_before == "scored"

    approval_body = {
        "loan_id": "MFI-2026-00005",
        "maker_id": "USR-FCO-01",
        "checker_id": "USR-UW-02",
        "decision": "approved",
    }
    res = client.post(
        f"{API}/underwriting/approve", json=approval_body, headers=UW_HEADERS
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["loan_id"] == "MFI-2026-00005"
    assert data["maker_id"] == "USR-FCO-01"
    assert data["checker_id"] == "USR-UW-02"
    assert data["decision"] == "approved"
    assert data["loan_status"] == "approved"

    conn = open_db(db_path)
    try:
        approval = conn.execute(
            "SELECT * FROM tbl_approval_logs WHERE loan_id = ?",
            ("MFI-2026-00005",),
        ).fetchone()
        loan_status = conn.execute(
            "SELECT status FROM tbl_loans WHERE loan_id = ?", ("MFI-2026-00005",)
        ).fetchone()[0]
    finally:
        conn.close()
    assert approval is not None
    assert approval["maker_id"] == "USR-FCO-01"
    assert approval["checker_id"] == "USR-UW-02"
    assert approval["decision"] == "approved"
    assert loan_status == "approved"


def test_tc06_amortization_schedules_sum_exactly_for_all_types(
    client: TestClient,
) -> None:
    scenarios = [
        (Decimal("1200.00"), Decimal("18.00"), 12),
        (Decimal("2500.50"), Decimal("15.00"), 18),
        (Decimal("950.00"), Decimal("24.00"), 6),
    ]
    for schedule_type in ("flat", "declining", "seasonal"):
        for principal, annual_rate, term_months in scenarios:
            schedule = ScheduleFactory.create(
                float(principal),
                float(annual_rate),
                term_months,
                schedule_type,
                date(2026, 1, 15),
            )
            rows = schedule["rows"]
            assert schedule["schedule_type"] == schedule_type
            assert len(rows) == term_months == schedule["installment_count"]

            sum_principal = sum(
                Decimal(str(row["principal_component"])) for row in rows
            )
            sum_interest = sum(
                Decimal(str(row["interest_component"])) for row in rows
            )
            sum_installments = sum(
                Decimal(str(row["installment_amount"])) for row in rows
            )
            assert sum_principal == principal
            assert sum_installments == principal + sum_interest
            assert Decimal(str(schedule["total_principal"])) == principal
            assert Decimal(str(schedule["total_interest"])) == sum_interest
            assert Decimal(str(schedule["total_payable"])) == principal + sum_interest
            assert rows[-1]["balance_after"] == 0.0
            for row in rows:
                assert Decimal(str(row["installment_amount"])) == (
                    Decimal(str(row["principal_component"]))
                    + Decimal(str(row["interest_component"]))
                )

    # Also exercise schedule generation through the real disbursement route.
    res = client.post(
        f"{API}/loans/MFI-2026-00003/disburse",
        json={
            "repayment_type": "seasonal",
            "idempotency_key": "tc06-disburse-00003",
        },
        headers=FIN_HEADERS,
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["status"] == "active"
    assert data["schedule_type"] == "seasonal"
    assert data["installment_count"] == len(data["schedule"]) == 12
    rows = data["schedule"]
    sum_principal = sum(Decimal(str(r["principal_component"])) for r in rows)
    sum_interest = sum(Decimal(str(r["interest_component"])) for r in rows)
    sum_payable = sum(Decimal(str(r["installment_amount"])) for r in rows)
    assert sum_principal == Decimal(str(data["principal_amount"]))
    assert sum_interest == Decimal(str(data["total_interest"]))
    assert sum_payable == Decimal(str(data["total_payable"]))
    assert Decimal(str(data["total_payable"])) == (
        Decimal(str(data["principal_amount"])) + Decimal(str(data["total_interest"]))
    )
    assert rows[-1]["balance_after"] == 0.0


def test_tc07_offline_repayment_sync_reconciles_matched(
    client: TestClient, db_path: Path
) -> None:
    loans_res = client.get(f"{API}/loans", headers=FIN_HEADERS)
    assert loans_res.status_code == 200, loans_res.text
    loans = loans_res.json()
    assert isinstance(loans, list)
    loan = next(row for row in loans if row["loan_id"] == "MFI-2026-00001")
    installment = next(
        row for row in loan["schedule"] if row["installment_no"] == 3
    )
    amount = float(installment["installment_amount"])
    paid_before = float(loan["total_paid"])
    assert installment["status"] == "pending"
    assert installment["paid_amount"] == 0.0

    event = {
        "event_type": "repayment_capture",
        "idempotency_key": "tc07-offline-repayment-001",
        "loan_id": "MFI-2026-00001",
        "amount": amount,
        "installment_no": 3,
        "channel": "offline_field_receipt",
        "capture_timestamp": "2026-12-20T08:30:00Z",
        "receipt_ref": "RCPT-TC07-001",
    }
    res = client.post(
        f"{API}/sync/events",
        json={"idempotency_key": "tc07-sync-batch-001", "events": [event]},
        headers=FCO_HEADERS,
    )
    assert res.status_code == 202, res.text
    sync_data = res.json()
    assert sync_data["processed_count"] == 1
    assert sync_data["duplicate_count"] == 0
    result = sync_data["results"][0]
    assert result["event_type"] == "repayment_capture"
    assert result["recon_status"] == "matched"
    assert result["repayment_status"] == "matched"
    assert result["schedule_status"] == "paid"
    assert result["duplicate"] is False
    assert result["idempotency_key"] == "tc07-offline-repayment-001"
    batch_id = result["recon_batch_id"]

    recon = client.post(f"{API}/repayments/reconcile", json={}, headers=FIN_HEADERS)
    assert recon.status_code == 200, recon.text
    recon_data = recon.json()
    assert recon_data["discrepancy_batches"] == 0
    assert recon_data["matched_batches"] == recon_data["batches_checked"] >= 1
    matching_batches = [
        row for row in recon_data["batches"] if row["batch_id"] == batch_id
    ]
    assert len(matching_batches) == 1
    batch = matching_batches[0]
    assert batch["status"] == "matched"
    assert batch["matched_count"] == 1
    assert batch["discrepancy_count"] == 0
    assert float(batch["total_collected"]) == amount

    conn = open_db(db_path)
    try:
        repayment = conn.execute(
            "SELECT * FROM tbl_repayments WHERE idempotency_key = ?",
            ("tc07-offline-repayment-001",),
        ).fetchone()
        schedule_row = conn.execute(
            "SELECT * FROM tbl_amortization_schedules "
            "WHERE loan_id = ? AND installment_no = 3",
            ("MFI-2026-00001",),
        ).fetchone()
    finally:
        conn.close()
    assert repayment is not None
    assert repayment["status"] == "matched"
    assert repayment["recon_batch_id"] == batch_id
    assert schedule_row is not None
    assert schedule_row["status"] == "paid"
    assert float(schedule_row["paid_amount"]) == amount

    refreshed = client.get(f"{API}/loans", headers=FIN_HEADERS).json()
    loan_after = next(row for row in refreshed if row["loan_id"] == "MFI-2026-00001")
    installment_after = next(
        row for row in loan_after["schedule"] if row["installment_no"] == 3
    )
    assert installment_after["status"] == "paid"
    assert float(installment_after["paid_amount"]) == amount
    assert float(loan_after["total_paid"]) == pytest.approx(paid_before + amount)


def test_tc08_audit_verify_detects_direct_sql_tamper(
    client: TestClient, db_path: Path
) -> None:
    clean = client.get(f"{API}/audit/verify", headers=AUD_HEADERS)
    assert clean.status_code == 200, clean.text
    clean_data = clean.json()
    assert clean_data["valid"] is True
    assert clean_data["broken_at"] is None
    assert clean_data["reason"] is None
    assert clean_data["total_rows"] > 0
    assert clean_data["genesis_hash"] == GENESIS_HASH

    conn = open_db(db_path)
    try:
        target = conn.execute(
            "SELECT audit_id, payload FROM tbl_audit_logs "
            "ORDER BY audit_id DESC LIMIT 1"
        ).fetchone()
        assert target is not None
        tampered_id = int(target["audit_id"])
        conn.execute(
            "UPDATE tbl_audit_logs SET payload = ? WHERE audit_id = ?",
            (str(target["payload"]) + " ", tampered_id),
        )
        conn.commit()
    finally:
        conn.close()

    tampered = client.get(f"{API}/audit/verify", headers=AUD_HEADERS)
    assert tampered.status_code == 200, tampered.text
    tampered_data = tampered.json()
    assert tampered_data["valid"] is False
    assert tampered_data["broken_at"] == tampered_id
    assert "event_hash mismatch" in tampered_data["reason"]
    assert tampered_data["genesis_hash"] == GENESIS_HASH


def test_tc09_fifty_offline_events_lossless_and_retry_has_zero_duplicates(
    client: TestClient, db_path: Path
) -> None:
    conn = open_db(db_path)
    try:
        loans_before = conn.execute("SELECT COUNT(*) FROM tbl_loans").fetchone()[0]
        repayments_before = conn.execute(
            "SELECT COUNT(*) FROM tbl_repayments"
        ).fetchone()[0]
        collateral_before = conn.execute(
            "SELECT COUNT(*) FROM tbl_collateral_assets"
        ).fetchone()[0]
        due_rows = conn.execute(
            "SELECT installment_no, installment_amount FROM tbl_amortization_schedules "
            "WHERE loan_id = ? AND installment_no >= 3 ORDER BY installment_no",
            ("MFI-2026-00001",),
        ).fetchall()
    finally:
        conn.close()
    assert len(due_rows) == 10

    events: list[dict] = []
    for idx in range(40):
        events.append(
            loan_origination_event(
                loan_id=f"TC09-LOAN-{idx:03d}",
                idempotency_key=f"tc09-event-loan-{idx:03d}",
                borrower_id="BRW-1001",
                group_id="GRP-101",
                principal_amount=500.0,
                purpose=f"TC09 offline loan {idx:03d}",
            )
        )
    for row in due_rows:
        events.append(
            {
                "event_type": "repayment_capture",
                "idempotency_key": f"tc09-event-repay-{row['installment_no']}",
                "loan_id": "MFI-2026-00001",
                "amount": float(row["installment_amount"]),
                "installment_no": int(row["installment_no"]),
                "channel": "offline_field_receipt",
                "capture_timestamp": "2026-12-21T09:00:00Z",
            }
        )
    assert len(events) == 50

    batch = {"idempotency_key": "tc09-batch-001", "events": events}
    res = client.post(f"{API}/sync/events", json=batch, headers=FCO_HEADERS)
    assert res.status_code == 202, res.text
    data = res.json()
    assert data["processed_count"] == 50
    assert data["duplicate_count"] == 0
    assert data["idempotent_replay"] is False
    assert len(data["results"]) == 50
    assert all(result.get("duplicate") is False for result in data["results"])

    conn = open_db(db_path)
    try:
        loans_after = conn.execute("SELECT COUNT(*) FROM tbl_loans").fetchone()[0]
        repayments_after = conn.execute(
            "SELECT COUNT(*) FROM tbl_repayments"
        ).fetchone()[0]
        collateral_after = conn.execute(
            "SELECT COUNT(*) FROM tbl_collateral_assets"
        ).fetchone()[0]
        new_loans = conn.execute(
            "SELECT COUNT(*) FROM tbl_loans WHERE loan_id LIKE 'TC09-LOAN-%'"
        ).fetchone()[0]
        unpaid_seed = conn.execute(
            "SELECT COUNT(*) FROM tbl_amortization_schedules "
            "WHERE loan_id = ? AND installment_no >= 3 AND status <> 'paid'",
            ("MFI-2026-00001",),
        ).fetchone()[0]
        loan1_status = conn.execute(
            "SELECT status FROM tbl_loans WHERE loan_id = ?", ("MFI-2026-00001",)
        ).fetchone()[0]
    finally:
        conn.close()
    assert loans_after == loans_before + 40
    assert repayments_after == repayments_before + 10
    assert collateral_after == collateral_before + 40
    assert new_loans == 40
    assert unpaid_seed == 0
    assert loan1_status == "closed"

    # Same batch key replay: idempotent replay cache returns zero new rows.
    replay_same = client.post(f"{API}/sync/events", json=batch, headers=FCO_HEADERS)
    assert replay_same.status_code == 202, replay_same.text
    replay_same_data = replay_same.json()
    assert replay_same_data["processed_count"] == 0
    assert replay_same_data["duplicate_count"] == 50
    assert replay_same_data["idempotent_replay"] is True

    # New batch key with the same events: every event is deduplicated by event key.
    retry_batch = {"idempotency_key": "tc09-batch-retry-002", "events": events}
    replay_events = client.post(
        f"{API}/sync/events", json=retry_batch, headers=FCO_HEADERS
    )
    assert replay_events.status_code == 202, replay_events.text
    replay_events_data = replay_events.json()
    assert replay_events_data["processed_count"] == 0
    assert replay_events_data["duplicate_count"] == 50
    assert replay_events_data["idempotent_replay"] is False
    assert len(replay_events_data["results"]) == 50
    assert all(result.get("duplicate") is True for result in replay_events_data["results"])

    conn = open_db(db_path)
    try:
        loans_final = conn.execute("SELECT COUNT(*) FROM tbl_loans").fetchone()[0]
        repayments_final = conn.execute(
            "SELECT COUNT(*) FROM tbl_repayments"
        ).fetchone()[0]
        collateral_final = conn.execute(
            "SELECT COUNT(*) FROM tbl_collateral_assets"
        ).fetchone()[0]
    finally:
        conn.close()
    assert loans_final == loans_after
    assert repayments_final == repayments_after
    assert collateral_final == collateral_after


def test_tc10_fifty_concurrent_requests_and_rural_borrower_disburse_denied(
    client: TestClient, db_path: Path
) -> None:
    def fetch_stats(index: int):
        headers = FIN_HEADERS if index % 2 == 0 else AUD_HEADERS
        return client.get(f"{API}/dashboard/stats", headers=headers)

    with ThreadPoolExecutor(max_workers=10) as pool:
        responses = list(pool.map(fetch_stats, range(50)))

    statuses = [response.status_code for response in responses]
    assert statuses == [200] * 50
    for response in responses:
        assert response.json()["total_borrowers"] == 12

    res = client.post(
        f"{API}/loans/MFI-2026-00003/disburse",
        json={"schedule_type": "flat", "idempotency_key": "tc10-rural-disburse"},
        headers=RURAL_BORROWER_HEADERS,
    )
    assert res.status_code == 403, res.text
    assert "lacks permission 'disburse'" in res.json()["detail"]

    conn = open_db(db_path)
    try:
        loan_status = conn.execute(
            "SELECT status FROM tbl_loans WHERE loan_id = ?", ("MFI-2026-00003",)
        ).fetchone()[0]
        schedules = conn.execute(
            "SELECT COUNT(*) FROM tbl_amortization_schedules WHERE loan_id = ?",
            ("MFI-2026-00003",),
        ).fetchone()[0]
        denied_logs = [
            row
            for row in audit_rows_for(conn, "SECURITY_RBAC_DENIED")
            if row["entity_id"] == "MFI-2026-00003"
        ]
    finally:
        conn.close()
    assert loan_status == "approved"
    assert schedules == 0
    assert len(denied_logs) == 1
    denied_payload = json.loads(denied_logs[0]["payload"])
    assert denied_payload["required_permission"] == "disburse"
    assert denied_logs[0]["actor_role"] == "rural_borrower"

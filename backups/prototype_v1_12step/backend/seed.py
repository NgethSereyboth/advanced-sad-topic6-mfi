"""Realistic Cambodian rural microfinance seed dataset with hash-chained audit trail."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from . import db
from .amortization import ScheduleFactory, add_months
from .audit import GENESIS_HASH, emit_event, now_iso, verify_chain
from .security import sha256_hex, sign_approval_event, sign_hmac
from .strategies import build_strategy

STRATEGIES: list[dict[str, Any]] = [
    {
        "strategy_id": "StandardDTI",
        "strategy_name": "Standard Debt-to-Income (v1.0)",
        "strategy_type": "standard_dti",
        "rule_version": "1.0",
        "dti_threshold": 35.0,
        "committee_threshold": 55.0,
        "interest_rate": 18.0,
        "default_tenor_months": 12,
        "repayment_type": "declining",
        "group_guarantee_weight": 0.0,
        "seasonal_weight": 0.0,
        "is_active": 1,
        "description": "Baseline monthly DTI model using verified borrower income and existing debt.",
    },
    {
        "strategy_id": "GroupGuaranteeDTI",
        "strategy_name": "Group Guarantee Mitigated DTI (v1.0)",
        "strategy_type": "group_guarantee_dti",
        "rule_version": "1.0",
        "dti_threshold": 40.0,
        "committee_threshold": 60.0,
        "interest_rate": 16.0,
        "default_tenor_months": 12,
        "repayment_type": "declining",
        "group_guarantee_weight": 0.15,
        "seasonal_weight": 0.0,
        "is_active": 0,
        "description": "Applies a quorum-scaled discount for joint-and-several solidarity group guarantees.",
    },
    {
        "strategy_id": "SeasonalCashFlowDTI",
        "strategy_name": "Seasonal Cash-Flow DTI (v1.1)",
        "strategy_type": "seasonal_cash_flow_dti",
        "rule_version": "1.1",
        "dti_threshold": 42.0,
        "committee_threshold": 62.0,
        "interest_rate": 15.0,
        "default_tenor_months": 12,
        "repayment_type": "seasonal",
        "group_guarantee_weight": 0.05,
        "seasonal_weight": 0.20,
        "is_active": 0,
        "description": "Adjusts rural income for harvest and lean season cash-flow volatility.",
    },
]

GROUPS: list[dict[str, Any]] = [
    {
        "group_id": "GRP-101",
        "group_name": "Prek Koy Solidarity Group",
        "village": "Prek Koy",
        "commune": "Batheay",
        "district": "Batheay",
        "province": "Kampong Cham",
        "min_quorum": 3,
        "formed_date": "2024-03-12",
    },
    {
        "group_id": "GRP-102",
        "group_name": "Angkor Borei Rice Circle",
        "village": "Angkor Borei",
        "commune": "Angkor Borei",
        "district": "Angkor Borei",
        "province": "Takeo",
        "min_quorum": 3,
        "formed_date": "2023-11-04",
    },
    {
        "group_id": "GRP-103",
        "group_name": "Banan Pepper Growers",
        "village": "Tuol Ta Aek",
        "commune": "Banan",
        "district": "Banan",
        "province": "Battambang",
        "min_quorum": 3,
        "formed_date": "2025-01-20",
    },
]

BORROWERS: list[dict[str, Any]] = [
    {"borrower_id": "BRW-1001", "full_name": "Sokha Chan", "gender": "female", "province": "Kampong Cham", "village": "Prek Koy", "district": "Batheay", "monthly_income": 720.0, "existing_monthly_debt": 25.0, "kyc_status": "verified", "group_id": "GRP-101", "share": 20.0},
    {"borrower_id": "BRW-1002", "full_name": "Srey Mom", "gender": "female", "province": "Kampong Cham", "village": "Prek Koy", "district": "Batheay", "monthly_income": 420.0, "existing_monthly_debt": 15.0, "kyc_status": "verified", "group_id": "GRP-101", "share": 20.0},
    {"borrower_id": "BRW-1003", "full_name": "Vanna Ly", "gender": "male", "province": "Kampong Cham", "village": "Prek Koy", "district": "Batheay", "monthly_income": 560.0, "existing_monthly_debt": 20.0, "kyc_status": "verified", "group_id": "GRP-101", "share": 20.0},
    {"borrower_id": "BRW-1004", "full_name": "Dara Kim", "gender": "male", "province": "Kampong Cham", "village": "Prek Koy", "district": "Batheay", "monthly_income": 610.0, "existing_monthly_debt": 30.0, "kyc_status": "verified", "group_id": "GRP-101", "share": 20.0},
    {"borrower_id": "BRW-1005", "full_name": "Sophea Meas", "gender": "female", "province": "Kampong Cham", "village": "Prek Koy", "district": "Batheay", "monthly_income": 480.0, "existing_monthly_debt": 10.0, "kyc_status": "verified", "group_id": "GRP-101", "share": 20.0},
    {"borrower_id": "BRW-1006", "full_name": "Chantha Nou", "gender": "female", "province": "Takeo", "village": "Angkor Borei", "district": "Angkor Borei", "monthly_income": 950.0, "existing_monthly_debt": 30.0, "kyc_status": "verified", "group_id": "GRP-102", "share": 25.0},
    {"borrower_id": "BRW-1007", "full_name": "Rithy Keo", "gender": "male", "province": "Takeo", "village": "Angkor Borei", "district": "Angkor Borei", "monthly_income": 520.0, "existing_monthly_debt": 20.0, "kyc_status": "verified", "group_id": "GRP-102", "share": 25.0},
    {"borrower_id": "BRW-1008", "full_name": "Bopha Seng", "gender": "female", "province": "Takeo", "village": "Angkor Borei", "district": "Angkor Borei", "monthly_income": 450.0, "existing_monthly_debt": 12.0, "kyc_status": "pending", "group_id": "GRP-102", "share": 25.0},
    {"borrower_id": "BRW-1009", "full_name": "Samnang Tep", "gender": "male", "province": "Battambang", "village": "Tuol Ta Aek", "district": "Banan", "monthly_income": 420.0, "existing_monthly_debt": 35.0, "kyc_status": "verified", "group_id": "GRP-103", "share": 33.34},
    {"borrower_id": "BRW-1010", "full_name": "Nary Pov", "gender": "female", "province": "Takeo", "village": "Angkor Borei", "district": "Angkor Borei", "monthly_income": 390.0, "existing_monthly_debt": 8.0, "kyc_status": "verified", "group_id": "GRP-102", "share": 25.0},
    {"borrower_id": "BRW-1011", "full_name": "Kosal Hour", "gender": "male", "province": "Battambang", "village": "Tuol Ta Aek", "district": "Banan", "monthly_income": 500.0, "existing_monthly_debt": 25.0, "kyc_status": "verified", "group_id": "GRP-103", "share": 33.33},
    {"borrower_id": "BRW-1012", "full_name": "Malis Doeun", "gender": "female", "province": "Battambang", "village": "Tuol Ta Aek", "district": "Banan", "monthly_income": 380.0, "existing_monthly_debt": 10.0, "kyc_status": "verified", "group_id": "GRP-103", "share": 33.33},
]

LOAN_SPECS: list[dict[str, Any]] = [
    {
        "loan_id": "MFI-2026-00001",
        "borrower_id": "BRW-1001",
        "group_id": "GRP-101",
        "strategy_id": "StandardDTI",
        "principal_amount": 2500.0,
        "annual_interest_rate": 18.0,
        "term_months": 12,
        "repayment_type": "declining",
        "purpose": "Rice mill expansion",
        "maker_id": "USR-FCO-01",
        "checker_id": "USR-UW-02",
        "final_status": "active",
        "disburse_months_ago": 2,
        "capture_installments": [1, 2],
    },
    {
        "loan_id": "MFI-2026-00002",
        "borrower_id": "BRW-1003",
        "group_id": "GRP-101",
        "strategy_id": "SeasonalCashFlowDTI",
        "principal_amount": 1800.0,
        "annual_interest_rate": 15.0,
        "term_months": 12,
        "repayment_type": "seasonal",
        "purpose": "Vegetable plot irrigation pump",
        "maker_id": "USR-FCO-01",
        "checker_id": "USR-UW-02",
        "final_status": "active",
        "disburse_months_ago": 1,
        "capture_installments": [1],
        "capture_month": 11,
    },
    {
        "loan_id": "MFI-2026-00003",
        "borrower_id": "BRW-1006",
        "group_id": "GRP-102",
        "strategy_id": "StandardDTI",
        "principal_amount": 3200.0,
        "annual_interest_rate": 18.0,
        "term_months": 12,
        "repayment_type": "declining",
        "purpose": "Fish pond feed purchase",
        "maker_id": "USR-FCO-02",
        "checker_id": "USR-UW-03",
        "final_status": "approved",
    },
    {
        "loan_id": "MFI-2026-00004",
        "borrower_id": "BRW-1009",
        "group_id": "GRP-103",
        "strategy_id": "GroupGuaranteeDTI",
        "principal_amount": 3000.0,
        "annual_interest_rate": 16.0,
        "term_months": 18,
        "repayment_type": "declining",
        "purpose": "Black pepper post-harvest processing",
        "maker_id": "USR-FCO-03",
        "checker_id": None,
        "final_status": "pending",
    },
    {
        "loan_id": "MFI-2026-00005",
        "borrower_id": "BRW-1002",
        "group_id": "GRP-101",
        "strategy_id": "StandardDTI",
        "principal_amount": 1200.0,
        "annual_interest_rate": 18.0,
        "term_months": 12,
        "repayment_type": "flat",
        "purpose": "Tailoring machine",
        "maker_id": "USR-FCO-01",
        "checker_id": None,
        "final_status": "scored",
    },
]


def _strategy_row(conn, strategy_id: str) -> dict[str, Any]:
    row = conn.execute(
        "SELECT * FROM tbl_loan_strategies WHERE strategy_id = ?", (strategy_id,)
    ).fetchone()
    if row is None:
        raise RuntimeError(f"seed strategy missing: {strategy_id}")
    return dict(row)


def _insert_audit(
    conn,
    event_type: str,
    *,
    entity_type: str | None,
    entity_id: str | None,
    actor_id: str,
    actor_role: str,
    payload: dict[str, Any],
) -> None:
    emit_event(
        conn,
        event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_id=actor_id,
        actor_role=actor_role,
        payload=payload,
    )


def _seed_repayment(
    conn,
    loan_id: str,
    installment_no: int,
    *,
    captured_by: str,
    repayment_seq: int,
) -> str:
    sched = conn.execute(
        "SELECT * FROM tbl_amortization_schedules WHERE loan_id = ? AND installment_no = ?",
        (loan_id, installment_no),
    ).fetchone()
    if sched is None:
        raise RuntimeError(f"missing schedule for {loan_id} installment {installment_no}")
    amount = float(sched["installment_amount"])
    captured_date = str(sched["due_date"])
    capture_ts = f"{captured_date}T09:15:00Z"
    batch_ref = f"RCB-SEED-{repayment_seq:04d}"
    stamp = now_iso()
    cur = conn.execute(
        """
        INSERT INTO tbl_recon_batches
            (batch_ref, status, total_collected, matched_count, discrepancy_count,
             notes, created_at, updated_at)
        VALUES (?, 'matched', ?, 1, 0, ?, ?, ?)
        """,
        (batch_ref, amount, f"Seeded auto-recon for {loan_id} installment {installment_no}", stamp, stamp),
    )
    batch_id = cur.lastrowid
    repayment_id = f"REP-2026-{repayment_seq:05d}"
    remaining_principal_row = conn.execute(
        """
        SELECT COALESCE(SUM(principal_component), 0) AS remaining
        FROM tbl_amortization_schedules
        WHERE loan_id = ? AND installment_no > ?
        """,
        (loan_id, installment_no),
    ).fetchone()
    remaining_principal = float(
        Decimal(str(remaining_principal_row["remaining"])).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    )
    signature_payload = {
        "type": "repayment_receipt",
        "loan_id": loan_id,
        "amount": amount,
        "installment_id": sched["installment_id"],
        "idempotency_key": f"seed-repayment-{repayment_seq:04d}",
        "capture_timestamp": capture_ts,
    }
    conn.execute(
        """
        INSERT INTO tbl_repayments
            (repayment_id, loan_id, schedule_id, installment_id, amount,
             idempotency_key, capture_timestamp, received_at, channel,
             captured_by, signature, status, discrepancy_reason,
             recon_batch_id, remaining_principal, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'matched', NULL, ?, ?, ?)
        """,
        (
            repayment_id,
            loan_id,
            sched["schedule_id"],
            sched["installment_id"],
            amount,
            f"seed-repayment-{repayment_seq:04d}",
            capture_ts,
            stamp,
            "offline_field_receipt",
            captured_by,
            sign_hmac(signature_payload),
            batch_id,
            remaining_principal,
            stamp,
        ),
    )
    conn.execute(
        "UPDATE tbl_amortization_schedules SET status = 'paid', paid_amount = ?, paid_at = ? "
        "WHERE schedule_id = ?",
        (amount, capture_ts, sched["schedule_id"]),
    )
    _insert_audit(
        conn,
        "REPAYMENT_CAPTURED",
        entity_type="repayment",
        entity_id=repayment_id,
        actor_id=captured_by,
        actor_role="field_credit_officer",
        payload={
            "repayment_id": repayment_id,
            "loan_id": loan_id,
            "installment_id": sched["installment_id"],
            "amount": amount,
            "remaining_principal": remaining_principal,
            "capture_timestamp": capture_ts,
        },
    )
    _insert_audit(
        conn,
        "RECONCILIATION_MATCHED",
        entity_type="recon_batch",
        entity_id=batch_ref,
        actor_id="SYSTEM-RECON",
        actor_role="system",
        payload={
            "batch_ref": batch_ref,
            "repayment_id": repayment_id,
            "loan_id": loan_id,
            "status": "matched",
            "amount": amount,
        },
    )
    return repayment_id


def _seed_loan(conn, spec: dict[str, Any], counter: dict[str, int]) -> None:
    loan_id = spec["loan_id"]
    today = date.today()
    created_at = now_iso()
    borrower = conn.execute(
        "SELECT * FROM tbl_borrowers WHERE borrower_id = ?", (spec["borrower_id"],)
    ).fetchone()
    group = conn.execute(
        "SELECT * FROM tbl_groups WHERE group_id = ?", (spec["group_id"],)
    ).fetchone()
    strategy = _strategy_row(conn, spec["strategy_id"])
    member_count = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_group_guarantees WHERE group_id = ?",
        (spec["group_id"],),
    ).fetchone()["c"]
    collateral_bytes = f"seed-webp-collateral:{loan_id}".encode("utf-8")
    collateral_hash = sha256_hex(collateral_bytes)
    collateral_uri = f"s3://mfi-collateral/{group['province'].lower().replace(' ', '-')}/{loan_id}.webp"
    idem_key = f"seed-loan-{loan_id}"

    conn.execute(
        """
        INSERT INTO tbl_loans
            (loan_id, borrower_id, group_id, strategy_id, principal_amount,
             annual_interest_rate, term_months, repayment_type, purpose, status,
             idempotency_key, maker_id, created_by, created_at, synced_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'synced', ?, ?, ?, ?, ?, ?)
        """,
        (
            loan_id,
            spec["borrower_id"],
            spec["group_id"],
            spec["strategy_id"],
            spec["principal_amount"],
            spec["annual_interest_rate"],
            spec["term_months"],
            spec["repayment_type"],
            spec["purpose"],
            idem_key,
            spec["maker_id"],
            spec["maker_id"],
            created_at,
            created_at,
            created_at,
        ),
    )
    conn.execute(
        """
        INSERT INTO tbl_collateral_assets
            (loan_id, webp_uri, sha256_hash, size_bytes, verified, created_at)
        VALUES (?, ?, ?, ?, 1, ?)
        """,
        (loan_id, collateral_uri, collateral_hash, len(collateral_bytes), created_at),
    )
    _insert_audit(
        conn,
        "LOAN_ORIGINATION_SYNCED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=spec["maker_id"],
        actor_role="field_credit_officer",
        payload={
            "loan_id": loan_id,
            "borrower_id": spec["borrower_id"],
            "group_id": spec["group_id"],
            "principal_amount": spec["principal_amount"],
            "strategy_id": spec["strategy_id"],
            "group_member_count": member_count,
            "min_quorum": group["min_quorum"],
            "collateral": [{"webp_uri": collateral_uri, "sha256_hash": collateral_hash}],
        },
    )

    start_estimate = today
    if spec.get("disburse_months_ago"):
        start_estimate = add_months(today, -int(spec["disburse_months_ago"]))
    context: dict[str, Any] = {
        "monthly_income": borrower["monthly_income"],
        "existing_monthly_debt": borrower["existing_monthly_debt"],
        "principal_amount": spec["principal_amount"],
        "annual_interest_rate": spec["annual_interest_rate"],
        "term_months": spec["term_months"],
        "repayment_type": spec["repayment_type"],
        "start_date": start_estimate.isoformat(),
        "group_member_count": member_count,
        "group_min_quorum": group["min_quorum"],
    }
    if spec.get("capture_month") is not None:
        context["capture_month"] = spec["capture_month"]
    strategy_impl = build_strategy(strategy["strategy_id"], strategy)
    score = strategy_impl.score(context)

    score_cur = conn.execute(
        """
        INSERT INTO tbl_credit_scores
            (loan_id, strategy_id, dti_ratio, verdict, rule_version,
             breakdown_json, scored_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            loan_id,
            strategy["strategy_id"],
            score["dti_ratio"],
            score["verdict"],
            score["rule_version"],
            json.dumps(score["breakdown"], sort_keys=True),
            spec["maker_id"],
            created_at,
        ),
    )
    if score["verdict"] == "COMMITTEE_REVIEW":
        next_status = "pending"
    elif score["verdict"] == "DECLINE":
        next_status = "rejected"
    else:
        next_status = "scored"
    conn.execute(
        "UPDATE tbl_loans SET status = ?, scored_at = ?, updated_at = ? WHERE loan_id = ?",
        (next_status, created_at, created_at, loan_id),
    )
    _insert_audit(
        conn,
        "LOAN_SCORED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=spec["maker_id"],
        actor_role="field_credit_officer",
        payload={
            "loan_id": loan_id,
            "score_id": score_cur.lastrowid,
            "strategy_id": strategy["strategy_id"],
            "rule_version": score["rule_version"],
            "dti_ratio": score["dti_ratio"],
            "verdict": score["verdict"],
        },
    )

    final_status = spec["final_status"]
    if final_status in ("approved", "active"):
        checker_id = spec["checker_id"]
        approval_ts = now_iso()
        conn.execute(
            """
            INSERT INTO tbl_approval_logs
                (loan_id, maker_id, checker_id, maker_role, checker_role,
                 decision, comments, ed25519_sig, created_at)
            VALUES (?, ?, ?, 'field_credit_officer', 'branch_underwriter',
                    'approved', ?, ?, ?)
            """,
            (
                loan_id,
                spec["maker_id"],
                checker_id,
                "Seeded committee approval",
                sign_approval_event(loan_id, spec["maker_id"], checker_id, "approved"),
                approval_ts,
            ),
        )
        conn.execute(
            "UPDATE tbl_loans SET status = 'approved', approved_at = ?, updated_at = ? "
            "WHERE loan_id = ?",
            (approval_ts, approval_ts, loan_id),
        )
        _insert_audit(
            conn,
            "LOAN_APPROVED",
            entity_type="loan",
            entity_id=loan_id,
            actor_id=checker_id,
            actor_role="branch_underwriter",
            payload={
                "loan_id": loan_id,
                "maker_id": spec["maker_id"],
                "checker_id": checker_id,
                "decision": "approved",
            },
        )

    if final_status == "active":
        disburse_date = add_months(today, -int(spec.get("disburse_months_ago", 1)))
        disbursed_ts = f"{disburse_date.isoformat()}T10:00:00Z"
        schedule = ScheduleFactory.create(
            spec["principal_amount"],
            spec["annual_interest_rate"],
            spec["term_months"],
            spec["repayment_type"],
            disburse_date,
        )
        for row in schedule["rows"]:
            conn.execute(
                """
                INSERT INTO tbl_amortization_schedules
                    (installment_id, loan_id, installment_no, due_date,
                     opening_balance, installment_amount, principal_component,
                     interest_component, balance_after, status, paid_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', 0)
                """,
                (
                    f"{loan_id}-INS-{row['installment_no']:03d}",
                    loan_id,
                    row["installment_no"],
                    row["due_date"],
                    row["opening_balance"],
                    row["installment_amount"],
                    row["principal_component"],
                    row["interest_component"],
                    row["balance_after"],
                ),
            )
        conn.execute(
            "UPDATE tbl_loans SET status = 'active', disbursed_at = ?, updated_at = ? "
            "WHERE loan_id = ?",
            (disbursed_ts, disbursed_ts, loan_id),
        )
        _insert_audit(
            conn,
            "LOAN_DISBURSED",
            entity_type="loan",
            entity_id=loan_id,
            actor_id="USR-FIN-01",
            actor_role="finance_treasury",
            payload={
                "loan_id": loan_id,
                "principal_amount": spec["principal_amount"],
                "disbursed_at": disbursed_ts,
                "repayment_type": spec["repayment_type"],
            },
        )
        _insert_audit(
            conn,
            "AMORTIZATION_SCHEDULE_CREATED",
            entity_type="loan",
            entity_id=loan_id,
            actor_id="USR-FIN-01",
            actor_role="finance_treasury",
            payload={
                "loan_id": loan_id,
                "schedule_type": schedule["schedule_type"],
                "total_principal": schedule["total_principal"],
                "total_interest": schedule["total_interest"],
                "total_payable": schedule["total_payable"],
                "installment_count": schedule["installment_count"],
            },
        )
        for installment_no in spec.get("capture_installments", []):
            counter["repayments"] += 1
            _seed_repayment(
                conn,
                loan_id,
                int(installment_no),
                captured_by="USR-FCO-01",
                repayment_seq=counter["repayments"],
            )


def seed_database(
    *, reset: bool = True, db_path: str | None = None
) -> dict[str, Any]:
    """Create (or reset and create) the realistic demo dataset."""
    if reset:
        db.reset_db(db_path)
    else:
        db.init_db(db_path)
    conn = db.get_connection(db_path)
    try:
        existing = conn.execute("SELECT COUNT(*) AS c FROM tbl_borrowers").fetchone()["c"]
        if not reset and existing > 0:
            verification = verify_chain(conn)
            return {
                "seeded": False,
                "already_populated": True,
                "database_path": str(db.get_db_path(db_path)),
                "borrowers": existing,
                "audit_verified": verification["valid"],
                "audit_head_hash": verification["head_hash"],
            }

        stamp = now_iso()
        for strategy in STRATEGIES:
            conn.execute(
                """
                INSERT INTO tbl_loan_strategies
                    (strategy_id, strategy_name, strategy_type, rule_version,
                     dti_threshold, committee_threshold, interest_rate,
                     default_tenor_months, repayment_type,
                     group_guarantee_weight, seasonal_weight, is_active,
                     description, created_by, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'USR-RISK-01', ?, ?)
                """,
                (
                    strategy["strategy_id"],
                    strategy["strategy_name"],
                    strategy["strategy_type"],
                    strategy["rule_version"],
                    strategy["dti_threshold"],
                    strategy["committee_threshold"],
                    strategy["interest_rate"],
                    strategy["default_tenor_months"],
                    strategy["repayment_type"],
                    strategy["group_guarantee_weight"],
                    strategy["seasonal_weight"],
                    strategy["is_active"],
                    strategy["description"],
                    stamp,
                    stamp,
                ),
            )
            _insert_audit(
                conn,
                "STRATEGY_CONFIGURED",
                entity_type="loan_strategy",
                entity_id=strategy["strategy_id"],
                actor_id="USR-RISK-01",
                actor_role="risk_credit_committee",
                payload={
                    "strategy_id": strategy["strategy_id"],
                    "strategy_type": strategy["strategy_type"],
                    "rule_version": strategy["rule_version"],
                    "dti_threshold": strategy["dti_threshold"],
                    "committee_threshold": strategy["committee_threshold"],
                    "is_active": bool(strategy["is_active"]),
                },
            )

        for group in GROUPS:
            conn.execute(
                """
                INSERT INTO tbl_groups
                    (group_id, group_name, village, commune, district, province,
                     min_quorum, formed_date, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    group["group_id"],
                    group["group_name"],
                    group["village"],
                    group["commune"],
                    group["district"],
                    group["province"],
                    group["min_quorum"],
                    group["formed_date"],
                    stamp,
                ),
            )
            _insert_audit(
                conn,
                "GROUP_CREATED",
                entity_type="group",
                entity_id=group["group_id"],
                actor_id="USR-FCO-01",
                actor_role="field_credit_officer",
                payload={
                    "group_id": group["group_id"],
                    "group_name": group["group_name"],
                    "province": group["province"],
                    "min_quorum": group["min_quorum"],
                },
            )

        for idx, borrower in enumerate(BORROWERS, start=1):
            photo_hash = sha256_hex(f"seed-kyc-webp:{borrower['borrower_id']}".encode())
            national_id = f"KH-{borrower['province'][:2].upper()}-{100000 + idx:06d}"
            phone = f"+855 12 {300 + idx:03d} {400 + idx:03d}"
            conn.execute(
                """
                INSERT INTO tbl_borrowers
                    (borrower_id, full_name, national_id, phone, gender,
                     village, district, province, monthly_income,
                     existing_monthly_debt, kyc_status, group_id, photo_sha256, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    borrower["borrower_id"],
                    borrower["full_name"],
                    national_id,
                    phone,
                    borrower["gender"],
                    borrower["village"],
                    borrower["district"],
                    borrower["province"],
                    borrower["monthly_income"],
                    borrower["existing_monthly_debt"],
                    borrower["kyc_status"],
                    borrower["group_id"],
                    photo_hash,
                    stamp,
                ),
            )
            _insert_audit(
                conn,
                "BORROWER_KYC_VERIFIED" if borrower["kyc_status"] == "verified" else "BORROWER_KYC_CAPTURED",
                entity_type="borrower",
                entity_id=borrower["borrower_id"],
                actor_id="USR-FCO-01",
                actor_role="field_credit_officer",
                payload={
                    "borrower_id": borrower["borrower_id"],
                    "full_name": borrower["full_name"],
                    "kyc_status": borrower["kyc_status"],
                    "province": borrower["province"],
                    "photo_sha256": photo_hash,
                },
            )

        for borrower in BORROWERS:
            consent_payload = {
                "type": "group_guarantee_consent",
                "group_id": borrower["group_id"],
                "borrower_id": borrower["borrower_id"],
                "guarantee_share_pct": borrower["share"],
            }
            conn.execute(
                """
                INSERT INTO tbl_group_guarantees
                    (group_id, borrower_id, guarantee_share_pct, consent_signature, joined_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    borrower["group_id"],
                    borrower["borrower_id"],
                    borrower["share"],
                    sign_hmac(consent_payload),
                    stamp,
                ),
            )
            _insert_audit(
                conn,
                "GROUP_GUARANTEE_LINKED",
                entity_type="group_guarantee",
                entity_id=f"{borrower['group_id']}:{borrower['borrower_id']}",
                actor_id=borrower["borrower_id"],
                actor_role="rural_borrower",
                payload=consent_payload,
            )

        counter = {"repayments": 0}
        for spec in LOAN_SPECS:
            _seed_loan(conn, spec, counter)
            loan_row = conn.execute(
                "SELECT * FROM tbl_loans WHERE loan_id = ?", (spec["loan_id"],)
            ).fetchone()
            if loan_row is not None:
                step_map = {
                    "active": (10, 9, "in_progress"),
                    "approved": (6, 5, "in_progress"),
                    "pending": (5, 4, "in_progress"),
                    "scored": (5, 4, "in_progress"),
                }
                cur_s, comp_s, outc = step_map.get(spec["final_status"], (2, 1, "in_progress"))
                conn.execute(
                    """
                    INSERT OR IGNORE INTO tbl_loan_workflow
                        (loan_id, current_step, completed_step, maker_id, checker_id,
                         outcome, stage_data_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, '{}', ?, ?)
                    """,
                    (
                        spec["loan_id"],
                        cur_s,
                        comp_s,
                        spec["maker_id"],
                        spec.get("checker_id"),
                        outc,
                        stamp,
                        stamp,
                    ),
                )

        summary_counts = {
            "groups": conn.execute("SELECT COUNT(*) AS c FROM tbl_groups").fetchone()["c"],
            "borrowers": conn.execute("SELECT COUNT(*) AS c FROM tbl_borrowers").fetchone()["c"],
            "guarantees": conn.execute("SELECT COUNT(*) AS c FROM tbl_group_guarantees").fetchone()["c"],
            "strategies": conn.execute("SELECT COUNT(*) AS c FROM tbl_loan_strategies").fetchone()["c"],
            "loans": conn.execute("SELECT COUNT(*) AS c FROM tbl_loans").fetchone()["c"],
            "credit_scores": conn.execute("SELECT COUNT(*) AS c FROM tbl_credit_scores").fetchone()["c"],
            "approval_logs": conn.execute("SELECT COUNT(*) AS c FROM tbl_approval_logs").fetchone()["c"],
            "schedules": conn.execute("SELECT COUNT(*) AS c FROM tbl_amortization_schedules").fetchone()["c"],
            "repayments": conn.execute("SELECT COUNT(*) AS c FROM tbl_repayments").fetchone()["c"],
            "recon_batches": conn.execute("SELECT COUNT(*) AS c FROM tbl_recon_batches").fetchone()["c"],
        }
        _insert_audit(
            conn,
            "DEMO_DATASET_SEEDED",
            entity_type="system",
            entity_id="MFI-DEMO",
            actor_id="SYSTEM-SEED",
            actor_role="system",
            payload=summary_counts,
        )
        conn.commit()
        verification = verify_chain(conn)
        if not verification["valid"]:
            raise RuntimeError(f"seeded audit chain invalid: {verification['reason']}")
        audit_count = conn.execute("SELECT COUNT(*) AS c FROM tbl_audit_logs").fetchone()["c"]
        return {
            "seeded": True,
            "database_path": str(db.get_db_path(db_path)),
            "active_strategy_id": "StandardDTI",
            "counts": {**summary_counts, "audit_logs": audit_count},
            "audit_verified": True,
            "audit_head_hash": verification["head_hash"],
            "genesis_hash": GENESIS_HASH,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    result = seed_database(reset=True)
    print(result)

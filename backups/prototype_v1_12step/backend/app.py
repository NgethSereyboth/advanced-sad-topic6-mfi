"""FastAPI application for the offline-first MFI loan engine."""

from __future__ import annotations

import base64
import json
import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import audit as audit_mod
from . import db
from .amortization import ScheduleFactory, monthly_installment_estimate
from .audit import append_audit, emit_event, now_iso, verify_chain
from .security import (
    MAX_COLLATERAL_BYTES,
    canonical_signing_bytes,
    enforce_maker_checker,
    is_valid_sha256,
    normalize_role,
    repayment_signature_payload,
    require_permission,
    sha256_hex,
    sign_approval_event,
    sign_hmac,
    verify_photo_integrity,
    verify_signature,
)
from .strategies import build_strategy, resolve_strategy_name, strategy_type_for_name

CENT = Decimal("0.01")
BACKEND_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"


# ---------------------------------------------------------------------------
# Database lifecycle and shared helpers
# ---------------------------------------------------------------------------

def ensure_database() -> None:
    db.init_db()
    conn = db.get_connection()
    try:
        count = conn.execute("SELECT COUNT(*) AS c FROM tbl_borrowers").fetchone()["c"]
    finally:
        conn.close()
    if count == 0:
        from .seed import seed_database

        seed_database(reset=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_database()
    yield


app = FastAPI(
    title="MFI Engine API",
    version="1.0.0",
    description=(
        "Offline-first Microfinance Loan System engine: idempotent sync, "
        "Strategy/Rules DTI scoring, Factory amortization, hash-chained audit."
    ),
    lifespan=lifespan,
)


@app.middleware("http")
async def _no_cache_static_assets(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.endswith((".html", ".js", ".css")):
        response.headers["Cache-Control"] = "no-store"
    return response


def get_db_conn():
    conn = db.get_connection()
    if not db.table_exists(conn, "tbl_borrowers"):
        conn.close()
        ensure_database()
        conn = db.get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _round2(value: Any, field: str, *, allow_zero: bool = False) -> float:
    if value is None or value == "":
        raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise HTTPException(status_code=400, detail=f"Invalid numeric field: {field}")
    if not dec.is_finite():
        raise HTTPException(status_code=400, detail=f"Invalid numeric field: {field}")
    dec = dec.quantize(CENT, rounding=ROUND_HALF_UP)
    if allow_zero and dec < 0:
        raise HTTPException(status_code=400, detail=f"{field} cannot be negative")
    if not allow_zero and dec <= 0:
        raise HTTPException(status_code=400, detail=f"{field} must be greater than zero")
    return float(dec)


def _row_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def _payload_hash(payload: Any) -> str:
    return sha256_hex(canonical_signing_bytes(payload))


def _resolve_actor(
    request: Request, payload: dict[str, Any] | None = None, *, extra_role_keys: tuple[str, ...] = ()
) -> tuple[str, str]:
    body = payload or {}
    actor_id = (
        request.headers.get("x-user-id")
        or request.headers.get("x-actor-id")
        or body.get("actor_id")
        or body.get("user_id")
        or "USR-DEMO"
    )
    role_raw = request.headers.get("x-user-role") or request.headers.get("x-role")
    if not role_raw:
        for key in ("actor_role", "role", *extra_role_keys):
            if body.get(key):
                role_raw = body.get(key)
                break
    return str(actor_id), normalize_role(role_raw)


def _independent_audit(
    event_type: str,
    *,
    entity_type: str | None,
    entity_id: str | None,
    actor_id: str,
    actor_role: str,
    payload: dict[str, Any],
) -> None:
    conn = db.get_connection()
    try:
        append_audit(
            conn,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            actor_id=actor_id,
            actor_role=actor_role,
            payload=payload,
        )
        conn.commit()
    finally:
        conn.close()


def _next_sequence_id(conn: sqlite3.Connection, table: str, column: str, prefix: str) -> str:
    rows = conn.execute(
        f"SELECT {column} AS id FROM {table} WHERE {column} LIKE ?", (f"{prefix}%",)
    ).fetchall()
    max_n = 0
    for row in rows:
        suffix = str(row["id"])[len(prefix):]
        digits = "".join(ch for ch in suffix if ch.isdigit())
        if suffix.isdigit() and digits:
            max_n = max(max_n, int(digits))
        elif suffix.startswith("-") and suffix[1:].isdigit():
            max_n = max(max_n, int(suffix[1:]))
    return f"{prefix}{max_n + 1:05d}"


def _next_loan_id(conn: sqlite3.Connection) -> str:
    return _next_sequence_id(conn, "tbl_loans", "loan_id", "MFI-2026-")


def _next_repayment_id(conn: sqlite3.Connection) -> str:
    return _next_sequence_id(conn, "tbl_repayments", "repayment_id", "REP-2026-")


def _next_group_id(conn: sqlite3.Connection) -> str:
    rows = conn.execute("SELECT group_id FROM tbl_groups WHERE group_id LIKE 'GRP-%'").fetchall()
    max_n = 100
    for row in rows:
        suffix = str(row["group_id"]).split("-", 1)[1]
        if suffix.isdigit():
            max_n = max(max_n, int(suffix))
    return f"GRP-{max_n + 1}"


def _next_batch_ref(conn: sqlite3.Connection) -> str:
    prefix = f"RCB-{date.today().strftime('%Y%m%d')}-"
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_recon_batches WHERE batch_ref LIKE ?", (f"{prefix}%",)
    ).fetchone()
    return f"{prefix}{int(row['c']) + 1:04d}"


def _find_strategy(conn: sqlite3.Connection, identifier: Any = None) -> sqlite3.Row | None:
    if identifier is None or str(identifier).strip() == "":
        return conn.execute(
            "SELECT * FROM tbl_loan_strategies WHERE is_active = 1 LIMIT 1"
        ).fetchone()
    raw = str(identifier).strip()
    row = conn.execute(
        "SELECT * FROM tbl_loan_strategies WHERE strategy_id = ?", (raw,)
    ).fetchone()
    if row is not None:
        return row
    row = conn.execute(
        "SELECT * FROM tbl_loan_strategies WHERE strategy_type = ? LIMIT 1", (raw.lower(),)
    ).fetchone()
    if row is not None:
        return row
    canonical = resolve_strategy_name(raw)
    if canonical:
        row = conn.execute(
            "SELECT * FROM tbl_loan_strategies WHERE strategy_id = ?", (canonical,)
        ).fetchone()
        if row is not None:
            return row
        stype = strategy_type_for_name(canonical)
        return conn.execute(
            "SELECT * FROM tbl_loan_strategies WHERE strategy_type = ? LIMIT 1", (stype,)
        ).fetchone()
    return None


def _strategy_dict(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    item["is_active"] = bool(item["is_active"])
    return item


def _extract_collateral(
    event: dict[str, Any],
    *,
    loan_id: str,
    province: str,
    actor_id: str,
    actor_role: str,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    raw = event.get("collateral")
    if raw is None:
        raw = event.get("collateral_assets")
    if isinstance(raw, dict):
        raw = [raw]
    if isinstance(raw, list):
        items.extend([item for item in raw if isinstance(item, dict)])

    top_hash = (
        event.get("webp_sha256")
        or event.get("photo_sha256")
        or event.get("collateral_sha256")
        or event.get("sha256_hash")
        or event.get("webp_hash")
        or event.get("photo_hash")
        or event.get("collateral_hash")
    )
    if top_hash:
        top_item: dict[str, Any] = {
            "sha256_hash": top_hash,
            "webp_uri": event.get("webp_uri") or event.get("photo_uri"),
            "size_bytes": event.get("size_bytes") or event.get("photo_size_bytes"),
        }
        for extra in ("webp_base64", "data_base64", "content_base64"):
            if event.get(extra) is not None:
                top_item[extra] = event.get(extra)
        items.append(top_item)

    if not items:
        raise HTTPException(
            status_code=422,
            detail="WebP collateral SHA-256 hash is required for loan_origination",
        )

    slug = province.lower().replace(" ", "-") or "rural"
    processed: list[dict[str, Any]] = []
    for idx, item in enumerate(items, start=1):
        claimed = (
            item.get("sha256_hash")
            or item.get("webp_sha256")
            or item.get("photo_sha256")
            or item.get("webp_hash")
            or item.get("photo_hash")
            or item.get("hash")
        )
        if not isinstance(claimed, str) or not is_valid_sha256(claimed):
            raise HTTPException(
                status_code=422,
                detail=f"Collateral asset {idx} has an invalid SHA-256 hash (expected 64 hex chars)",
            )
        claimed = claimed.lower()
        size_val = item.get("size_bytes") if item.get("size_bytes") is not None else item.get("size")
        size_bytes: int | None = None
        if size_val is not None:
            try:
                size_bytes = int(size_val)
            except (TypeError, ValueError):
                raise HTTPException(status_code=422, detail=f"Invalid collateral size in asset {idx}")
            if size_bytes <= 0 or size_bytes > MAX_COLLATERAL_BYTES:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"Collateral asset {idx} exceeds the 500 KB WebP limit "
                        f"({size_bytes} bytes)"
                    ),
                )
        encoded = (
            item.get("webp_base64")
            or item.get("data_base64")
            or item.get("content_base64")
        )
        if encoded:
            try:
                raw_bytes = base64.b64decode(str(encoded), validate=True)
            except Exception:
                raise HTTPException(status_code=422, detail=f"Invalid base64 WebP data in asset {idx}")
            ok, reason = verify_photo_integrity(raw_bytes, claimed, declared_size=size_bytes)
            if not ok:
                _independent_audit(
                    "SECURITY_COLLATERAL_TAMPER",
                    entity_type="loan",
                    entity_id=loan_id,
                    actor_id=actor_id,
                    actor_role=actor_role,
                    payload={
                        "reason": reason,
                        "claimed_sha256": claimed,
                        "actual_sha256": sha256_hex(raw_bytes),
                        "size_bytes": len(raw_bytes),
                    },
                )
                raise HTTPException(
                    status_code=422,
                    detail=f"Collateral integrity check failed: {reason}",
                )
            size_bytes = len(raw_bytes)
        uri = (
            item.get("webp_uri")
            or item.get("uri")
            or item.get("photo_uri")
            or f"s3://mfi-collateral/{slug}/{loan_id}-{idx}.webp"
        )
        processed.append(
            {"webp_uri": str(uri), "sha256_hash": claimed, "size_bytes": size_bytes}
        )
    return processed


# ---------------------------------------------------------------------------
# Repayment capture + automated reconciliation core
# ---------------------------------------------------------------------------

def _resolve_installment(
    conn: sqlite3.Connection, loan_id: str, payload: dict[str, Any]
) -> sqlite3.Row:
    schedules = conn.execute(
        "SELECT * FROM tbl_amortization_schedules WHERE loan_id = ? ORDER BY installment_no",
        (loan_id,),
    ).fetchall()
    if not schedules:
        raise HTTPException(status_code=409, detail="Loan has no amortization schedule")
    sched: sqlite3.Row | None = None
    if payload.get("schedule_id") not in (None, ""):
        try:
            schedule_id = int(payload.get("schedule_id"))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="schedule_id must be an integer")
        sched = next((s for s in schedules if s["schedule_id"] == schedule_id), None)
    elif payload.get("installment_no") not in (None, ""):
        try:
            inst_no = int(payload.get("installment_no"))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="installment_no must be an integer")
        sched = next((s for s in schedules if s["installment_no"] == inst_no), None)
    elif payload.get("installment_id") not in (None, ""):
        ref = str(payload.get("installment_id")).strip()
        for s in schedules:
            stored = str(s["installment_id"])
            if stored == ref or stored.endswith(ref) or stored.endswith(f"-{ref}"):
                sched = s
                break
        if sched is None:
            digits = ""
            for ch in reversed(ref):
                if ch.isdigit():
                    digits = ch + digits
                else:
                    break
            if digits:
                inst_no = int(digits)
                sched = next((s for s in schedules if s["installment_no"] == inst_no), None)
    else:
        sched = next(
            (s for s in schedules if s["status"] in ("pending", "partial", "overdue")),
            None,
        )
        if sched is None:
            raise HTTPException(status_code=409, detail="No outstanding installments")
    if sched is None:
        raise HTTPException(status_code=404, detail="Installment not found for loan")
    return sched


def _capture_repayment_core(
    conn: sqlite3.Connection,
    payload: dict[str, Any],
    *,
    actor_id: str,
    actor_role: str,
    source: str = "api",
) -> dict[str, Any]:
    loan_id = payload.get("loan_id")
    idem_key = payload.get("idempotency_key") or payload.get("idempotencyKey")
    if not loan_id:
        raise HTTPException(status_code=400, detail="Missing required field: loan_id")
    if not idem_key:
        raise HTTPException(status_code=400, detail="Missing required field: idempotency_key")
    idem_key = str(idem_key)
    amount = _round2(payload.get("amount"), "amount")
    capture_ts = str(
        payload.get("capture_timestamp") or payload.get("captured_at") or now_iso()
    )

    existing = conn.execute(
        "SELECT * FROM tbl_repayments WHERE idempotency_key = ?", (idem_key,)
    ).fetchone()
    if existing is not None:
        if existing["loan_id"] != loan_id or abs(float(existing["amount"]) - amount) > 0.009:
            raise HTTPException(
                status_code=409,
                detail="idempotency_key already used with a mismatched repayment payload",
            )
        requested_ref = payload.get("installment_id") or payload.get("installment_no")
        if requested_ref not in (None, ""):
            existing_sched = conn.execute(
                "SELECT installment_no FROM tbl_amortization_schedules WHERE schedule_id = ?",
                (existing["schedule_id"],),
            ).fetchone()
            ref_digits = "".join(ch for ch in str(requested_ref) if ch.isdigit())
            if (
                existing_sched is not None
                and ref_digits
                and int(ref_digits) != int(existing_sched["installment_no"])
            ):
                raise HTTPException(
                    status_code=409,
                    detail="idempotency_key already used for a different installment",
                )
        loan_row = conn.execute(
            "SELECT status FROM tbl_loans WHERE loan_id = ?", (loan_id,)
        ).fetchone()
        sched_row = conn.execute(
            "SELECT status FROM tbl_amortization_schedules WHERE schedule_id = ?",
            (existing["schedule_id"],),
        ).fetchone()
        batch_row = (
            conn.execute(
                "SELECT status FROM tbl_recon_batches WHERE batch_id = ?",
                (existing["recon_batch_id"],),
            ).fetchone()
            if existing["recon_batch_id"] is not None
            else None
        )
        return {
            "repayment_id": existing["repayment_id"],
            "loan_id": existing["loan_id"],
            "schedule_id": existing["schedule_id"],
            "installment_id": existing["installment_id"],
            "amount": float(existing["amount"]),
            "applied_amount": float(existing["amount"]),
            "recon_status": (batch_row["status"] if batch_row else existing["status"]),
            "repayment_status": existing["status"],
            "discrepancy_reason": existing["discrepancy_reason"],
            "recon_batch_id": existing["recon_batch_id"],
            "remaining_principal": float(existing["remaining_principal"]),
            "loan_status": loan_row["status"] if loan_row else None,
            "schedule_status": sched_row["status"] if sched_row else None,
            "idempotency_key": idem_key,
            "capture_timestamp": existing["capture_timestamp"],
            "duplicate": True,
            "idempotent_replay": True,
        }

    signature = payload.get("signature") or payload.get("ed25519_sig")
    sig_payload = repayment_signature_payload(
        str(loan_id), payload.get("amount"), payload.get("installment_id"), idem_key, capture_ts
    )
    if signature and not verify_signature(
        sig_payload,
        str(signature),
        public_key_hex=payload.get("device_public_key"),
    ):
        _independent_audit(
            "SECURITY_SIGNATURE_INVALID",
            entity_type="repayment",
            entity_id=str(loan_id),
            actor_id=actor_id,
            actor_role=actor_role,
            payload={"loan_id": loan_id, "idempotency_key": idem_key, "reason": "invalid receipt signature"},
        )
        raise HTTPException(status_code=401, detail="Unauthorized: invalid repayment receipt signature")

    loan = conn.execute("SELECT * FROM tbl_loans WHERE loan_id = ?", (loan_id,)).fetchone()
    if loan is None:
        raise HTTPException(status_code=404, detail=f"Loan not found: {loan_id}")
    if loan["status"] == "closed":
        raise HTTPException(status_code=409, detail="Loan is already closed")
    if loan["status"] != "active":
        raise HTTPException(
            status_code=409,
            detail=f"Loan must be active to capture repayments (current status: {loan['status']})",
        )

    sched = _resolve_installment(conn, str(loan_id), payload)
    if sched["status"] == "paid":
        raise HTTPException(status_code=409, detail="Installment is already fully paid")

    due = float(
        (Decimal(str(sched["installment_amount"])) - Decimal(str(sched["paid_amount"]))).quantize(
            CENT, rounding=ROUND_HALF_UP
        )
    )
    if due <= 0:
        raise HTTPException(status_code=409, detail="Installment is already fully paid")

    if amount < due - 0.005:
        repayment_status = "partial"
        recon_status = "discrepancy"
        reason = f"Underpayment: received {amount:.2f}, expected {due:.2f}"
        new_paid = float(
            (Decimal(str(sched["paid_amount"])) + Decimal(str(amount))).quantize(
                CENT, rounding=ROUND_HALF_UP
            )
        )
        applied = amount
        conn.execute(
            "UPDATE tbl_amortization_schedules SET status = 'partial', paid_amount = ?, paid_at = ? "
            "WHERE schedule_id = ?",
            (new_paid, capture_ts, sched["schedule_id"]),
        )
    elif amount > due + 0.005:
        repayment_status = "discrepancy"
        recon_status = "discrepancy"
        reason = f"Overpayment: received {amount:.2f}, expected {due:.2f}"
        applied = due
        conn.execute(
            "UPDATE tbl_amortization_schedules SET status = 'paid', paid_amount = ?, paid_at = ? "
            "WHERE schedule_id = ?",
            (float(sched["installment_amount"]), capture_ts, sched["schedule_id"]),
        )
    else:
        repayment_status = "matched"
        recon_status = "matched"
        reason = None
        applied = due
        conn.execute(
            "UPDATE tbl_amortization_schedules SET status = 'paid', paid_amount = ?, paid_at = ? "
            "WHERE schedule_id = ?",
            (float(sched["installment_amount"]), capture_ts, sched["schedule_id"]),
        )

    stamp = now_iso()
    batch_ref = _next_batch_ref(conn)
    matched_count = 1 if recon_status == "matched" else 0
    discrepancy_count = 0 if recon_status == "matched" else 1
    batch_cur = conn.execute(
        """
        INSERT INTO tbl_recon_batches
            (batch_ref, status, total_collected, matched_count, discrepancy_count,
             notes, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            batch_ref,
            recon_status,
            amount,
            matched_count,
            discrepancy_count,
            reason or f"Auto-matched repayment for {sched['installment_id']}",
            stamp,
            stamp,
        ),
    )
    batch_id = batch_cur.lastrowid

    remaining_row = conn.execute(
        "SELECT COALESCE(SUM(principal_component), 0) AS rem FROM tbl_amortization_schedules "
        "WHERE loan_id = ? AND status <> 'paid'",
        (loan_id,),
    ).fetchone()
    remaining_principal = float(
        Decimal(str(remaining_row["rem"])).quantize(CENT, rounding=ROUND_HALF_UP)
    )

    repayment_id = _next_repayment_id(conn)
    stored_signature = str(signature) if signature else sign_hmac(sig_payload)
    conn.execute(
        """
        INSERT INTO tbl_repayments
            (repayment_id, loan_id, schedule_id, installment_id, amount,
             idempotency_key, capture_timestamp, received_at, channel,
             captured_by, signature, status, discrepancy_reason,
             recon_batch_id, remaining_principal, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            repayment_id,
            loan_id,
            sched["schedule_id"],
            sched["installment_id"],
            amount,
            idem_key,
            capture_ts,
            stamp,
            str(payload.get("channel") or "offline_field_receipt"),
            actor_id,
            stored_signature,
            repayment_status,
            reason,
            batch_id,
            remaining_principal,
            stamp,
        ),
    )

    unpaid = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_amortization_schedules "
        "WHERE loan_id = ? AND status <> 'paid'",
        (loan_id,),
    ).fetchone()["c"]
    new_loan_status = "closed" if unpaid == 0 else "active"
    if new_loan_status == "closed":
        conn.execute(
            "UPDATE tbl_loans SET status = 'closed', closed_at = ?, updated_at = ? WHERE loan_id = ?",
            (stamp, stamp, loan_id),
        )
    else:
        conn.execute(
            "UPDATE tbl_loans SET updated_at = ? WHERE loan_id = ?", (stamp, loan_id)
        )

    emit_event(
        conn,
        "REPAYMENT_CAPTURED",
        entity_type="repayment",
        entity_id=repayment_id,
        actor_id=actor_id,
        actor_role=actor_role,
        payload={
            "repayment_id": repayment_id,
            "loan_id": loan_id,
            "schedule_id": sched["schedule_id"],
            "installment_id": sched["installment_id"],
            "amount": amount,
            "applied_amount": applied,
            "recon_status": recon_status,
            "remaining_principal": remaining_principal,
            "source": source,
            "idempotency_key": idem_key,
        },
    )
    emit_event(
        conn,
        "RECONCILIATION_MATCHED" if recon_status == "matched" else "RECONCILIATION_DISCREPANCY",
        entity_type="recon_batch",
        entity_id=batch_ref,
        actor_id="SYSTEM-RECON",
        actor_role="system",
        payload={
            "batch_ref": batch_ref,
            "batch_id": batch_id,
            "repayment_id": repayment_id,
            "loan_id": loan_id,
            "status": recon_status,
            "amount": amount,
            "expected_due": due,
            "reason": reason,
        },
    )
    return {
        "repayment_id": repayment_id,
        "loan_id": loan_id,
        "schedule_id": sched["schedule_id"],
        "installment_id": sched["installment_id"],
        "amount": amount,
        "applied_amount": applied,
        "recon_status": recon_status,
        "repayment_status": repayment_status,
        "discrepancy_reason": reason,
        "recon_batch_id": batch_id,
        "recon_batch_ref": batch_ref,
        "remaining_principal": remaining_principal,
        "loan_status": new_loan_status,
        "schedule_status": "partial" if repayment_status == "partial" else "paid",
        "idempotency_key": idem_key,
        "capture_timestamp": capture_ts,
        "duplicate": False,
        "idempotent_replay": False,
    }


# ---------------------------------------------------------------------------
# Sync event processing
# ---------------------------------------------------------------------------

def _process_loan_origination(
    conn: sqlite3.Connection,
    event: dict[str, Any],
    *,
    index: int,
    batch_idem: str,
    actor_id: str,
    actor_role: str,
) -> dict[str, Any]:
    event_key = str(event.get("idempotency_key") or f"{batch_idem}:event:{index}")
    existing = conn.execute(
        "SELECT loan_id FROM tbl_loans WHERE idempotency_key = ?", (event_key,)
    ).fetchone()
    if existing is not None:
        return {
            "event_type": "loan_origination",
            "loan_id": existing["loan_id"],
            "status": "duplicate",
            "duplicate": True,
        }

    borrower_id = event.get("borrower_id")
    group_id = event.get("group_id")
    if not borrower_id:
        raise HTTPException(status_code=400, detail="loan_origination requires borrower_id")
    if not group_id:
        raise HTTPException(status_code=400, detail="loan_origination requires group_id")
    principal = _round2(event.get("principal_amount"), "principal_amount")

    borrower = conn.execute(
        "SELECT * FROM tbl_borrowers WHERE borrower_id = ?", (borrower_id,)
    ).fetchone()
    if borrower is None:
        raise HTTPException(status_code=404, detail=f"Borrower not found: {borrower_id}")
    group = conn.execute(
        "SELECT * FROM tbl_groups WHERE group_id = ?", (group_id,)
    ).fetchone()
    if group is None:
        raise HTTPException(status_code=404, detail=f"Group not found: {group_id}")

    member_count = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_group_guarantees WHERE group_id = ?", (group_id,)
    ).fetchone()["c"]
    effective_quorum = max(3, int(group["min_quorum"]))
    if member_count < effective_quorum:
        _independent_audit(
            "SYNC_QUORUM_REJECTED",
            entity_type="group",
            entity_id=str(group_id),
            actor_id=actor_id,
            actor_role=actor_role,
            payload={
                "borrower_id": borrower_id,
                "group_id": group_id,
                "group_member_count": member_count,
                "min_quorum": effective_quorum,
                "principal_amount": principal,
            },
        )
        raise HTTPException(
            status_code=422,
            detail=(
                f"Group guarantee quorum not met for {group_id}: "
                f"{member_count} guarantors present, {effective_quorum} required"
            ),
        )

    strategy_identifier = event.get("strategy_id") or event.get("strategy")
    strategy_row = _find_strategy(conn, strategy_identifier)
    if strategy_row is None:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown scoring strategy: {strategy_identifier or 'no active strategy'}",
        )

    annual_rate = event.get("annual_interest_rate")
    if annual_rate is None:
        annual_rate = event.get("interest_rate", strategy_row["interest_rate"])
    try:
        annual_rate = float(annual_rate)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid annual_interest_rate")
    if annual_rate < 0:
        raise HTTPException(status_code=400, detail="annual_interest_rate cannot be negative")

    term_months = event.get("term_months") or strategy_row["default_tenor_months"]
    try:
        term_months = int(term_months)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid term_months")
    if term_months <= 0:
        raise HTTPException(status_code=400, detail="term_months must be positive")

    repayment_type = str(
        event.get("repayment_type") or event.get("schedule_type") or strategy_row["repayment_type"]
    ).lower()
    if repayment_type not in ScheduleFactory.supported_types():
        raise HTTPException(status_code=400, detail=f"Unsupported repayment_type: {repayment_type}")

    requested_loan_id = event.get("loan_id")
    if requested_loan_id:
        existing_loan = conn.execute(
            "SELECT loan_id, idempotency_key FROM tbl_loans WHERE loan_id = ?",
            (requested_loan_id,),
        ).fetchone()
        if existing_loan is not None:
            if existing_loan["idempotency_key"] == event_key:
                return {
                    "event_type": "loan_origination",
                    "loan_id": existing_loan["loan_id"],
                    "status": "duplicate",
                    "duplicate": True,
                }
            raise HTTPException(
                status_code=409, detail=f"Loan already exists: {requested_loan_id}"
            )
        loan_id = str(requested_loan_id)
    else:
        loan_id = _next_loan_id(conn)

    collateral = _extract_collateral(
        event,
        loan_id=loan_id,
        province=str(group["province"]),
        actor_id=actor_id,
        actor_role=actor_role,
    )

    stamp = now_iso()
    maker_id = str(event.get("maker_id") or actor_id)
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
            borrower_id,
            group_id,
            strategy_row["strategy_id"],
            principal,
            annual_rate,
            term_months,
            repayment_type,
            event.get("purpose"),
            event_key,
            maker_id,
            actor_id,
            stamp,
            stamp,
            stamp,
        ),
    )
    for asset in collateral:
        conn.execute(
            """
            INSERT INTO tbl_collateral_assets
                (loan_id, webp_uri, sha256_hash, size_bytes, verified, created_at)
            VALUES (?, ?, ?, ?, 1, ?)
            """,
            (
                loan_id,
                asset["webp_uri"],
                asset["sha256_hash"],
                asset["size_bytes"],
                stamp,
            ),
        )
    emit_event(
        conn,
        "LOAN_ORIGINATION_SYNCED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=maker_id,
        actor_role=actor_role,
        payload={
            "loan_id": loan_id,
            "borrower_id": borrower_id,
            "group_id": group_id,
            "principal_amount": principal,
            "strategy_id": strategy_row["strategy_id"],
            "group_member_count": member_count,
            "min_quorum": effective_quorum,
            "collateral": [
                {"webp_uri": a["webp_uri"], "sha256_hash": a["sha256_hash"]} for a in collateral
            ],
            "idempotency_key": event_key,
        },
    )
    return {
        "event_type": "loan_origination",
        "loan_id": loan_id,
        "borrower_id": borrower_id,
        "group_id": group_id,
        "principal_amount": principal,
        "strategy_id": strategy_row["strategy_id"],
        "collateral_count": len(collateral),
        "status": "synced",
        "duplicate": False,
    }


def _process_repayment_event(
    conn: sqlite3.Connection,
    event: dict[str, Any],
    *,
    index: int,
    batch_idem: str,
    actor_id: str,
    actor_role: str,
) -> dict[str, Any]:
    data = dict(event)
    data.setdefault("idempotency_key", f"{batch_idem}:event:{index}")
    result = _capture_repayment_core(
        conn, data, actor_id=actor_id, actor_role=actor_role, source="sync_batch"
    )
    result["event_type"] = "repayment_capture"
    result["status"] = "duplicate" if result.get("duplicate") else "captured"
    return result


@app.post("/api/v1/mfi/sync/events", status_code=202)
def sync_events(
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(conn, role, "sync_events", actor_id=actor_id, action="sync offline events")

    idem_key = payload.get("idempotency_key") or payload.get("idempotencyKey")
    events = payload.get("events")
    if not idem_key:
        raise HTTPException(status_code=400, detail="Missing required field: idempotency_key")
    if not isinstance(events, list):
        raise HTTPException(status_code=400, detail="events must be a list")
    idem_key = str(idem_key)
    payload_digest = _payload_hash(payload)

    existing = conn.execute(
        "SELECT * FROM tbl_sync_idempotency WHERE idempotency_key = ?", (idem_key,)
    ).fetchone()
    if existing is not None:
        if existing["scope"] != "sync_batch" or existing["payload_hash"] != payload_digest:
            raise HTTPException(
                status_code=409,
                detail="idempotency_key already used with a mismatched payload hash",
            )
        stored = json.loads(existing["response_json"])
        response = {
            **stored,
            "processed_count": 0,
            "duplicate_count": len(events) if events else stored.get("processed_count", 0),
            "status": "accepted",
            "idempotent_replay": True,
        }
        return JSONResponse(status_code=202, content=response)

    processed_count = 0
    duplicate_count = 0
    results: list[dict[str, Any]] = []
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            raise HTTPException(status_code=400, detail=f"events[{index}] must be an object")
        event_type = event.get("event_type") or event.get("type")
        if event_type == "loan_origination":
            result = _process_loan_origination(
                conn,
                event,
                index=index,
                batch_idem=idem_key,
                actor_id=actor_id,
                actor_role=role,
            )
        elif event_type == "repayment_capture":
            result = _process_repayment_event(
                conn,
                event,
                index=index,
                batch_idem=idem_key,
                actor_id=actor_id,
                actor_role=role,
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Unsupported event_type at events[{index}]: {event_type!r}; "
                    "supported: loan_origination, repayment_capture"
                ),
            )
        if result.get("duplicate"):
            duplicate_count += 1
        else:
            processed_count += 1
        results.append(result)

    response = {
        "request_id": payload.get("request_id"),
        "idempotency_key": idem_key,
        "processed_count": processed_count,
        "duplicate_count": duplicate_count,
        "status": "accepted",
        "results": results,
        "idempotent_replay": False,
    }
    emit_event(
        conn,
        "SYNC_BATCH_ACCEPTED",
        entity_type="sync_batch",
        entity_id=idem_key,
        actor_id=actor_id,
        actor_role=role,
        payload={
            "request_id": payload.get("request_id"),
            "processed_count": processed_count,
            "duplicate_count": duplicate_count,
            "event_types": [e.get("event_type") for e in events if isinstance(e, dict)],
        },
    )
    conn.execute(
        """
        INSERT INTO tbl_sync_idempotency
            (idempotency_key, scope, payload_hash, response_json, processed_at)
        VALUES (?, 'sync_batch', ?, ?, ?)
        """,
        (
            idem_key,
            payload_digest,
            json.dumps(response, sort_keys=True, ensure_ascii=False),
            now_iso(),
        ),
    )
    conn.commit()
    return JSONResponse(status_code=202, content=response)


# ---------------------------------------------------------------------------
# Borrowers, groups, strategies
# ---------------------------------------------------------------------------

@app.get("/api/v1/mfi/borrowers")
def list_borrowers(request: Request, conn: sqlite3.Connection = Depends(get_db_conn)):
    actor_id, role = _resolve_actor(request)
    require_permission(conn, role, "read_borrowers", actor_id=actor_id, action="list borrowers")
    rows = conn.execute(
        """
        SELECT b.*, g.group_name, g.min_quorum AS group_min_quorum,
               (SELECT COUNT(*) FROM tbl_group_guarantees gg WHERE gg.group_id = b.group_id)
                   AS group_member_count,
               (SELECT COUNT(*) FROM tbl_loans l WHERE l.borrower_id = b.borrower_id)
                   AS loan_count
        FROM tbl_borrowers b
        LEFT JOIN tbl_groups g ON g.group_id = b.group_id
        ORDER BY b.borrower_id
        """
    ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/v1/mfi/groups")
def list_groups(request: Request, conn: sqlite3.Connection = Depends(get_db_conn)):
    actor_id, role = _resolve_actor(request)
    require_permission(conn, role, "read_borrowers", actor_id=actor_id, action="list groups")
    groups = conn.execute("SELECT * FROM tbl_groups ORDER BY group_id").fetchall()
    result: list[dict[str, Any]] = []
    for group in groups:
        item = dict(group)
        members = conn.execute(
            """
            SELECT gg.guarantee_id, gg.borrower_id, gg.guarantee_share_pct,
                   gg.joined_at, b.full_name, b.kyc_status, b.phone
            FROM tbl_group_guarantees gg
            JOIN tbl_borrowers b ON b.borrower_id = gg.borrower_id
            WHERE gg.group_id = ?
            ORDER BY gg.borrower_id
            """,
            (group["group_id"],),
        ).fetchall()
        item["member_count"] = len(members)
        item["meets_quorum"] = len(members) >= max(3, int(group["min_quorum"]))
        item["members"] = [dict(m) for m in members]
        result.append(item)
    return result


@app.post("/api/v1/mfi/groups", status_code=201)
def create_group(
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(conn, role, "manage_groups", actor_id=actor_id, action="create group")
    group_name = payload.get("group_name") or payload.get("name")
    province = payload.get("province")
    if not group_name:
        raise HTTPException(status_code=400, detail="Missing required field: group_name")
    if not province:
        raise HTTPException(status_code=400, detail="Missing required field: province")
    try:
        min_quorum = int(payload.get("min_quorum", 3))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="min_quorum must be an integer")
    if min_quorum < 3 or min_quorum > 50:
        raise HTTPException(status_code=422, detail="min_quorum must be between 3 and 50")
    group_id = str(payload.get("group_id") or _next_group_id(conn))
    if conn.execute("SELECT 1 FROM tbl_groups WHERE group_id = ?", (group_id,)).fetchone():
        raise HTTPException(status_code=409, detail=f"Group already exists: {group_id}")
    members = payload.get("members") or payload.get("guarantors") or []
    if not isinstance(members, list):
        raise HTTPException(status_code=400, detail="members must be a list")
    seen: set[str] = set()
    normalized_members: list[dict[str, Any]] = []
    default_share = round(100.0 / len(members), 2) if members else 0.0
    for idx, member in enumerate(members):
        if not isinstance(member, dict):
            raise HTTPException(status_code=400, detail=f"members[{idx}] must be an object")
        borrower_id = member.get("borrower_id")
        if not borrower_id:
            raise HTTPException(status_code=400, detail=f"members[{idx}] missing borrower_id")
        borrower_id = str(borrower_id)
        if borrower_id in seen:
            raise HTTPException(status_code=400, detail=f"Duplicate member: {borrower_id}")
        seen.add(borrower_id)
        if not conn.execute(
            "SELECT 1 FROM tbl_borrowers WHERE borrower_id = ?", (borrower_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail=f"Borrower not found: {borrower_id}")
        share = member.get("guarantee_share_pct")
        if share is None:
            share = member.get("share_pct", default_share)
        try:
            share = float(share)
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail=f"Invalid guarantee share for {borrower_id}")
        if share <= 0 or share > 100:
            raise HTTPException(
                status_code=422,
                detail=f"guarantee_share_pct for {borrower_id} must be > 0 and <= 100",
            )
        normalized_members.append({"borrower_id": borrower_id, "share": round(share, 2)})

    stamp = now_iso()
    conn.execute(
        """
        INSERT INTO tbl_groups
            (group_id, group_name, village, commune, district, province,
             min_quorum, formed_date, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            group_id,
            group_name,
            payload.get("village"),
            payload.get("commune"),
            payload.get("district"),
            province,
            min_quorum,
            payload.get("formed_date") or date.today().isoformat(),
            stamp,
        ),
    )
    emit_event(
        conn,
        "GROUP_CREATED",
        entity_type="group",
        entity_id=group_id,
        actor_id=actor_id,
        actor_role=role,
        payload={
            "group_id": group_id,
            "group_name": group_name,
            "province": province,
            "min_quorum": min_quorum,
        },
    )
    for member in normalized_members:
        consent_payload = {
            "type": "group_guarantee_consent",
            "group_id": group_id,
            "borrower_id": member["borrower_id"],
            "guarantee_share_pct": member["share"],
        }
        conn.execute(
            """
            INSERT INTO tbl_group_guarantees
                (group_id, borrower_id, guarantee_share_pct, consent_signature, joined_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                group_id,
                member["borrower_id"],
                member["share"],
                sign_hmac(consent_payload),
                stamp,
            ),
        )
        conn.execute(
            "UPDATE tbl_borrowers SET group_id = ? WHERE borrower_id = ?",
            (group_id, member["borrower_id"]),
        )
        emit_event(
            conn,
            "GROUP_GUARANTEE_LINKED",
            entity_type="group_guarantee",
            entity_id=f"{group_id}:{member['borrower_id']}",
            actor_id=actor_id,
            actor_role=role,
            payload=consent_payload,
        )
    conn.commit()
    created = conn.execute("SELECT * FROM tbl_groups WHERE group_id = ?", (group_id,)).fetchone()
    response = dict(created)
    response["member_count"] = len(normalized_members)
    response["meets_quorum"] = len(normalized_members) >= min_quorum
    response["members"] = normalized_members
    return response


@app.get("/api/v1/mfi/strategies")
def list_strategies(request: Request, conn: sqlite3.Connection = Depends(get_db_conn)):
    actor_id, role = _resolve_actor(request)
    require_permission(conn, role, "read_strategies", actor_id=actor_id, action="list strategies")
    rows = conn.execute("SELECT * FROM tbl_loan_strategies ORDER BY is_active DESC, strategy_id").fetchall()
    return [_strategy_dict(row) for row in rows]


@app.put("/api/v1/mfi/strategies/active")
def set_active_strategy(
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "publish_strategy", actor_id=actor_id, action="publish active strategy"
    )
    identifier = (
        payload.get("strategy_id")
        or payload.get("strategy_type")
        or payload.get("active_strategy")
        or payload.get("name")
        or payload.get("strategy")
    )
    if not identifier:
        raise HTTPException(status_code=400, detail="Missing required field: strategy_id")
    row = _find_strategy(conn, identifier)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Strategy not found: {identifier}")

    canonical = resolve_strategy_name(row["strategy_id"]) or row["strategy_id"]
    updates: dict[str, Any] = {}
    if payload.get("rule_version") is not None:
        version = str(payload.get("rule_version")).strip()
        if not version:
            raise HTTPException(status_code=400, detail="rule_version cannot be empty")
        updates["rule_version"] = version
    if payload.get("strategy_name") is not None:
        updates["strategy_name"] = str(payload.get("strategy_name"))
    if payload.get("description") is not None:
        updates["description"] = str(payload.get("description"))
    if payload.get("dti_threshold") is not None:
        dti = _round2(payload.get("dti_threshold"), "dti_threshold")
        if dti > 100:
            raise HTTPException(status_code=422, detail="dti_threshold must be <= 100")
        updates["dti_threshold"] = dti
    if payload.get("committee_threshold") is not None:
        committee = _round2(payload.get("committee_threshold"), "committee_threshold")
        if committee > 100:
            raise HTTPException(status_code=422, detail="committee_threshold must be <= 100")
        updates["committee_threshold"] = committee
    if payload.get("interest_rate") is not None:
        try:
            rate = float(payload.get("interest_rate"))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Invalid interest_rate")
        if rate < 0:
            raise HTTPException(status_code=422, detail="interest_rate cannot be negative")
        updates["interest_rate"] = rate
    if payload.get("default_tenor_months") is not None:
        try:
            tenor = int(payload.get("default_tenor_months"))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="default_tenor_months must be an integer")
        if tenor <= 0:
            raise HTTPException(status_code=422, detail="default_tenor_months must be positive")
        updates["default_tenor_months"] = tenor
    if payload.get("repayment_type") is not None:
        rtype = str(payload.get("repayment_type")).lower()
        if rtype not in ScheduleFactory.supported_types():
            raise HTTPException(status_code=422, detail=f"Unsupported repayment_type: {rtype}")
        updates["repayment_type"] = rtype
    for weight_key in ("group_guarantee_weight", "seasonal_weight"):
        if payload.get(weight_key) is not None:
            try:
                weight = float(payload.get(weight_key))
            except (TypeError, ValueError):
                raise HTTPException(status_code=400, detail=f"Invalid {weight_key}")
            if weight < 0 or weight > 1:
                raise HTTPException(status_code=422, detail=f"{weight_key} must be between 0 and 1")
            updates[weight_key] = weight

    final_dti = updates.get("dti_threshold", float(row["dti_threshold"]))
    final_committee = updates.get("committee_threshold", float(row["committee_threshold"]))
    if final_committee < final_dti:
        raise HTTPException(
            status_code=422, detail="committee_threshold must be >= dti_threshold"
        )

    stamp = now_iso()
    conn.execute(
        "UPDATE tbl_loan_strategies SET is_active = 0, updated_at = ? "
        "WHERE is_active = 1 AND strategy_id <> ?",
        (stamp, row["strategy_id"]),
    )
    assignments = ["is_active = 1", "updated_at = ?"]
    values: list[Any] = [stamp]
    for column, value in updates.items():
        assignments.append(f"{column} = ?")
        values.append(value)
    values.append(row["strategy_id"])
    conn.execute(
        f"UPDATE tbl_loan_strategies SET {', '.join(assignments)} WHERE strategy_id = ?",
        values,
    )
    emit_event(
        conn,
        "STRATEGY_ACTIVATED",
        entity_type="loan_strategy",
        entity_id=row["strategy_id"],
        actor_id=actor_id,
        actor_role=role,
        payload={
            "strategy_id": row["strategy_id"],
            "strategy_type": row["strategy_type"],
            "previous_active": bool(row["is_active"]),
            "rule_version": updates.get("rule_version", row["rule_version"]),
            "updates": updates,
        },
    )
    conn.commit()
    updated = conn.execute(
        "SELECT * FROM tbl_loan_strategies WHERE strategy_id = ?", (row["strategy_id"],)
    ).fetchone()
    result = _strategy_dict(updated)
    result["canonical_strategy"] = canonical
    return result


# ---------------------------------------------------------------------------
# Underwriting: Strategy DTI scoring and Maker-Checker approval
# ---------------------------------------------------------------------------

@app.post("/api/v1/mfi/underwriting/score")
def underwrite_score(
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(conn, role, "score_loan", actor_id=actor_id, action="score loan")
    loan_id = payload.get("loan_id")
    if not loan_id:
        raise HTTPException(status_code=400, detail="Missing required field: loan_id")
    loan = conn.execute("SELECT * FROM tbl_loans WHERE loan_id = ?", (loan_id,)).fetchone()
    if loan is None:
        raise HTTPException(status_code=404, detail=f"Loan not found: {loan_id}")
    if loan["status"] in ("approved", "active", "closed", "defaulted"):
        raise HTTPException(
            status_code=409,
            detail=f"Loan in status '{loan['status']}' cannot be re-scored",
        )
    strategy_row = _find_strategy(conn, payload.get("strategy_id"))
    if strategy_row is None:
        raise HTTPException(status_code=404, detail="No scoring strategy found")
    borrower = conn.execute(
        "SELECT * FROM tbl_borrowers WHERE borrower_id = ?", (loan["borrower_id"],)
    ).fetchone()
    if borrower is None:
        raise HTTPException(status_code=404, detail="Borrower not found for loan")
    group = None
    member_count = 0
    min_quorum = 3
    if loan["group_id"]:
        group = conn.execute(
            "SELECT * FROM tbl_groups WHERE group_id = ?", (loan["group_id"],)
        ).fetchone()
        if group is not None:
            min_quorum = max(3, int(group["min_quorum"]))
        member_count = conn.execute(
            "SELECT COUNT(*) AS c FROM tbl_group_guarantees WHERE group_id = ?",
            (loan["group_id"],),
        ).fetchone()["c"]

    context: dict[str, Any] = {
        "monthly_income": payload.get("monthly_income", borrower["monthly_income"]),
        "existing_monthly_debt": payload.get(
            "existing_monthly_debt", borrower["existing_monthly_debt"]
        ),
        "principal_amount": payload.get("principal_amount", loan["principal_amount"]),
        "annual_interest_rate": payload.get("annual_interest_rate", loan["annual_interest_rate"]),
        "term_months": payload.get("term_months", loan["term_months"]),
        "repayment_type": payload.get("repayment_type", loan["repayment_type"]),
        "group_member_count": payload.get("group_member_count", member_count),
        "group_min_quorum": payload.get("group_min_quorum", min_quorum),
        "capture_month": payload.get("capture_month"),
        "seasonal_factor": payload.get("seasonal_factor"),
        "cash_flow_factor": payload.get("cash_flow_factor"),
        "start_date": payload.get("start_date") or date.today().isoformat(),
    }
    if payload.get("proposed_installment") is not None:
        context["proposed_installment"] = payload.get("proposed_installment")
    strategy_impl = build_strategy(strategy_row["strategy_id"], dict(strategy_row))
    result = strategy_impl.score(context)
    stamp = now_iso()
    cursor = conn.execute(
        """
        INSERT INTO tbl_credit_scores
            (loan_id, strategy_id, dti_ratio, verdict, rule_version,
             breakdown_json, scored_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            loan_id,
            strategy_row["strategy_id"],
            result["dti_ratio"],
            result["verdict"],
            result["rule_version"],
            json.dumps(result["breakdown"], sort_keys=True, ensure_ascii=False),
            actor_id,
            stamp,
        ),
    )
    new_status = (
        "pending"
        if result["verdict"] == "COMMITTEE_REVIEW"
        else "rejected" if result["verdict"] == "DECLINE" else "scored"
    )
    conn.execute(
        "UPDATE tbl_loans SET strategy_id = ?, status = ?, scored_at = ?, updated_at = ? "
        "WHERE loan_id = ?",
        (strategy_row["strategy_id"], new_status, stamp, stamp, loan_id),
    )
    emit_event(
        conn,
        "LOAN_SCORED",
        entity_type="loan",
        entity_id=str(loan_id),
        actor_id=actor_id,
        actor_role=role,
        payload={
            "loan_id": loan_id,
            "score_id": cursor.lastrowid,
            "strategy_id": strategy_row["strategy_id"],
            "rule_version": result["rule_version"],
            "dti_ratio": result["dti_ratio"],
            "verdict": result["verdict"],
            "status": new_status,
        },
    )
    conn.commit()
    return {
        "score_id": cursor.lastrowid,
        "loan_id": loan_id,
        "strategy_id": strategy_row["strategy_id"],
        "strategy_name": strategy_row["strategy_name"],
        "strategy_type": strategy_row["strategy_type"],
        "dti_ratio": result["dti_ratio"],
        "verdict": result["verdict"],
        "rule_version": result["rule_version"],
        "breakdown": result["breakdown"],
        "status": new_status,
    }


@app.post("/api/v1/mfi/underwriting/approve")
def approve_loan(
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload, extra_role_keys=("checker_role",))
    loan_id = payload.get("loan_id")
    maker_id = payload.get("maker_id")
    checker_id = payload.get("checker_id")
    decision_raw = str(payload.get("decision") or "approved").strip().lower()
    if decision_raw in ("approve", "approved", "accept", "accepted"):
        decision = "approved"
    elif decision_raw in ("reject", "rejected", "decline", "declined"):
        decision = "rejected"
    else:
        raise HTTPException(status_code=400, detail=f"Invalid decision: {decision_raw}")
    if not loan_id:
        raise HTTPException(status_code=400, detail="Missing required field: loan_id")
    if not maker_id or not checker_id:
        raise HTTPException(
            status_code=400, detail="Missing required fields: maker_id and checker_id"
        )
    require_permission(
        conn,
        role,
        "approve_checker",
        actor_id=str(checker_id or actor_id),
        action="loan approval checker",
        entity_type="loan",
        entity_id=str(loan_id),
    )
    enforce_maker_checker(
        conn,
        maker_id,
        checker_id,
        loan_id=str(loan_id),
        actor_role=role,
        action="loan_approval",
    )
    loan = conn.execute("SELECT * FROM tbl_loans WHERE loan_id = ?", (loan_id,)).fetchone()
    if loan is None:
        raise HTTPException(status_code=404, detail=f"Loan not found: {loan_id}")
    if loan["status"] not in ("scored", "pending"):
        raise HTTPException(
            status_code=409,
            detail=f"Loan in status '{loan['status']}' cannot be approved",
        )
    if loan["group_id"]:
        group = conn.execute(
            "SELECT * FROM tbl_groups WHERE group_id = ?", (loan["group_id"],)
        ).fetchone()
        if group is not None:
            member_count = conn.execute(
                "SELECT COUNT(*) AS c FROM tbl_group_guarantees WHERE group_id = ?",
                (loan["group_id"],),
            ).fetchone()["c"]
            required = max(3, int(group["min_quorum"]))
            if member_count < required:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"Group guarantee quorum not met: {member_count} of {required} required"
                    ),
                )
    latest_score = conn.execute(
        "SELECT * FROM tbl_credit_scores WHERE loan_id = ? ORDER BY score_id DESC LIMIT 1",
        (loan_id,),
    ).fetchone()
    if latest_score is not None and latest_score["verdict"] == "DECLINE" and decision == "approved":
        raise HTTPException(
            status_code=422,
            detail="DTI exceeds hard regulatory ceiling; declined loans cannot be approved",
        )
    signature = (
        payload.get("ed25519_sig")
        or payload.get("signature")
        or sign_approval_event(str(loan_id), str(maker_id), str(checker_id), decision)
    )
    stamp = now_iso()
    maker_role = str(payload.get("maker_role") or "field_credit_officer")
    checker_role = role
    try:
        cursor = conn.execute(
            """
            INSERT INTO tbl_approval_logs
                (loan_id, maker_id, checker_id, maker_role, checker_role,
                 decision, comments, ed25519_sig, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                loan_id,
                str(maker_id),
                str(checker_id),
                maker_role,
                checker_role,
                decision,
                payload.get("comments"),
                str(signature),
                stamp,
            ),
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=403, detail=f"Forbidden (SoD): {exc}")
    new_status = "approved" if decision == "approved" else "rejected"
    if decision == "approved":
        conn.execute(
            "UPDATE tbl_loans SET status = ?, approved_at = ?, updated_at = ? WHERE loan_id = ?",
            (new_status, stamp, stamp, loan_id),
        )
    else:
        conn.execute(
            "UPDATE tbl_loans SET status = ?, updated_at = ? WHERE loan_id = ?",
            (new_status, stamp, loan_id),
        )
    emit_event(
        conn,
        "LOAN_APPROVED" if decision == "approved" else "LOAN_REJECTED",
        entity_type="loan",
        entity_id=str(loan_id),
        actor_id=str(checker_id),
        actor_role=checker_role,
        payload={
            "loan_id": loan_id,
            "log_id": cursor.lastrowid,
            "maker_id": maker_id,
            "checker_id": checker_id,
            "maker_role": maker_role,
            "checker_role": checker_role,
            "decision": decision,
            "dti_verdict": latest_score["verdict"] if latest_score else None,
        },
    )
    conn.commit()
    return {
        "log_id": cursor.lastrowid,
        "loan_id": loan_id,
        "maker_id": maker_id,
        "checker_id": checker_id,
        "maker_role": maker_role,
        "checker_role": checker_role,
        "decision": decision,
        "comments": payload.get("comments"),
        "ed25519_sig": str(signature),
        "loan_status": new_status,
        "status": new_status,
        "created_at": stamp,
    }


# ---------------------------------------------------------------------------
# Loans: list and disbursement
# ---------------------------------------------------------------------------

def _attach_loan_details(conn: sqlite3.Connection, row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    loan_id = row["loan_id"]
    score = conn.execute(
        "SELECT * FROM tbl_credit_scores WHERE loan_id = ? ORDER BY score_id DESC LIMIT 1",
        (loan_id,),
    ).fetchone()
    item["latest_score"] = dict(score) if score else None
    approval = conn.execute(
        "SELECT * FROM tbl_approval_logs WHERE loan_id = ? ORDER BY log_id DESC LIMIT 1",
        (loan_id,),
    ).fetchone()
    item["latest_approval"] = dict(approval) if approval else None
    schedules = conn.execute(
        "SELECT * FROM tbl_amortization_schedules WHERE loan_id = ? ORDER BY installment_no",
        (loan_id,),
    ).fetchall()
    schedule_list = [dict(s) for s in schedules]
    item["schedule"] = schedule_list
    item["installment_count"] = len(schedule_list)
    item["total_payable"] = round(sum(float(s["installment_amount"]) for s in schedule_list), 2)
    item["total_paid"] = round(sum(float(s["paid_amount"]) for s in schedule_list), 2)
    item["remaining_principal"] = round(
        sum(float(s["principal_component"]) for s in schedule_list if s["status"] != "paid"), 2
    )
    item["outstanding_balance"] = round(
        sum(
            float(s["installment_amount"]) - float(s["paid_amount"])
            for s in schedule_list
            if s["status"] != "paid"
        ),
        2,
    )
    collateral = conn.execute(
        "SELECT * FROM tbl_collateral_assets WHERE loan_id = ? ORDER BY asset_id", (loan_id,)
    ).fetchall()
    item["collateral_assets"] = [dict(c) for c in collateral]
    return item


@app.get("/api/v1/mfi/loans")
def list_loans(
    request: Request,
    status: str | None = Query(default=None),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request)
    require_permission(conn, role, "read_loans", actor_id=actor_id, action="list loans")
    base_sql = """
        SELECT l.*, b.full_name AS borrower_name, b.phone AS borrower_phone,
               b.province AS borrower_province, b.monthly_income AS borrower_monthly_income,
               b.kyc_status AS borrower_kyc_status,
               g.group_name, s.strategy_name, s.strategy_type, s.rule_version AS strategy_rule_version
        FROM tbl_loans l
        JOIN tbl_borrowers b ON b.borrower_id = l.borrower_id
        LEFT JOIN tbl_groups g ON g.group_id = l.group_id
        JOIN tbl_loan_strategies s ON s.strategy_id = l.strategy_id
    """
    params: list[Any] = []
    if status:
        base_sql += " WHERE l.status = ?"
        params.append(status)
    base_sql += " ORDER BY l.loan_id DESC"
    rows = conn.execute(base_sql, params).fetchall()
    return [_attach_loan_details(conn, row) for row in rows]


@app.post("/api/v1/mfi/loans/{loan_id}/disburse")
def disburse_loan(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] | None = Body(default=None),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    payload = payload or {}
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn,
        role,
        "disburse",
        actor_id=actor_id,
        action="disburse loan",
        entity_type="loan",
        entity_id=loan_id,
    )
    idem_key = payload.get("idempotency_key") or payload.get("idempotencyKey")
    payload_digest = _payload_hash({"loan_id": loan_id, "payload": payload})
    if idem_key:
        idem_key = str(idem_key)
        existing = conn.execute(
            "SELECT * FROM tbl_sync_idempotency WHERE idempotency_key = ?", (idem_key,)
        ).fetchone()
        if existing is not None:
            if existing["scope"] != "disburse" or existing["payload_hash"] != payload_digest:
                raise HTTPException(
                    status_code=409,
                    detail="idempotency_key already used with a mismatched disbursement payload",
                )
            stored = json.loads(existing["response_json"])
            stored["idempotent_replay"] = True
            return stored

    loan = conn.execute("SELECT * FROM tbl_loans WHERE loan_id = ?", (loan_id,)).fetchone()
    if loan is None:
        raise HTTPException(status_code=404, detail=f"Loan not found: {loan_id}")
    if loan["status"] != "approved":
        raise HTTPException(
            status_code=409,
            detail=(
                f"Loan must be in 'approved' status before disbursement "
                f"(current status: {loan['status']})"
            ),
        )
    approval = conn.execute(
        "SELECT 1 FROM tbl_approval_logs WHERE loan_id = ? AND decision = 'approved' LIMIT 1",
        (loan_id,),
    ).fetchone()
    if approval is None:
        raise HTTPException(
            status_code=409,
            detail="Checker approval is required before disbursement",
        )

    schedule_type = str(
        payload.get("repayment_type") or payload.get("schedule_type") or loan["repayment_type"]
    ).lower()
    if schedule_type not in ScheduleFactory.supported_types():
        raise HTTPException(status_code=422, detail=f"Unsupported schedule type: {schedule_type}")
    try:
        annual_rate = float(payload.get("annual_interest_rate", loan["annual_interest_rate"]))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid annual_interest_rate")
    if annual_rate < 0:
        raise HTTPException(status_code=422, detail="annual_interest_rate cannot be negative")
    try:
        term_months = int(payload.get("term_months", loan["term_months"]))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="term_months must be an integer")
    if term_months <= 0:
        raise HTTPException(status_code=422, detail="term_months must be positive")
    start_date = payload.get("disbursement_date") or payload.get("start_date") or date.today().isoformat()
    try:
        schedule = ScheduleFactory.create(
            loan["principal_amount"], annual_rate, term_months, schedule_type, start_date
        )
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=f"Invalid amortization parameters: {exc}")

    stamp = now_iso()
    schedule_rows: list[dict[str, Any]] = []
    for row in schedule["rows"]:
        installment_id = f"{loan_id}-INS-{row['installment_no']:03d}"
        conn.execute(
            """
            INSERT INTO tbl_amortization_schedules
                (installment_id, loan_id, installment_no, due_date,
                 opening_balance, installment_amount, principal_component,
                 interest_component, balance_after, status, paid_amount)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', 0)
            """,
            (
                installment_id,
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
        schedule_rows.append(
            {
                **row,
                "installment_id": installment_id,
                "status": "pending",
                "paid_amount": 0.0,
                "paid_at": None,
            }
        )
    conn.execute(
        """
        UPDATE tbl_loans
        SET status = 'active', repayment_type = ?, annual_interest_rate = ?,
            term_months = ?, disbursed_at = ?, updated_at = ?
        WHERE loan_id = ?
        """,
        (schedule_type, annual_rate, term_months, stamp, stamp, loan_id),
    )
    emit_event(
        conn,
        "LOAN_DISBURSED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={
            "loan_id": loan_id,
            "principal_amount": float(loan["principal_amount"]),
            "disbursed_at": stamp,
            "repayment_type": schedule_type,
            "approval_checked": True,
        },
    )
    emit_event(
        conn,
        "AMORTIZATION_SCHEDULE_CREATED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={
            "loan_id": loan_id,
            "schedule_type": schedule["schedule_type"],
            "total_principal": schedule["total_principal"],
            "total_interest": schedule["total_interest"],
            "total_payable": schedule["total_payable"],
            "installment_count": schedule["installment_count"],
        },
    )
    response = {
        "loan_id": loan_id,
        "status": "active",
        "loan_status": "active",
        "schedule_type": schedule_type,
        "principal_amount": schedule["principal_amount"],
        "annual_interest_rate": schedule["annual_interest_rate"],
        "term_months": schedule["term_months"],
        "disbursement_date": schedule["start_date"],
        "disbursed_at": stamp,
        "total_principal": schedule["total_principal"],
        "total_interest": schedule["total_interest"],
        "total_payable": schedule["total_payable"],
        "installment_count": schedule["installment_count"],
        "schedule": schedule_rows,
        "idempotent_replay": False,
    }
    if idem_key:
        conn.execute(
            """
            INSERT INTO tbl_sync_idempotency
                (idempotency_key, scope, payload_hash, response_json, processed_at)
            VALUES (?, 'disburse', ?, ?, ?)
            """,
            (
                idem_key,
                payload_digest,
                json.dumps(response, sort_keys=True, ensure_ascii=False),
                stamp,
            ),
        )
    conn.commit()
    return response


# ---------------------------------------------------------------------------
# Repayment capture and automated reconciliation
# ---------------------------------------------------------------------------

@app.post("/api/v1/mfi/repayments/capture", status_code=201)
def capture_repayment(
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn,
        role,
        "capture_repayment",
        actor_id=actor_id,
        action="capture repayment",
        entity_type="loan",
        entity_id=str(payload.get("loan_id")),
    )
    result = _capture_repayment_core(
        conn, payload, actor_id=actor_id, actor_role=role, source="api"
    )
    conn.commit()
    return result


@app.post("/api/v1/mfi/repayments/reconcile")
def reconcile_repayments(
    request: Request,
    payload: dict[str, Any] | None = Body(default=None),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    payload = payload or {}
    actor_id, role = _resolve_actor(request, payload)
    require_permission(conn, role, "reconcile", actor_id=actor_id, action="run reconciliation")
    stamp = now_iso()
    today = date.today().isoformat()

    overdue_update = conn.execute(
        """
        UPDATE tbl_amortization_schedules
        SET status = 'overdue'
        WHERE status = 'pending' AND due_date < ?
          AND loan_id IN (SELECT loan_id FROM tbl_loans WHERE status = 'active')
        """,
        (today,),
    )
    overdue_marked = overdue_update.rowcount

    batch_id = payload.get("batch_id")
    batch_ref = payload.get("batch_ref")
    loan_filter = payload.get("loan_id")
    if batch_id not in (None, ""):
        try:
            batch_id = int(batch_id)
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="batch_id must be an integer")
        batches = conn.execute(
            "SELECT * FROM tbl_recon_batches WHERE batch_id = ?", (batch_id,)
        ).fetchall()
        if not batches:
            raise HTTPException(status_code=404, detail=f"Recon batch not found: {batch_id}")
    elif batch_ref:
        batches = conn.execute(
            "SELECT * FROM tbl_recon_batches WHERE batch_ref = ?", (str(batch_ref),)
        ).fetchall()
        if not batches:
            raise HTTPException(status_code=404, detail=f"Recon batch not found: {batch_ref}")
    else:
        batches = conn.execute("SELECT * FROM tbl_recon_batches ORDER BY batch_id").fetchall()

    batch_results: list[dict[str, Any]] = []
    for batch in batches:
        stats = conn.execute(
            """
            SELECT COUNT(*) AS total,
                   COALESCE(SUM(amount), 0) AS total_collected,
                   COALESCE(SUM(CASE WHEN status = 'matched' THEN 1 ELSE 0 END), 0) AS matched,
                   COALESCE(SUM(CASE WHEN status <> 'matched' THEN 1 ELSE 0 END), 0) AS discrepancy
            FROM tbl_repayments WHERE recon_batch_id = ?
            """,
            (batch["batch_id"],),
        ).fetchone()
        matched_count = int(stats["matched"])
        discrepancy_count = int(stats["discrepancy"])
        if discrepancy_count > 0:
            status = "discrepancy"
        elif matched_count > 0:
            status = "matched"
        else:
            status = "pending"
        total_collected = round(float(stats["total_collected"]), 2)
        if (
            batch["status"] != status
            or abs(float(batch["total_collected"]) - total_collected) > 0.009
            or int(batch["matched_count"]) != matched_count
            or int(batch["discrepancy_count"]) != discrepancy_count
        ):
            conn.execute(
                """
                UPDATE tbl_recon_batches
                SET status = ?, total_collected = ?, matched_count = ?,
                    discrepancy_count = ?, updated_at = ?
                WHERE batch_id = ?
                """,
                (status, total_collected, matched_count, discrepancy_count, stamp, batch["batch_id"]),
            )
        batch_results.append(
            {
                "batch_id": batch["batch_id"],
                "batch_ref": batch["batch_ref"],
                "status": status,
                "total_collected": total_collected,
                "matched_count": matched_count,
                "discrepancy_count": discrepancy_count,
                "updated_at": stamp,
            }
        )

    disc_sql = """
        SELECT r.repayment_id, r.loan_id, r.installment_id, r.amount, r.status,
               r.discrepancy_reason, r.recon_batch_id, r.created_at, rb.batch_ref
        FROM tbl_repayments r
        LEFT JOIN tbl_recon_batches rb ON rb.batch_id = r.recon_batch_id
        WHERE r.status <> 'matched'
    """
    disc_params: list[Any] = []
    if loan_filter:
        disc_sql += " AND r.loan_id = ?"
        disc_params.append(str(loan_filter))
    disc_sql += " ORDER BY r.created_at DESC"
    discrepancy_items = [dict(row) for row in conn.execute(disc_sql, disc_params).fetchall()]

    overdue_sql = """
        SELECT s.schedule_id, s.installment_id, s.loan_id, s.installment_no,
               s.due_date, s.installment_amount, s.paid_amount, s.status,
               l.borrower_id, b.full_name AS borrower_name
        FROM tbl_amortization_schedules s
        JOIN tbl_loans l ON l.loan_id = s.loan_id
        JOIN tbl_borrowers b ON b.borrower_id = l.borrower_id
        WHERE s.status = 'overdue' AND l.status = 'active'
    """
    overdue_params: list[Any] = []
    if loan_filter:
        overdue_sql += " AND s.loan_id = ?"
        overdue_params.append(str(loan_filter))
    overdue_sql += " ORDER BY s.due_date, s.installment_no"
    overdue_installments = [dict(row) for row in conn.execute(overdue_sql, overdue_params).fetchall()]

    matched_batches = sum(1 for b in batch_results if b["status"] == "matched")
    discrepancy_batches = sum(1 for b in batch_results if b["status"] == "discrepancy")
    result = {
        "run_at": stamp,
        "batches_checked": len(batch_results),
        "matched_batches": matched_batches,
        "discrepancy_batches": discrepancy_batches,
        "total_collected": round(sum(b["total_collected"] for b in batch_results), 2),
        "discrepancies": len(discrepancy_items),
        "discrepancy_items": discrepancy_items,
        "overdue_marked": overdue_marked,
        "overdue_installments": len(overdue_installments),
        "overdue_items": overdue_installments,
        "batches": batch_results,
    }
    emit_event(
        conn,
        "RECONCILIATION_RUN",
        entity_type="recon_batch",
        entity_id=str(batch_ref or batch_id or "ALL"),
        actor_id=actor_id,
        actor_role=role,
        payload={
            "batches_checked": len(batch_results),
            "matched_batches": matched_batches,
            "discrepancy_batches": discrepancy_batches,
            "discrepancies": len(discrepancy_items),
            "overdue_installments": len(overdue_installments),
            "overdue_marked": overdue_marked,
        },
    )
    conn.commit()
    return result


# ---------------------------------------------------------------------------
# Audit trail export, verification, tamper simulation, demo reset
# ---------------------------------------------------------------------------

@app.get("/api/v1/mfi/audit/export")
def export_audit_trail(
    request: Request,
    format: str = Query(default="json"),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request)
    require_permission(conn, role, "export_audit", actor_id=actor_id, action="export audit trail")
    fmt = (format or "json").strip().lower()
    if fmt not in ("json", "csv"):
        raise HTTPException(status_code=400, detail="format must be 'json' or 'csv'")
    count_before = conn.execute("SELECT COUNT(*) AS c FROM tbl_audit_logs").fetchone()["c"]
    emit_event(
        conn,
        "AUDIT_EXPORTED",
        entity_type="audit_log",
        entity_id="tbl_audit_logs",
        actor_id=actor_id,
        actor_role=role,
        payload={"format": fmt, "record_count_before_export": count_before},
    )
    if fmt == "csv":
        content = audit_mod.export_csv(conn)
        conn.commit()
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="mfi_audit_trail.csv"'},
        )
    bundle = audit_mod.build_export_bundle(conn)
    conn.commit()
    return JSONResponse(
        content=bundle,
        headers={"Content-Disposition": 'inline; filename="mfi_audit_trail.json"'},
    )


@app.get("/api/v1/mfi/audit/verify")
def verify_audit_trail(request: Request, conn: sqlite3.Connection = Depends(get_db_conn)):
    actor_id, role = _resolve_actor(request)
    require_permission(conn, role, "verify_audit", actor_id=actor_id, action="verify audit chain")
    return verify_chain(conn)


@app.post("/api/v1/mfi/audit/simulate-tamper")
def simulate_audit_tamper(request: Request, conn: sqlite3.Connection = Depends(get_db_conn)):
    actor_id, role = _resolve_actor(request)
    require_permission(
        conn, role, "simulate_tamper", actor_id=actor_id, action="simulate audit tamper"
    )
    return audit_mod.simulate_tamper(conn)


@app.post("/api/v1/mfi/demo/reset")
def reset_demo_data(request: Request, conn: sqlite3.Connection = Depends(get_db_conn)):
    actor_id, role = _resolve_actor(request)
    require_permission(conn, role, "reset_demo", actor_id=actor_id, action="reset demo data")
    conn.commit()
    summary = audit_mod.reset_demo()
    return {
        "status": "reset",
        "message": "Demo database reset and reseeded with hash-chained audit trail",
        **summary,
    }


# ---------------------------------------------------------------------------
# Dashboard statistics
# ---------------------------------------------------------------------------

@app.get("/api/v1/mfi/dashboard/stats")
def dashboard_stats(request: Request, conn: sqlite3.Connection = Depends(get_db_conn)):
    actor_id, role = _resolve_actor(request)
    require_permission(conn, role, "view_dashboard", actor_id=actor_id, action="view dashboard")
    stats: dict[str, Any] = {}
    stats["total_borrowers"] = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_borrowers"
    ).fetchone()["c"]
    stats["verified_borrowers"] = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_borrowers WHERE kyc_status = 'verified'"
    ).fetchone()["c"]
    stats["pending_kyc_borrowers"] = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_borrowers WHERE kyc_status = 'pending'"
    ).fetchone()["c"]
    stats["total_groups"] = conn.execute("SELECT COUNT(*) AS c FROM tbl_groups").fetchone()["c"]
    stats["total_loans"] = conn.execute("SELECT COUNT(*) AS c FROM tbl_loans").fetchone()["c"]
    stats["active_loans"] = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_loans WHERE status = 'active'"
    ).fetchone()["c"]
    stats["pending_review_loans"] = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_loans WHERE status IN ('pending', 'scored')"
    ).fetchone()["c"]
    stats["approved_awaiting_disbursement"] = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_loans WHERE status = 'approved'"
    ).fetchone()["c"]
    stats["closed_loans"] = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_loans WHERE status = 'closed'"
    ).fetchone()["c"]
    stats["total_principal_book"] = round(
        float(
            conn.execute("SELECT COALESCE(SUM(principal_amount), 0) AS v FROM tbl_loans").fetchone()["v"]
        ),
        2,
    )
    stats["total_disbursed"] = round(
        float(
            conn.execute(
                "SELECT COALESCE(SUM(principal_amount), 0) AS v FROM tbl_loans "
                "WHERE disbursed_at IS NOT NULL"
            ).fetchone()["v"]
        ),
        2,
    )
    stats["total_outstanding"] = round(
        float(
            conn.execute(
                """
                SELECT COALESCE(SUM(s.principal_component), 0) AS v
                FROM tbl_amortization_schedules s
                JOIN tbl_loans l ON l.loan_id = s.loan_id
                WHERE l.status = 'active' AND s.status <> 'paid'
                """
            ).fetchone()["v"]
        ),
        2,
    )
    stats["total_collected"] = round(
        float(
            conn.execute("SELECT COALESCE(SUM(amount), 0) AS v FROM tbl_repayments").fetchone()["v"]
        ),
        2,
    )
    stats["total_scheduled"] = round(
        float(
            conn.execute(
                "SELECT COALESCE(SUM(installment_amount), 0) AS v FROM tbl_amortization_schedules"
            ).fetchone()["v"]
        ),
        2,
    )
    sched_counts = conn.execute(
        """
        SELECT COUNT(*) AS total,
               COALESCE(SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END), 0) AS paid,
               COALESCE(SUM(CASE WHEN status = 'overdue' THEN 1 ELSE 0 END), 0) AS overdue,
               COALESCE(SUM(CASE WHEN status = 'partial' THEN 1 ELSE 0 END), 0) AS partial
        FROM tbl_amortization_schedules
        """
    ).fetchone()
    total_inst = int(sched_counts["total"])
    paid_inst = int(sched_counts["paid"])
    stats["total_installments"] = total_inst
    stats["paid_installments"] = paid_inst
    stats["overdue_installments"] = int(sched_counts["overdue"])
    stats["partial_installments"] = int(sched_counts["partial"])
    stats["repayment_rate"] = (
        round((paid_inst / total_inst) * 100.0, 2) if total_inst > 0 else 0.0
    )
    stats["portfolio_at_risk"] = round(
        float(
            conn.execute(
                "SELECT COALESCE(SUM(installment_amount - paid_amount), 0) AS v "
                "FROM tbl_amortization_schedules WHERE status = 'overdue'"
            ).fetchone()["v"]
        ),
        2,
    )
    stats["repayment_count"] = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_repayments"
    ).fetchone()["c"]
    stats["discrepancy_count"] = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_repayments WHERE status <> 'matched'"
    ).fetchone()["c"]

    active_strategy = conn.execute(
        "SELECT * FROM tbl_loan_strategies WHERE is_active = 1 LIMIT 1"
    ).fetchone()
    if active_strategy is not None:
        stats["active_strategy"] = _strategy_dict(active_strategy)
    else:
        stats["active_strategy"] = None
    stats["strategies"] = [
        _strategy_dict(row)
        for row in conn.execute(
            "SELECT * FROM tbl_loan_strategies ORDER BY is_active DESC, strategy_id"
        ).fetchall()
    ]

    verification = verify_chain(conn)
    stats["audit_count"] = verification["total_rows"]
    stats["audit_chain_valid"] = verification["valid"]
    stats["audit_head_hash"] = verification["head_hash"]
    stats["audit_verification"] = verification

    recent_loans = conn.execute(
        """
        SELECT l.loan_id, l.borrower_id, b.full_name AS borrower_name, l.principal_amount,
               l.status, l.repayment_type, l.purpose, l.created_at,
               (SELECT cs.dti_ratio FROM tbl_credit_scores cs
                WHERE cs.loan_id = l.loan_id ORDER BY cs.score_id DESC LIMIT 1) AS dti_ratio,
               (SELECT cs.verdict FROM tbl_credit_scores cs
                WHERE cs.loan_id = l.loan_id ORDER BY cs.score_id DESC LIMIT 1) AS verdict
        FROM tbl_loans l
        JOIN tbl_borrowers b ON b.borrower_id = l.borrower_id
        ORDER BY l.created_at DESC, l.loan_id DESC
        LIMIT 5
        """
    ).fetchall()
    stats["recent_loans"] = [dict(row) for row in recent_loans]

    province_rows = conn.execute(
        """
        SELECT b.province,
               COUNT(DISTINCT b.borrower_id) AS borrower_count,
               COUNT(DISTINCT b.group_id) AS group_count,
               COALESCE(SUM(CASE WHEN l.status = 'active' THEN l.principal_amount ELSE 0 END), 0)
                   AS active_principal
        FROM tbl_borrowers b
        LEFT JOIN tbl_loans l ON l.borrower_id = b.borrower_id
        GROUP BY b.province
        ORDER BY b.province
        """
    ).fetchall()
    stats["provinces"] = [
        {
            "province": row["province"],
            "borrower_count": row["borrower_count"],
            "group_count": row["group_count"],
            "active_principal": round(float(row["active_principal"]), 2),
        }
        for row in province_rows
    ]
    return stats


# ---------------------------------------------------------------------------
# 12-Step Loan Lifecycle Wizard API (Maker / Checker)
# ---------------------------------------------------------------------------

def _authority_tier(principal: float) -> str:
    if principal <= 1500.0:
        return "Branch Checker (Up to $1,500)"
    if principal <= 5000.0:
        return "Senior Credit Checker ($1,501 - $5,000)"
    return "Credit Committee Checker (Above $5,000)"


def _aging_and_provisioning(dpd: int) -> tuple[str, float]:
    if dpd <= 0:
        return "Current (0 days)", 1.0
    if dpd <= 30:
        return "1-30 Days Past Due", 5.0
    if dpd <= 60:
        return "31-60 Days Past Due", 25.0
    if dpd <= 90:
        return "61-90 Days Past Due", 50.0
    return "90+ Days (NPL)", 100.0


def _next_borrower_id(conn: sqlite3.Connection) -> str:
    return _next_sequence_id(conn, "tbl_borrowers", "borrower_id", "BRW-")


def _ensure_workflow_row(conn: sqlite3.Connection, loan: sqlite3.Row) -> sqlite3.Row:
    wf = conn.execute(
        "SELECT * FROM tbl_loan_workflow WHERE loan_id = ?", (loan["loan_id"],)
    ).fetchone()
    if wf is not None:
        return wf
    status = str(loan["status"]).lower()
    mapping = {
        "draft": (2, 1, "in_progress"),
        "synced": (3, 2, "in_progress"),
        "scored": (5, 4, "in_progress"),
        "pending": (5, 4, "in_progress"),
        "approved": (6, 5, "in_progress"),
        "active": (10, 9, "in_progress"),
        "closed": (12, 12, "closed_released"),
        "defaulted": (12, 11, "in_progress"),
        "rejected": (5, 4, "rejected"),
    }
    cur_step, comp_step, outcome = mapping.get(status, (2, 1, "in_progress"))
    approval = conn.execute(
        "SELECT checker_id FROM tbl_approval_logs WHERE loan_id = ? ORDER BY log_id DESC LIMIT 1",
        (loan["loan_id"],),
    ).fetchone()
    checker_id = approval["checker_id"] if approval else None
    stamp = now_iso()
    conn.execute(
        """
        INSERT INTO tbl_loan_workflow
            (loan_id, current_step, completed_step, maker_id, checker_id,
             outcome, stage_data_json, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, '{}', ?, ?)
        """,
        (
            loan["loan_id"],
            cur_step,
            comp_step,
            loan["maker_id"] or "USR-MAKER-01",
            checker_id,
            outcome,
            stamp,
            stamp,
        ),
    )
    return conn.execute(
        "SELECT * FROM tbl_loan_workflow WHERE loan_id = ?", (loan["loan_id"],)
    ).fetchone()


def _load_lifecycle_loan(conn: sqlite3.Connection, loan_id: str) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT l.*, b.full_name AS borrower_name, b.national_id AS borrower_national_id,
               b.phone AS borrower_phone, b.village AS borrower_village,
               b.district AS borrower_district, b.province AS borrower_province,
               b.monthly_income AS borrower_monthly_income,
               b.existing_monthly_debt AS borrower_existing_debt,
               b.kyc_status AS borrower_kyc_status,
               g.group_name, s.strategy_name, s.strategy_type, s.rule_version AS strategy_rule_version
        FROM tbl_loans l
        JOIN tbl_borrowers b ON b.borrower_id = l.borrower_id
        LEFT JOIN tbl_groups g ON g.group_id = l.group_id
        JOIN tbl_loan_strategies s ON s.strategy_id = l.strategy_id
        WHERE l.loan_id = ?
        """,
        (loan_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Loan not found: {loan_id}")
    wf = _ensure_workflow_row(conn, row)
    item = _attach_loan_details(conn, row)
    repayments = conn.execute(
        "SELECT * FROM tbl_repayments WHERE loan_id = ? ORDER BY created_at DESC, repayment_id DESC",
        (loan_id,),
    ).fetchall()
    item["repayments"] = [dict(r) for r in repayments]
    try:
        stage_data = json.loads(wf["stage_data_json"] or "{}")
    except json.JSONDecodeError:
        stage_data = {}
    item["workflow"] = {
        "loan_id": wf["loan_id"],
        "current_step": int(wf["current_step"]),
        "completed_step": int(wf["completed_step"]),
        "maker_id": wf["maker_id"],
        "checker_id": wf["checker_id"],
        "outcome": wf["outcome"],
        "stage_data": stage_data,
        "updated_at": wf["updated_at"],
    }
    return item


def _require_step_gate(
    conn: sqlite3.Connection, loan_id: str, step_num: int
) -> tuple[sqlite3.Row, sqlite3.Row, dict[str, Any]]:
    loan = conn.execute("SELECT * FROM tbl_loans WHERE loan_id = ?", (loan_id,)).fetchone()
    if loan is None:
        raise HTTPException(status_code=404, detail=f"Loan not found: {loan_id}")
    wf = _ensure_workflow_row(conn, loan)
    if wf["outcome"] == "rejected":
        raise HTTPException(
            status_code=409,
            detail="Loan was rejected in an earlier step and cannot advance further",
        )
    if int(wf["completed_step"]) < step_num - 1:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Step {step_num} is locked until Step {step_num - 1} is completed "
                f"(completed_step={wf['completed_step']})"
            ),
        )
    try:
        stage_data = json.loads(wf["stage_data_json"] or "{}")
    except json.JSONDecodeError:
        stage_data = {}
    return loan, wf, stage_data


def _save_workflow_step(
    conn: sqlite3.Connection,
    loan_id: str,
    wf: sqlite3.Row,
    stage_data: dict[str, Any],
    step_num: int,
    step_payload: dict[str, Any],
    *,
    checker_id: str | None = None,
    outcome: str | None = None,
    completed_step: int | None = None,
    current_step: int | None = None,
) -> None:
    stage_data[f"step_{step_num}"] = step_payload
    new_completed = completed_step if completed_step is not None else max(int(wf["completed_step"]), step_num)
    new_current = current_step if current_step is not None else min(12, step_num + 1)
    new_checker = checker_id or wf["checker_id"]
    new_outcome = outcome or wf["outcome"] or "in_progress"
    stamp = now_iso()
    conn.execute(
        """
        UPDATE tbl_loan_workflow
        SET current_step = ?, completed_step = ?, checker_id = ?,
            outcome = ?, stage_data_json = ?, updated_at = ?
        WHERE loan_id = ?
        """,
        (
            new_current,
            new_completed,
            new_checker,
            new_outcome,
            json.dumps(stage_data, sort_keys=True, ensure_ascii=False),
            stamp,
            loan_id,
        ),
    )


@app.get("/api/v1/mfi/lifecycle/loans")
def list_lifecycle_loans(request: Request, conn: sqlite3.Connection = Depends(get_db_conn)):
    actor_id, role = _resolve_actor(request)
    require_permission(conn, role, "lifecycle_read", actor_id=actor_id, action="list lifecycle loans")
    rows = conn.execute(
        "SELECT loan_id FROM tbl_loans ORDER BY created_at DESC, loan_id DESC"
    ).fetchall()
    result = [_load_lifecycle_loan(conn, r["loan_id"]) for r in rows]
    conn.commit()
    return result


@app.get("/api/v1/mfi/lifecycle/loans/{loan_id}")
def get_lifecycle_loan(
    loan_id: str, request: Request, conn: sqlite3.Connection = Depends(get_db_conn)
):
    actor_id, role = _resolve_actor(request)
    require_permission(
        conn, role, "lifecycle_read", actor_id=actor_id, action="get lifecycle loan", entity_type="loan", entity_id=loan_id
    )
    result = _load_lifecycle_loan(conn, loan_id)
    conn.commit()
    return result


@app.post("/api/v1/mfi/lifecycle/step/1-origination", status_code=201)
def lifecycle_step_1_origination(
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(conn, role, "step_1_origination", actor_id=actor_id, action="step 1 origination")

    channel = str(payload.get("channel") or "branch").strip().lower()
    if channel not in ("branch", "rm", "digital_lead"):
        raise HTTPException(status_code=400, detail="channel must be branch, rm, or digital_lead")
    branch_name = str(payload.get("branch_name") or "Phnom Penh Main Branch").strip()
    officer_name = str(payload.get("officer_name") or actor_id).strip()
    principal = _round2(payload.get("principal_amount") or 1200, "principal_amount")
    try:
        term_months = int(payload.get("term_months") or 12)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="term_months must be an integer")
    if term_months <= 0:
        raise HTTPException(status_code=400, detail="term_months must be positive")
    try:
        annual_rate = float(payload.get("annual_interest_rate", 18.0))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid annual_interest_rate")
    repayment_type = str(payload.get("repayment_type") or "declining").lower()
    if repayment_type not in ScheduleFactory.supported_types():
        raise HTTPException(status_code=400, detail=f"Unsupported repayment_type: {repayment_type}")
    purpose = str(payload.get("purpose") or "Working capital & farm expansion").strip()

    strategy_row = _find_strategy(conn, payload.get("strategy_id"))
    if strategy_row is None:
        raise HTTPException(status_code=404, detail="No active scoring strategy configured")

    stamp = now_iso()
    borrower_id = payload.get("borrower_id")
    if borrower_id:
        borrower = conn.execute(
            "SELECT borrower_id FROM tbl_borrowers WHERE borrower_id = ?", (borrower_id,)
        ).fetchone()
        if borrower is None:
            raise HTTPException(status_code=404, detail=f"Borrower not found: {borrower_id}")
        borrower_id = str(borrower_id)
    else:
        borrower_id = _next_borrower_id(conn)
        conn.execute(
            """
            INSERT INTO tbl_borrowers
                (borrower_id, full_name, province, monthly_income, existing_monthly_debt,
                 kyc_status, created_at)
            VALUES (?, ?, ?, 0, 0, 'pending', ?)
            """,
            (borrower_id, str(payload.get("borrower_name") or "New Applicant"), branch_name, stamp),
        )

    loan_id = str(payload.get("loan_id") or _next_loan_id(conn))
    if conn.execute("SELECT 1 FROM tbl_loans WHERE loan_id = ?", (loan_id,)).fetchone():
        raise HTTPException(status_code=409, detail=f"Loan already exists: {loan_id}")

    conn.execute(
        """
        INSERT INTO tbl_loans
            (loan_id, borrower_id, group_id, strategy_id, principal_amount,
             annual_interest_rate, term_months, repayment_type, purpose, status,
             maker_id, created_by, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft', ?, ?, ?, ?)
        """,
        (
            loan_id,
            borrower_id,
            payload.get("group_id"),
            strategy_row["strategy_id"],
            principal,
            annual_rate,
            term_months,
            repayment_type,
            purpose,
            actor_id,
            actor_id,
            stamp,
            stamp,
        ),
    )
    step1_data = {
        "channel": channel,
        "branch_name": branch_name,
        "officer_name": officer_name,
        "principal_amount": principal,
        "term_months": term_months,
        "annual_interest_rate": annual_rate,
        "repayment_type": repayment_type,
        "purpose": purpose,
        "completed_by": actor_id,
        "completed_at": stamp,
    }
    conn.execute(
        """
        INSERT INTO tbl_loan_workflow
            (loan_id, current_step, completed_step, maker_id, checker_id,
             outcome, stage_data_json, created_at, updated_at)
        VALUES (?, 2, 1, ?, NULL, 'in_progress', ?, ?, ?)
        """,
        (
            loan_id,
            actor_id,
            json.dumps({"step_1": step1_data}, sort_keys=True, ensure_ascii=False),
            stamp,
            stamp,
        ),
    )
    emit_event(
        conn,
        "STEP_1_ORIGINATION_CREATED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, "borrower_id": borrower_id, **step1_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/2-kyc")
def lifecycle_step_2_kyc(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_2_kyc", actor_id=actor_id, action="step 2 application & kyc", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 2)

    full_name = str(payload.get("full_name") or "").strip()
    national_id = str(payload.get("national_id") or "").strip()
    province = str(payload.get("province") or "Takeo").strip()
    if not full_name:
        raise HTTPException(status_code=400, detail="Missing required field: full_name")
    if not national_id:
        raise HTTPException(status_code=400, detail="Missing required field: national_id")
    if not payload.get("consent_signed"):
        raise HTTPException(status_code=422, detail="Borrower consent must be signed")
    monthly_income = _round2(payload.get("monthly_income"), "monthly_income", allow_zero=True)
    existing_debt = _round2(payload.get("existing_monthly_debt", 0), "existing_monthly_debt", allow_zero=True)
    docs_verified = payload.get("docs_verified") or {
        "id_card": True,
        "income_proof": True,
        "residence_cert": True,
    }

    dup_nid = conn.execute(
        "SELECT borrower_id FROM tbl_borrowers WHERE national_id = ? AND borrower_id <> ?",
        (national_id, loan["borrower_id"]),
    ).fetchone()
    if dup_nid is not None:
        raise HTTPException(status_code=409, detail=f"National ID already registered: {national_id}")

    stamp = now_iso()
    conn.execute(
        """
        UPDATE tbl_borrowers
        SET full_name = ?, national_id = ?, phone = ?, village = ?, district = ?,
            province = ?, monthly_income = ?, existing_monthly_debt = ?, kyc_status = 'verified'
        WHERE borrower_id = ?
        """,
        (
            full_name,
            national_id,
            payload.get("phone"),
            payload.get("village"),
            payload.get("district"),
            province,
            monthly_income,
            existing_debt,
            loan["borrower_id"],
        ),
    )
    conn.execute(
        "UPDATE tbl_loans SET status = CASE WHEN status = 'draft' THEN 'synced' ELSE status END, synced_at = COALESCE(synced_at, ?), updated_at = ? WHERE loan_id = ?",
        (stamp, stamp, loan_id),
    )
    step2_data = {
        "full_name": full_name,
        "national_id": national_id,
        "phone": payload.get("phone") or "",
        "village": payload.get("village") or "",
        "district": payload.get("district") or "",
        "province": province,
        "monthly_income": monthly_income,
        "existing_monthly_debt": existing_debt,
        "docs_verified": docs_verified,
        "consent_signed": True,
        "completed_by": actor_id,
        "completed_at": stamp,
    }
    _save_workflow_step(conn, loan_id, wf, stage_data, 2, step2_data)
    emit_event(
        conn,
        "STEP_2_KYC_COMPLETED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, "borrower_id": loan["borrower_id"], **step2_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/3-bureau-aml")
def lifecycle_step_3_bureau_aml(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_3_bureau_aml", actor_id=actor_id, action="step 3 bureau & aml check", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 3)
    enforce_maker_checker(
        conn, wf["maker_id"], actor_id, loan_id=loan_id, actor_role=role, action="step_3_bureau_aml"
    )

    try:
        cbc_score = int(payload.get("cbc_score", 710))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="cbc_score must be an integer")
    cbc_status = str(payload.get("cbc_status") or "clear").lower()
    aml_status = str(payload.get("aml_status") or "clear").lower()
    blacklist_status = str(payload.get("blacklist_status") or "clear").lower()
    decision = str(payload.get("decision") or "clear").lower()
    if aml_status != "clear" or blacklist_status != "clear" or cbc_status != "clear":
        decision = "reject"

    stamp = now_iso()
    is_rejected = decision == "reject"
    if is_rejected:
        conn.execute(
            "UPDATE tbl_loans SET status = 'rejected', updated_at = ? WHERE loan_id = ?",
            (stamp, loan_id),
        )
    step3_data = {
        "cbc_score": cbc_score,
        "cbc_status": cbc_status,
        "aml_status": aml_status,
        "blacklist_status": blacklist_status,
        "decision": decision,
        "notes": str(payload.get("notes") or "").strip(),
        "completed_by": actor_id,
        "completed_at": stamp,
    }
    _save_workflow_step(
        conn,
        loan_id,
        wf,
        stage_data,
        3,
        step3_data,
        checker_id=actor_id,
        outcome="rejected" if is_rejected else "in_progress",
        current_step=3 if is_rejected else 4,
    )
    emit_event(
        conn,
        "STEP_3_BUREAU_AML_REJECTED" if is_rejected else "STEP_3_BUREAU_AML_CLEARED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, **step3_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/4-appraisal")
def lifecycle_step_4_appraisal(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_4_appraisal", actor_id=actor_id, action="step 4 credit appraisal", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 4)
    borrower = conn.execute(
        "SELECT * FROM tbl_borrowers WHERE borrower_id = ?", (loan["borrower_id"],)
    ).fetchone()
    if borrower is None:
        raise HTTPException(status_code=404, detail="Borrower not found")

    gross_income = _round2(
        payload.get("gross_monthly_income", borrower["monthly_income"]),
        "gross_monthly_income",
        allow_zero=True,
    )
    monthly_expenses = _round2(
        payload.get("monthly_expenses", round(gross_income * 0.35, 2)),
        "monthly_expenses",
        allow_zero=True,
    )
    existing_debt = _round2(
        payload.get("existing_monthly_debt", borrower["existing_monthly_debt"]),
        "existing_monthly_debt",
        allow_zero=True,
    )
    net_cash_flow = round(max(0.0, gross_income - monthly_expenses), 2)

    strategy_row = _find_strategy(conn, payload.get("strategy_id") or loan["strategy_id"])
    if strategy_row is None:
        raise HTTPException(status_code=404, detail="Scoring strategy not found")

    proposed_installment = round(
        monthly_installment_estimate(
            float(loan["principal_amount"]),
            float(loan["annual_interest_rate"]),
            int(loan["term_months"]),
            str(loan["repayment_type"]),
            date.today().isoformat(),
        ),
        2,
    )
    total_debt_service = round(existing_debt + proposed_installment, 2)
    dscr = round(net_cash_flow / total_debt_service, 2) if total_debt_service > 0 else 0.0

    strategy_impl = build_strategy(strategy_row["strategy_id"], dict(strategy_row))
    score_res = strategy_impl.score(
        {
            "monthly_income": gross_income,
            "existing_monthly_debt": existing_debt,
            "principal_amount": float(loan["principal_amount"]),
            "annual_interest_rate": float(loan["annual_interest_rate"]),
            "term_months": int(loan["term_months"]),
            "repayment_type": str(loan["repayment_type"]),
            "proposed_installment": proposed_installment,
        }
    )

    stamp = now_iso()
    conn.execute(
        """
        INSERT INTO tbl_credit_scores
            (loan_id, strategy_id, dti_ratio, verdict, rule_version,
             breakdown_json, scored_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            loan_id,
            strategy_row["strategy_id"],
            score_res["dti_ratio"],
            score_res["verdict"],
            score_res["rule_version"],
            json.dumps({**score_res["breakdown"], "dscr": dscr, "net_cash_flow": net_cash_flow}, sort_keys=True),
            actor_id,
            stamp,
        ),
    )
    new_status = "pending" if score_res["verdict"] == "COMMITTEE_REVIEW" else "scored"
    conn.execute(
        "UPDATE tbl_loans SET strategy_id = ?, status = ?, scored_at = ?, updated_at = ? WHERE loan_id = ?",
        (strategy_row["strategy_id"], new_status, stamp, stamp, loan_id),
    )
    step4_data = {
        "gross_monthly_income": gross_income,
        "monthly_expenses": monthly_expenses,
        "net_cash_flow": net_cash_flow,
        "existing_monthly_debt": existing_debt,
        "proposed_installment": proposed_installment,
        "total_debt_service": total_debt_service,
        "dscr": dscr,
        "dti_ratio": score_res["dti_ratio"],
        "verdict": score_res["verdict"],
        "strategy_id": strategy_row["strategy_id"],
        "rule_version": score_res["rule_version"],
        "completed_by": actor_id,
        "completed_at": stamp,
    }
    _save_workflow_step(conn, loan_id, wf, stage_data, 4, step4_data)
    emit_event(
        conn,
        "STEP_4_APPRAISAL_COMPLETED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, **step4_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/5-approval")
def lifecycle_step_5_approval(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_5_approval", actor_id=actor_id, action="step 5 credit approval", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 5)
    enforce_maker_checker(
        conn, wf["maker_id"], actor_id, loan_id=loan_id, actor_role=role, action="step_5_credit_approval"
    )

    decision_raw = str(payload.get("decision") or "approved").strip().lower()
    decision = "approved" if decision_raw in ("approve", "approved") else "rejected"
    authority_tier = str(
        payload.get("authority_tier") or _authority_tier(float(loan["principal_amount"]))
    )
    comments = str(payload.get("comments") or "").strip()
    signature = sign_approval_event(loan_id, wf["maker_id"], actor_id, decision)
    stamp = now_iso()

    conn.execute(
        """
        INSERT INTO tbl_approval_logs
            (loan_id, maker_id, checker_id, maker_role, checker_role,
             decision, comments, ed25519_sig, created_at)
        VALUES (?, ?, ?, 'maker', ?, ?, ?, ?, ?)
        """,
        (loan_id, wf["maker_id"], actor_id, role, decision, comments, signature, stamp),
    )
    is_rejected = decision == "rejected"
    if is_rejected:
        conn.execute(
            "UPDATE tbl_loans SET status = 'rejected', updated_at = ? WHERE loan_id = ?",
            (stamp, loan_id),
        )
    else:
        conn.execute(
            "UPDATE tbl_loans SET status = 'approved', approved_at = ?, updated_at = ? WHERE loan_id = ?",
            (stamp, stamp, loan_id),
        )
    step5_data = {
        "decision": decision,
        "authority_tier": authority_tier,
        "maker_id": wf["maker_id"],
        "checker_id": actor_id,
        "comments": comments,
        "signature": signature,
        "completed_at": stamp,
    }
    _save_workflow_step(
        conn,
        loan_id,
        wf,
        stage_data,
        5,
        step5_data,
        checker_id=actor_id,
        outcome="rejected" if is_rejected else "in_progress",
        current_step=5 if is_rejected else 6,
    )
    emit_event(
        conn,
        "STEP_5_CREDIT_APPROVED" if not is_rejected else "STEP_5_CREDIT_REJECTED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, **step5_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/6-offer-agreement")
def lifecycle_step_6_offer(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_6_offer", actor_id=actor_id, action="step 6 offer & agreement", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 6)
    if not payload.get("borrower_accepted"):
        raise HTTPException(status_code=422, detail="Borrower must accept offer and sign contract")

    approved_rate = float(payload.get("approved_rate", loan["annual_interest_rate"]))
    origination_fee_pct = float(payload.get("origination_fee_pct", 1.5))
    repayment_type = str(payload.get("repayment_type") or loan["repayment_type"]).lower()
    if repayment_type not in ScheduleFactory.supported_types():
        raise HTTPException(status_code=400, detail=f"Unsupported repayment_type: {repayment_type}")
    contract_ref = str(payload.get("contract_ref") or f"CTR-{loan_id}").strip()
    signed_date = str(payload.get("signed_date") or date.today().isoformat())

    stamp = now_iso()
    conn.execute(
        "UPDATE tbl_loans SET annual_interest_rate = ?, repayment_type = ?, updated_at = ? WHERE loan_id = ?",
        (approved_rate, repayment_type, stamp, loan_id),
    )
    step6_data = {
        "approved_rate": approved_rate,
        "origination_fee_pct": origination_fee_pct,
        "repayment_type": repayment_type,
        "contract_ref": contract_ref,
        "signed_date": signed_date,
        "borrower_accepted": True,
        "completed_by": actor_id,
        "completed_at": stamp,
    }
    _save_workflow_step(conn, loan_id, wf, stage_data, 6, step6_data)
    emit_event(
        conn,
        "STEP_6_OFFER_AGREEMENT_SIGNED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, **step6_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/7-collateral")
def lifecycle_step_7_collateral(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_7_collateral", actor_id=actor_id, action="step 7 collateral set-up", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 7)

    asset_type = str(payload.get("asset_type") or "Land Title / Hard Title").strip()
    valuation_amount = _round2(payload.get("valuation_amount") or float(loan["principal_amount"]) * 1.5, "valuation_amount")
    title_ref = str(payload.get("title_ref") or f"TITLE-{loan_id}").strip()
    lien_status = str(payload.get("lien_status") or "perfected").strip().lower()
    ltv_pct = round((float(loan["principal_amount"]) / valuation_amount) * 100.0, 2)

    webp_sha256 = payload.get("webp_sha256")
    if not webp_sha256 or not is_valid_sha256(webp_sha256):
        webp_sha256 = sha256_hex(f"{loan_id}:{title_ref}:{valuation_amount}".encode("utf-8"))
    size_bytes = int(payload.get("size_bytes") or 24576)
    if size_bytes > MAX_COLLATERAL_BYTES:
        raise HTTPException(status_code=422, detail="Collateral photo exceeds 500 KB limit")
    webp_uri = str(payload.get("webp_uri") or f"edge://collateral/{loan_id}.webp")

    stamp = now_iso()
    conn.execute(
        """
        INSERT INTO tbl_collateral_assets
            (loan_id, webp_uri, sha256_hash, size_bytes, verified, created_at)
        VALUES (?, ?, ?, ?, 1, ?)
        """,
        (loan_id, webp_uri, webp_sha256, size_bytes, stamp),
    )
    step7_data = {
        "asset_type": asset_type,
        "valuation_amount": valuation_amount,
        "ltv_pct": ltv_pct,
        "title_ref": title_ref,
        "lien_status": lien_status,
        "webp_uri": webp_uri,
        "webp_sha256": webp_sha256,
        "size_bytes": size_bytes,
        "completed_by": actor_id,
        "completed_at": stamp,
    }
    _save_workflow_step(conn, loan_id, wf, stage_data, 7, step7_data)
    emit_event(
        conn,
        "STEP_7_COLLATERAL_SETUP",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, **step7_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/8-account-booking")
def lifecycle_step_8_booking(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_8_booking", actor_id=actor_id, action="step 8 account booking", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 8)
    enforce_maker_checker(
        conn, wf["maker_id"], actor_id, loan_id=loan_id, actor_role=role, action="step_8_account_booking"
    )

    flexcube_account_no = str(
        payload.get("flexcube_account_no") or f"FC-{loan_id}"
    ).strip()
    gl_product_code = str(payload.get("gl_product_code") or "MFI-GL-101").strip()
    booking_branch = str(payload.get("booking_branch") or "001-HQ").strip()
    value_date = str(payload.get("value_date") or date.today().isoformat())
    stamp = now_iso()

    step8_data = {
        "flexcube_account_no": flexcube_account_no,
        "gl_product_code": gl_product_code,
        "booking_branch": booking_branch,
        "value_date": value_date,
        "booked_by": actor_id,
        "completed_at": stamp,
    }
    _save_workflow_step(conn, loan_id, wf, stage_data, 8, step8_data, checker_id=actor_id)
    emit_event(
        conn,
        "STEP_8_FLEXCUBE_BOOKED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, **step8_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/9-disbursement")
def lifecycle_step_9_disbursement(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_9_disbursement", actor_id=actor_id, action="step 9 disbursement", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 9)
    enforce_maker_checker(
        conn, wf["maker_id"], actor_id, loan_id=loan_id, actor_role=role, action="step_9_disbursement"
    )

    channel = str(payload.get("disbursement_channel") or "BANK_TRANSFER").strip()
    transfer_ref = str(payload.get("transfer_ref") or f"TXN-{loan_id}").strip()
    disbursement_date = str(payload.get("disbursement_date") or date.today().isoformat())
    repayment_type = str(payload.get("repayment_type") or loan["repayment_type"]).lower()
    if repayment_type not in ScheduleFactory.supported_types():
        raise HTTPException(status_code=422, detail=f"Unsupported schedule type: {repayment_type}")

    existing_sched = conn.execute(
        "SELECT COUNT(*) AS c FROM tbl_amortization_schedules WHERE loan_id = ?", (loan_id,)
    ).fetchone()["c"]
    if existing_sched == 0:
        schedule = ScheduleFactory.create(
            loan["principal_amount"],
            float(loan["annual_interest_rate"]),
            int(loan["term_months"]),
            repayment_type,
            disbursement_date,
        )
        for row in schedule["rows"]:
            installment_id = f"{loan_id}-INS-{row['installment_no']:03d}"
            conn.execute(
                """
                INSERT INTO tbl_amortization_schedules
                    (installment_id, loan_id, installment_no, due_date,
                     opening_balance, installment_amount, principal_component,
                     interest_component, balance_after, status, paid_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', 0)
                """,
                (
                    installment_id,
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

    stamp = now_iso()
    conn.execute(
        """
        UPDATE tbl_loans
        SET status = 'active', repayment_type = ?, disbursed_at = COALESCE(disbursed_at, ?), updated_at = ?
        WHERE loan_id = ?
        """,
        (repayment_type, stamp, stamp, loan_id),
    )
    step9_data = {
        "disbursement_channel": channel,
        "transfer_ref": transfer_ref,
        "disbursement_date": disbursement_date,
        "repayment_type": repayment_type,
        "disbursed_by": actor_id,
        "completed_at": stamp,
    }
    _save_workflow_step(conn, loan_id, wf, stage_data, 9, step9_data, checker_id=actor_id)
    emit_event(
        conn,
        "STEP_9_LOAN_DISBURSED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, **step9_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/10-repayment")
def lifecycle_step_10_repayment(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_10_repayment", actor_id=actor_id, action="step 10 repayment", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 10)
    action = str(payload.get("action") or "complete_step").strip().lower()
    stamp = now_iso()
    action_result: dict[str, Any] = {"action": action}

    if action == "capture":
        cap_payload = {
            "loan_id": loan_id,
            "installment_no": payload.get("installment_no"),
            "amount": payload.get("amount"),
            "channel": payload.get("channel") or "CASH_FIELD",
            "idempotency_key": payload.get("idempotency_key") or f"step10-{loan_id}-{stamp}",
        }
        action_result = _capture_repayment_core(
            conn, cap_payload, actor_id=actor_id, actor_role=role, source="lifecycle_step_10"
        )
    elif action == "pay_full":
        unpaid_rows = conn.execute(
            "SELECT * FROM tbl_amortization_schedules WHERE loan_id = ? AND status <> 'paid' ORDER BY installment_no",
            (loan_id,),
        ).fetchall()
        captured_count = 0
        for srow in unpaid_rows:
            rem_amt = round(float(srow["installment_amount"]) - float(srow["paid_amount"]), 2)
            if rem_amt > 0:
                _capture_repayment_core(
                    conn,
                    {
                        "loan_id": loan_id,
                        "installment_no": srow["installment_no"],
                        "amount": rem_amt,
                        "channel": payload.get("channel") or "BANK_TRANSFER",
                        "idempotency_key": f"payfull-{loan_id}-{srow['installment_no']}-{stamp}",
                    },
                    actor_id=actor_id,
                    actor_role=role,
                    source="lifecycle_pay_full",
                )
                captured_count += 1
        action_result = {"action": "pay_full", "captured_installments": captured_count}
    elif action == "simulate_overdue":
        first_unpaid = conn.execute(
            "SELECT schedule_id, installment_no FROM tbl_amortization_schedules WHERE loan_id = ? AND status <> 'paid' ORDER BY installment_no LIMIT 1",
            (loan_id,),
        ).fetchone()
        if first_unpaid is not None:
            conn.execute(
                "UPDATE tbl_amortization_schedules SET status = 'overdue' WHERE schedule_id = ?",
                (first_unpaid["schedule_id"],),
            )
            action_result = {"action": "simulate_overdue", "installment_no": first_unpaid["installment_no"]}

    step10_data = {
        "billing_cycle": str(payload.get("billing_cycle") or "Monthly EOD Batch"),
        "eod_posted": True,
        "last_action": action_result,
        "completed_by": actor_id,
        "completed_at": stamp,
    }
    advance = action in ("complete_step", "pay_full", "simulate_overdue")
    _save_workflow_step(
        conn,
        loan_id,
        wf,
        stage_data,
        10,
        step10_data,
        completed_step=max(int(wf["completed_step"]), 10) if advance else int(wf["completed_step"]),
        current_step=11 if advance else 10,
    )
    emit_event(
        conn,
        "STEP_10_REPAYMENT_RECORDED",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, **step10_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/11-monitoring-npl")
def lifecycle_step_11_monitoring(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_11_monitoring", actor_id=actor_id, action="step 11 monitoring & npl", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 11)

    try:
        days_past_due = max(0, int(payload.get("days_past_due", 0)))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="days_past_due must be an integer")
    aging_bucket, auto_prov = _aging_and_provisioning(days_past_due)
    classification = str(payload.get("classification") or ("LOSS_NPL" if days_past_due >= 90 else "PERFORMING")).upper()
    provisioning_pct = float(payload.get("provisioning_pct", auto_prov))

    sched_stats = conn.execute(
        """
        SELECT COALESCE(SUM(principal_component), 0) AS rem_principal
        FROM tbl_amortization_schedules
        WHERE loan_id = ? AND status <> 'paid'
        """,
        (loan_id,),
    ).fetchone()
    outstanding_principal = round(float(sched_stats["rem_principal"]), 2)
    provision_amount = round(outstanding_principal * (provisioning_pct / 100.0), 2)

    stamp = now_iso()
    if classification in ("SUBSTANDARD", "DOUBTFUL", "LOSS_NPL") or days_past_due >= 90:
        conn.execute(
            "UPDATE tbl_loans SET status = 'defaulted', updated_at = ? WHERE loan_id = ?",
            (stamp, loan_id),
        )

    step11_data = {
        "days_past_due": days_past_due,
        "aging_bucket": aging_bucket,
        "classification": classification,
        "provisioning_pct": provisioning_pct,
        "outstanding_principal": outstanding_principal,
        "provision_amount": provision_amount,
        "notes": str(payload.get("notes") or "").strip(),
        "completed_by": actor_id,
        "completed_at": stamp,
    }
    _save_workflow_step(conn, loan_id, wf, stage_data, 11, step11_data, checker_id=actor_id)
    emit_event(
        conn,
        "STEP_11_MONITORING_NPL",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, **step11_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


@app.post("/api/v1/mfi/lifecycle/loans/{loan_id}/step/12-close-recover")
def lifecycle_step_12_close_recover(
    loan_id: str,
    request: Request,
    payload: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db_conn),
):
    actor_id, role = _resolve_actor(request, payload)
    require_permission(
        conn, role, "step_12_close_recover", actor_id=actor_id, action="step 12 close or recover", entity_type="loan", entity_id=loan_id
    )
    loan, wf, stage_data = _require_step_gate(conn, loan_id, 12)
    enforce_maker_checker(
        conn, wf["maker_id"], actor_id, loan_id=loan_id, actor_role=role, action="step_12_close_or_recover"
    )

    resolution = str(payload.get("resolution") or "close_release").strip().lower()
    if resolution not in ("close_release", "recover_enforce"):
        raise HTTPException(status_code=400, detail="resolution must be close_release or recover_enforce")

    stamp = now_iso()
    if resolution == "close_release":
        conn.execute(
            "UPDATE tbl_loans SET status = 'closed', closed_at = COALESCE(closed_at, ?), updated_at = ? WHERE loan_id = ?",
            (stamp, stamp, loan_id),
        )
        outcome = "closed_released"
        event_type = "STEP_12_LOAN_CLOSED_RELEASED"
    else:
        conn.execute(
            "UPDATE tbl_loans SET status = 'defaulted', closed_at = COALESCE(closed_at, ?), updated_at = ? WHERE loan_id = ?",
            (stamp, stamp, loan_id),
        )
        outcome = "recovered_enforced"
        event_type = "STEP_12_LOAN_RECOVERED_ENFORCED"

    step12_data = {
        "resolution": resolution,
        "lien_release_ref": str(payload.get("lien_release_ref") or f"REL-{loan_id}").strip(),
        "recovery_amount": float(payload.get("recovery_amount") or 0.0),
        "notes": str(payload.get("notes") or "").strip(),
        "completed_by": actor_id,
        "completed_at": stamp,
    }
    _save_workflow_step(
        conn,
        loan_id,
        wf,
        stage_data,
        12,
        step12_data,
        checker_id=actor_id,
        outcome=outcome,
        completed_step=12,
        current_step=12,
    )
    emit_event(
        conn,
        event_type,
        entity_type="loan",
        entity_id=loan_id,
        actor_id=actor_id,
        actor_role=role,
        payload={"loan_id": loan_id, "outcome": outcome, **step12_data},
    )
    conn.commit()
    return _load_lifecycle_loan(conn, loan_id)


# ---------------------------------------------------------------------------
# Static frontend mount (only when prototype/frontend exists)
# ---------------------------------------------------------------------------

if os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

ensure_database()



"""RBAC matrix, integrity hashing, signature verification, and Maker-Checker SoD."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
from typing import Any

from fastapi import HTTPException

RBAC_MATRIX: dict[str, set[str]] = {
    "rural_borrower": {
        "read_borrowers", "read_strategies", "read_loans", "view_dashboard",
    },
    "field_credit_officer": {
        "sync_events", "read_borrowers", "manage_groups", "read_strategies",
        "score_loan", "approve_maker", "capture_repayment", "read_loans",
        "view_dashboard",
    },
    "branch_underwriter": {
        "sync_events", "read_borrowers", "manage_groups", "read_strategies",
        "score_loan", "approve_maker", "approve_checker", "read_loans",
        "view_dashboard",
    },
    "risk_credit_committee": {
        "read_borrowers", "read_strategies", "publish_strategy", "score_loan",
        "approve_checker", "read_loans", "export_audit", "verify_audit",
        "read_audit", "view_dashboard", "simulate_tamper", "reset_demo",
    },
    "finance_treasury": {
        "read_borrowers", "read_strategies", "disburse", "capture_repayment",
        "reconcile", "read_loans", "export_audit", "verify_audit", "read_audit",
        "view_dashboard",
    },
    "central_bank_auditor": {
        "read_borrowers", "read_strategies", "read_loans", "export_audit",
        "verify_audit", "read_audit", "view_dashboard", "simulate_tamper",
        "reset_demo",
    },
    "maker": {
        "lifecycle_read", "step_1_origination", "step_2_kyc", "step_4_appraisal",
        "step_6_offer", "step_7_collateral", "step_10_repayment",
        "read_borrowers", "read_strategies", "read_loans", "view_dashboard",
        "verify_audit", "export_audit", "reset_demo",
        "sync_events", "manage_groups", "score_loan", "capture_repayment", "reconcile",
    },
    "checker": {
        "lifecycle_read", "step_3_bureau_aml", "step_5_approval", "step_8_booking",
        "step_9_disbursement", "step_11_monitoring", "step_12_close_recover",
        "read_borrowers", "read_strategies", "publish_strategy", "read_loans",
        "view_dashboard", "approve_checker", "disburse",
        "verify_audit", "export_audit", "simulate_tamper", "reset_demo",
    },
    # Local prototype operator used only when no explicit role header is supplied.
    "demo_operator": {
        "lifecycle_read", "step_1_origination", "step_2_kyc", "step_3_bureau_aml",
        "step_4_appraisal", "step_5_approval", "step_6_offer", "step_7_collateral",
        "step_8_booking", "step_9_disbursement", "step_10_repayment",
        "step_11_monitoring", "step_12_close_recover",
        "sync_events", "read_borrowers", "manage_groups", "read_strategies",
        "publish_strategy", "score_loan", "approve_maker", "approve_checker",
        "disburse", "capture_repayment", "reconcile", "read_loans",
        "export_audit", "verify_audit", "read_audit", "view_dashboard",
        "simulate_tamper", "reset_demo",
    },
}

_ROLE_ALIASES = {
    "maker": "maker",
    "usr_maker_01": "maker",
    "checker": "checker",
    "usr_checker_02": "checker",
    "borrower": "rural_borrower",
    "rural_borrower": "rural_borrower",
    "client": "rural_borrower",
    "field_credit_officer": "field_credit_officer",
    "field_officer": "field_credit_officer",
    "fco": "field_credit_officer",
    "branch_underwriter": "branch_underwriter",
    "underwriter": "branch_underwriter",
    "risk_credit_committee": "risk_credit_committee",
    "risk_and_credit_committee": "risk_credit_committee",
    "risk_committee": "risk_credit_committee",
    "committee": "risk_credit_committee",
    "finance_treasury": "finance_treasury",
    "finance": "finance_treasury",
    "treasury": "finance_treasury",
    "central_bank_auditor": "central_bank_auditor",
    "central_bank": "central_bank_auditor",
    "auditor": "central_bank_auditor",
    "regulator": "central_bank_auditor",
    "demo_operator": "demo_operator",
    "demo": "demo_operator",
    "operator": "demo_operator",
    "admin": "demo_operator",
}

MAX_COLLATERAL_BYTES = 500 * 1024
DEFAULT_SIGNING_SECRET = "mfi-demo-signing-secret-v1"


def normalize_role(role: str | None) -> str:
    if not role:
        return "demo_operator"
    raw = str(role).strip().lower().replace("&", "and")
    normalized = "_".join(part for part in raw.replace("-", " ").replace("/", " ").split() if part)
    return _ROLE_ALIASES.get(normalized, normalized)


def role_permissions(role: str | None) -> set[str]:
    return set(RBAC_MATRIX.get(normalize_role(role), set()))


def has_permission(role: str | None, permission: str) -> bool:
    return permission in role_permissions(role)


def require_permission(
    conn: sqlite3.Connection,
    role: str | None,
    permission: str,
    *,
    actor_id: str = "anonymous",
    action: str = "",
    entity_type: str | None = None,
    entity_id: str | None = None,
) -> None:
    """Enforce RBAC and persist a security audit entry on denial."""
    normalized = normalize_role(role)
    if has_permission(normalized, permission):
        return
    from .audit import append_audit

    append_audit(
        conn,
        event_type="SECURITY_RBAC_DENIED",
        entity_type=entity_type,
        entity_id=entity_id,
        actor_id=actor_id or "anonymous",
        actor_role=normalized,
        payload={
            "required_permission": permission,
            "action": action,
            "role_known": normalized in RBAC_MATRIX,
        },
    )
    conn.commit()
    raise HTTPException(
        status_code=403,
        detail=(
            f"Forbidden: role '{normalized}' lacks permission '{permission}'"
            + (f" for {action}" if action else "")
        ),
    )


# ---------------------------------------------------------------------------
# SHA-256 integrity helpers
# ---------------------------------------------------------------------------

def sha256_hex(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def is_valid_sha256(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 64:
        return False
    try:
        int(value, 16)
        return True
    except ValueError:
        return False


def verify_sha256(data: bytes | str, expected_hex: str) -> bool:
    if not is_valid_sha256(expected_hex):
        return False
    return hmac.compare_digest(sha256_hex(data), expected_hex.lower())


def verify_photo_integrity(
    data: bytes,
    expected_sha256: str,
    *,
    declared_size: int | None = None,
) -> tuple[bool, str | None]:
    if not is_valid_sha256(expected_sha256):
        return False, "invalid_sha256_format"
    actual_size = len(data)
    if declared_size is not None and int(declared_size) != actual_size:
        return False, "declared_size_mismatch"
    if actual_size > MAX_COLLATERAL_BYTES:
        return False, "collateral_exceeds_500kb"
    if not verify_sha256(data, expected_sha256):
        return False, "sha256_mismatch"
    return True, None


# ---------------------------------------------------------------------------
# Signature verification (Ed25519 and HMAC-SHA256)
# ---------------------------------------------------------------------------

def canonical_signing_bytes(payload: Any) -> bytes:
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    ).encode("utf-8")


def get_signing_secret(secret: str | None = None) -> str:
    return secret or os.environ.get("MFI_SIGNING_SECRET") or DEFAULT_SIGNING_SECRET


def sign_hmac(payload: Any, *, secret: str | None = None) -> str:
    digest = hmac.new(
        get_signing_secret(secret).encode("utf-8"),
        canonical_signing_bytes(payload),
        hashlib.sha256,
    ).hexdigest()
    return f"hmac-sha256:{digest}"


def verify_hmac(payload: Any, signature: str, *, secret: str | None = None) -> bool:
    if not signature:
        return False
    sig = signature.strip()
    for prefix in ("hmac-sha256:", "hmac:"):
        if sig.lower().startswith(prefix):
            sig = sig[len(prefix):]
            break
    expected = hmac.new(
        get_signing_secret(secret).encode("utf-8"),
        canonical_signing_bytes(payload),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(sig.lower(), expected)


def verify_ed25519(
    public_key_hex: str | None, message: bytes, signature_hex: str
) -> bool:
    """Verify an Ed25519 signature when cryptography is available."""
    if not public_key_hex:
        return False
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        public_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex))
        public_key.verify(bytes.fromhex(signature_hex), message)
        return True
    except (ImportError, ValueError, InvalidSignature):
        return False
    except Exception:
        return False


def verify_signature(
    payload: Any,
    signature: str | None,
    *,
    secret: str | None = None,
    public_key_hex: str | None = None,
) -> bool:
    """Verify either an Ed25519 or HMAC-SHA256 signature over canonical payload."""
    if not signature:
        return False
    sig = signature.strip()
    if sig.lower().startswith("ed25519:"):
        return verify_ed25519(
            public_key_hex, canonical_signing_bytes(payload), sig.split(":", 1)[1]
        )
    return verify_hmac(payload, sig, secret=secret)


def sign_approval_event(
    loan_id: str, maker_id: str, checker_id: str, decision: str
) -> str:
    return sign_hmac(
        {
            "type": "loan_approval",
            "loan_id": loan_id,
            "maker_id": maker_id,
            "checker_id": checker_id,
            "decision": decision,
        }
    )


def repayment_signature_payload(
    loan_id: str,
    amount: Any,
    installment_id: str | None,
    idempotency_key: str,
    capture_timestamp: str,
) -> dict[str, Any]:
    return {
        "type": "repayment_receipt",
        "loan_id": loan_id,
        "amount": amount,
        "installment_id": installment_id,
        "idempotency_key": idempotency_key,
        "capture_timestamp": capture_timestamp,
    }


# ---------------------------------------------------------------------------
# Maker-Checker Segregation of Duties
# ---------------------------------------------------------------------------

def is_sod_valid(maker_id: str | None, checker_id: str | None) -> bool:
    if not maker_id or not checker_id:
        return False
    return str(maker_id).strip() != "" and str(maker_id).strip() != str(checker_id).strip()


def enforce_maker_checker(
    conn: sqlite3.Connection,
    maker_id: str | None,
    checker_id: str | None,
    *,
    loan_id: str | None = None,
    actor_role: str | None = None,
    action: str = "loan_approval",
) -> None:
    """Enforce maker_id != checker_id; violation logs a committed security event and 403."""
    if is_sod_valid(maker_id, checker_id):
        return
    from .audit import append_audit

    append_audit(
        conn,
        event_type="SECURITY_SOD_VIOLATION",
        entity_type="loan",
        entity_id=loan_id,
        actor_id=str(checker_id or maker_id or "unknown"),
        actor_role=normalize_role(actor_role),
        payload={
            "action": action,
            "maker_id": maker_id,
            "checker_id": checker_id,
            "reason": (
                "missing maker or checker identity"
                if not maker_id or not checker_id
                else "maker_id equals checker_id"
            ),
        },
    )
    conn.commit()
    raise HTTPException(
        status_code=403,
        detail="Forbidden (SoD): maker_id must differ from checker_id",
    )

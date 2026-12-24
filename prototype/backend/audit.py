"""GoF Observer Pattern hash-chained audit trail, verification, and export."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

from . import db

GENESIS_HASH = "0" * 64


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def canonical_payload(payload: Any) -> str:
    if payload is None:
        payload = {}
    elif not isinstance(payload, (dict, list, tuple)):
        payload = {"value": payload}
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    )


def compute_event_hash(prev_hash: str, created_at: str, payload_json: str) -> str:
    return hashlib.sha256(
        (prev_hash + created_at + payload_json).encode("utf-8")
    ).hexdigest()


def append_audit(
    conn: sqlite3.Connection,
    event_type: str | None = None,
    *,
    entity_type: str | None = None,
    entity_id: str | None = None,
    actor_id: str = "system",
    actor_role: str = "system",
    payload: Any = None,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Append one hash-chained audit row (caller controls transaction commit)."""
    if not event_type:
        raise ValueError("event_type is required")
    last = conn.execute(
        "SELECT event_hash FROM tbl_audit_logs ORDER BY audit_id DESC LIMIT 1"
    ).fetchone()
    prev_hash = last["event_hash"] if last else GENESIS_HASH
    stamp = created_at or now_iso()
    payload_json = canonical_payload(payload)
    event_hash = compute_event_hash(prev_hash, stamp, payload_json)
    cursor = conn.execute(
        """
        INSERT INTO tbl_audit_logs
            (event_type, entity_type, entity_id, actor_id, actor_role,
             payload, prev_hash, event_hash, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            event_type,
            entity_type,
            entity_id,
            str(actor_id),
            str(actor_role),
            payload_json,
            prev_hash,
            event_hash,
            stamp,
        ),
    )
    return {
        "audit_id": cursor.lastrowid,
        "event_type": event_type,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "actor_id": str(actor_id),
        "actor_role": str(actor_role),
        "payload": payload_json,
        "prev_hash": prev_hash,
        "event_hash": event_hash,
        "created_at": stamp,
    }


class Observer(ABC):
    """GoF Observer interface."""

    @abstractmethod
    def update(self, event: dict[str, Any]) -> Any:
        raise NotImplementedError


class AuditObserver(Observer):
    """Concrete observer that persists every ledger write event to tbl_audit_logs."""

    def __init__(self, conn: sqlite3.Connection | None = None):
        self.conn = conn

    def update(self, event: dict[str, Any]) -> dict[str, Any]:
        if self.conn is not None:
            return append_audit(
                self.conn,
                event_type=event["event_type"],
                entity_type=event.get("entity_type"),
                entity_id=event.get("entity_id"),
                actor_id=event.get("actor_id", "system"),
                actor_role=event.get("actor_role", "system"),
                payload=event.get("payload"),
                created_at=event.get("created_at"),
            )
        conn = db.get_connection()
        try:
            row = append_audit(
                conn,
                event_type=event["event_type"],
                entity_type=event.get("entity_type"),
                entity_id=event.get("entity_id"),
                actor_id=event.get("actor_id", "system"),
                actor_role=event.get("actor_role", "system"),
                payload=event.get("payload"),
                created_at=event.get("created_at"),
            )
            conn.commit()
            return row
        finally:
            conn.close()


class LedgerSubject:
    """GoF Subject notifying attached observers on every write event."""

    def __init__(self) -> None:
        self._observers: list[Observer] = []
        self.last_event: dict[str, Any] | None = None

    def attach(self, observer: Observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: Observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: dict[str, Any]) -> list[Any]:
        results = [observer.update(event) for observer in self._observers]
        self.last_event = results[-1] if results else None
        return results


def emit_event(
    conn: sqlite3.Connection,
    event_type: str,
    *,
    entity_type: str | None = None,
    entity_id: str | None = None,
    actor_id: str = "system",
    actor_role: str = "system",
    payload: Any = None,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Publish a write event through LedgerSubject to AuditObserver."""
    subject = LedgerSubject()
    observer = AuditObserver(conn)
    subject.attach(observer)
    results = subject.notify(
        {
            "event_type": event_type,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "actor_id": actor_id,
            "actor_role": actor_role,
            "payload": payload,
            "created_at": created_at,
        }
    )
    return results[0]


# ---------------------------------------------------------------------------
# Query, verification, export
# ---------------------------------------------------------------------------

def _row_to_audit(row: sqlite3.Row, *, parse_payload: bool = True) -> dict[str, Any]:
    item = {
        "audit_id": row["audit_id"],
        "event_type": row["event_type"],
        "entity_type": row["entity_type"],
        "entity_id": row["entity_id"],
        "actor_id": row["actor_id"],
        "actor_role": row["actor_role"],
        "payload_json": row["payload"],
        "prev_hash": row["prev_hash"],
        "event_hash": row["event_hash"],
        "created_at": row["created_at"],
    }
    if parse_payload:
        try:
            item["payload"] = json.loads(row["payload"])
        except (TypeError, ValueError):
            item["payload"] = row["payload"]
    return item


def list_audit_logs(
    conn: sqlite3.Connection, *, parse_payload: bool = True
) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM tbl_audit_logs ORDER BY audit_id ASC").fetchall()
    return [_row_to_audit(row, parse_payload=parse_payload) for row in rows]


def verify_chain(conn: sqlite3.Connection | None = None) -> dict[str, Any]:
    """Verify prev_hash linkage, event_hash recomputation, and row continuity."""
    own_conn = conn is None
    if conn is None:
        conn = db.get_connection()
    try:
        rows = conn.execute(
            "SELECT audit_id, payload, prev_hash, event_hash, created_at "
            "FROM tbl_audit_logs ORDER BY audit_id ASC"
        ).fetchall()
        expected_prev = GENESIS_HASH
        expected_id = 1
        for row in rows:
            if row["audit_id"] != expected_id:
                return {
                    "valid": False,
                    "total_rows": len(rows),
                    "head_hash": expected_prev,
                    "genesis_hash": GENESIS_HASH,
                    "broken_at": row["audit_id"],
                    "reason": (
                        f"audit row sequence gap: expected audit_id {expected_id}, "
                        f"found {row['audit_id']}"
                    ),
                    "checked_at": now_iso(),
                }
            if row["prev_hash"] != expected_prev:
                return {
                    "valid": False,
                    "total_rows": len(rows),
                    "head_hash": expected_prev,
                    "genesis_hash": GENESIS_HASH,
                    "broken_at": row["audit_id"],
                    "reason": (
                        f"prev_hash mismatch at audit_id {row['audit_id']}: "
                        "chain link broken"
                    ),
                    "checked_at": now_iso(),
                }
            recomputed = compute_event_hash(
                row["prev_hash"], row["created_at"], row["payload"]
            )
            if recomputed != row["event_hash"]:
                return {
                    "valid": False,
                    "total_rows": len(rows),
                    "head_hash": expected_prev,
                    "genesis_hash": GENESIS_HASH,
                    "broken_at": row["audit_id"],
                    "reason": (
                        f"event_hash mismatch at audit_id {row['audit_id']}: "
                        "row payload, timestamp, or hash was altered"
                    ),
                    "checked_at": now_iso(),
                }
            expected_prev = row["event_hash"]
            expected_id += 1

        seq_row = conn.execute(
            "SELECT seq FROM sqlite_sequence WHERE name = 'tbl_audit_logs'"
        ).fetchone()
        if seq_row is not None and int(seq_row["seq"]) > len(rows):
            return {
                "valid": False,
                "total_rows": len(rows),
                "head_hash": expected_prev,
                "genesis_hash": GENESIS_HASH,
                "broken_at": len(rows) + 1,
                "reason": "missing audit rows detected: row count is below sequence high-water mark",
                "checked_at": now_iso(),
            }
        return {
            "valid": True,
            "total_rows": len(rows),
            "head_hash": expected_prev,
            "genesis_hash": GENESIS_HASH,
            "broken_at": None,
            "reason": None,
            "checked_at": now_iso(),
        }
    finally:
        if own_conn:
            conn.close()


def build_export_bundle(conn: sqlite3.Connection) -> dict[str, Any]:
    logs = list_audit_logs(conn, parse_payload=True)
    verification = verify_chain(conn)
    return {
        "exported_at": now_iso(),
        "standard": "MFI-HASH-CHAIN-SHA256-V1",
        "hash_formula": "SHA-256(prev_hash || created_at || payload)",
        "genesis_hash": GENESIS_HASH,
        "record_count": len(logs),
        "verification": verification,
        "head_hash": verification["head_hash"],
        "logs": logs,
    }


def export_json(conn: sqlite3.Connection) -> str:
    return json.dumps(build_export_bundle(conn), indent=2, ensure_ascii=False)


def export_csv(conn: sqlite3.Connection) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "audit_id", "event_type", "entity_type", "entity_id", "actor_id",
            "actor_role", "payload", "prev_hash", "event_hash", "created_at",
        ]
    )
    for row in conn.execute("SELECT * FROM tbl_audit_logs ORDER BY audit_id ASC"):
        writer.writerow(
            [
                row["audit_id"], row["event_type"], row["entity_type"],
                row["entity_id"], row["actor_id"], row["actor_role"],
                row["payload"], row["prev_hash"], row["event_hash"],
                row["created_at"],
            ]
        )
    return buffer.getvalue()


def export_audit(conn: sqlite3.Connection, fmt: str = "json") -> str:
    """Export audit logs as JSON or CSV text."""
    if str(fmt).lower() == "csv":
        return export_csv(conn)
    if str(fmt).lower() == "json":
        return export_json(conn)
    raise ValueError("format must be 'json' or 'csv'")


# ---------------------------------------------------------------------------
# Demo helpers
# ---------------------------------------------------------------------------

def simulate_tamper(conn: sqlite3.Connection | None = None) -> dict[str, Any]:
    """Alter an existing audit row's payload without refreshing its event_hash."""
    own_conn = conn is None
    if conn is None:
        conn = db.get_connection()
    try:
        row = conn.execute(
            "SELECT audit_id, payload, event_hash FROM tbl_audit_logs "
            "ORDER BY audit_id DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return {
                "tampered": False,
                "detail": "audit ledger is empty",
                "verification": verify_chain(conn),
            }
        original_payload = row["payload"]
        try:
            parsed = json.loads(original_payload)
            if isinstance(parsed, dict):
                parsed["_tampered"] = "simulated_unauthorized_edit"
            else:
                parsed = {"original": parsed, "_tampered": "simulated_unauthorized_edit"}
        except (TypeError, ValueError):
            parsed = {"original": original_payload, "_tampered": "simulated_unauthorized_edit"}
        tampered_payload = canonical_payload(parsed)
        conn.execute(
            "UPDATE tbl_audit_logs SET payload = ? WHERE audit_id = ?",
            (tampered_payload, row["audit_id"]),
        )
        conn.commit()
        verification = verify_chain(conn)
        return {
            "tampered": True,
            "audit_id": row["audit_id"],
            "original_payload": original_payload,
            "tampered_payload": tampered_payload,
            "stored_event_hash": row["event_hash"],
            "note": "Audit row payload was altered in place; event_hash was not recomputed.",
            "verification": verification,
        }
    finally:
        if own_conn:
            conn.close()


def reset_demo(db_path: str | None = None) -> dict[str, Any]:
    """Reset the SQLite database and reseed the realistic Cambodian demo dataset."""
    from .seed import seed_database

    return seed_database(reset=True, db_path=db_path)

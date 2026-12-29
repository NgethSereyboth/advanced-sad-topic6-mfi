"""SQLite connection management and schema lifecycle helpers for the MFI engine."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

BACKEND_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BACKEND_DIR / "mfi_demo.db"
SCHEMA_PATH = BACKEND_DIR / "schema.sql"

DROP_ORDER = (
    "tbl_audit_logs",
    "tbl_sync_idempotency",
    "tbl_loan_workflow",
    "tbl_repayments",
    "tbl_recon_batches",
    "tbl_amortization_schedules",
    "tbl_approval_logs",
    "tbl_credit_scores",
    "tbl_collateral_assets",
    "tbl_loans",
    "tbl_loan_strategies",
    "tbl_group_guarantees",
    "tbl_borrowers",
    "tbl_groups",
)


def get_db_path(db_path: str | os.PathLike[str] | None = None) -> Path:
    """Resolve the active database path, honouring MFI_DB_PATH at call time."""
    if db_path is not None:
        return Path(db_path).expanduser().resolve()
    env_path = os.environ.get("MFI_DB_PATH")
    if env_path:
        return Path(env_path).expanduser().resolve()
    return DEFAULT_DB_PATH


def get_connection(db_path: str | os.PathLike[str] | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys and a busy timeout enabled."""
    path = get_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    return conn


def init_db(db_path: str | os.PathLike[str] | None = None) -> Path:
    """Create all tables from schema.sql if they do not exist."""
    path = get_db_path(db_path)
    conn = get_connection(path)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()
    return path


def reset_db(db_path: str | os.PathLike[str] | None = None) -> Path:
    """Drop every domain table and recreate an empty schema."""
    path = get_db_path(db_path)
    conn = get_connection(path)
    try:
        conn.execute("PRAGMA foreign_keys = OFF;")
        for table in DROP_ORDER:
            conn.execute(f"DROP TABLE IF EXISTS {table};")
        conn.commit()
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.commit()
    finally:
        conn.close()
    return path


@contextmanager
def db_session(db_path: str | os.PathLike[str] | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a connection, committing on success and rolling back on error."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table_name,)
    ).fetchone()
    return row is not None

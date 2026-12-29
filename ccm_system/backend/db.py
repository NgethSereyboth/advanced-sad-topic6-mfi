"""SQLite connection and initialization helpers."""
from __future__ import annotations
import os, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path

def get_db_path() -> Path:
    return Path(os.environ.get('CCM_DB_PATH', Path(__file__).with_name('ccm_dlms.db')))

class _ClosingConn(sqlite3.Connection):
    def __exit__(self, exc_type, exc, tb):
        try:
            return super().__exit__(exc_type, exc, tb)
        finally:
            self.close()

def get_conn() -> sqlite3.Connection:
    path = get_db_path(); path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30, check_same_thread=False, factory=_ClosingConn)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON'); conn.execute('PRAGMA busy_timeout=30000'); conn.execute('PRAGMA journal_mode=WAL')
    return conn

def init_db(reset: bool = False) -> None:
    conn = get_conn()
    try:
        if reset:
            conn.execute('PRAGMA foreign_keys=OFF')
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'tbl_%'").fetchall(): conn.execute(f'DROP TABLE IF EXISTS {row[0]}')
            conn.execute('PRAGMA foreign_keys=ON')
        conn.executescript(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')); conn.commit()
    finally: conn.close()

def new_id(prefix: str) -> str: return f'{prefix}-{uuid.uuid4().hex[:12].upper()}'
def utc_now() -> str: return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

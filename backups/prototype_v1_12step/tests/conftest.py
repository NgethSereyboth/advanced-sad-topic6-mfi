"""Shared pytest fixtures for isolated MFI end-to-end tests.

Each test gets a fresh temporary SQLite database via the ``MFI_DB_PATH``
environment variable; the FastAPI lifespan seeds that database and the
``TestClient`` drives the real application routes.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# FastAPI 0.103 / Starlette 0.27 TestClient passes ``app=`` to httpx.Client,
# which httpx 0.28 no longer accepts. Strip it for this environment only.
import httpx

if int(httpx.__version__.split(".")[1]) >= 28:
    _httpx_client_init = httpx.Client.__init__

    def _compat_client_init(self, *args, **kwargs):
        kwargs.pop("app", None)
        return _httpx_client_init(self, *args, **kwargs)

    httpx.Client.__init__ = _compat_client_init

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


@pytest.fixture()
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "mfi_e2e.db"
    monkeypatch.setenv("MFI_DB_PATH", str(path))
    return path


@pytest.fixture()
def client(db_path: Path, monkeypatch: pytest.MonkeyPatch):
    import sqlite3

    from prototype.backend import db as backend_db
    from prototype.backend.app import app

    # FastAPI 0.103 runs sync dependency teardown in a threadpool worker that
    # can differ from the worker that opened the connection. SQLite's default
    # check_same_thread=True then rejects conn.close() under concurrency.
    # Mirror db.get_connection() with cross-thread close enabled.
    def thread_tolerant_connection(conn_path=None) -> sqlite3.Connection:
        path = backend_db.get_db_path(conn_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 30000;")
        return conn

    monkeypatch.setattr(backend_db, "get_connection", thread_tolerant_connection)

    with TestClient(app) as test_client:
        yield test_client

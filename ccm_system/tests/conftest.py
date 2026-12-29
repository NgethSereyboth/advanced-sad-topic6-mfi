import os
import httpx
import pytest

if int(httpx.__version__.split(".")[1]) >= 28:
    _httpx_client_init = httpx.Client.__init__

    def _compat_client_init(self, *args, **kwargs):
        kwargs.pop("app", None)
        return _httpx_client_init(self, *args, **kwargs)

    httpx.Client.__init__ = _compat_client_init

from fastapi.testclient import TestClient

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('CCM_DB_PATH',str(tmp_path/'ccm_test.db'))
    from ccm_system.backend.db import init_db
    init_db(reset=True)
    from ccm_system.backend.seed import seed_database
    seed_database(reset=True)
    from ccm_system.backend.app import app
    with TestClient(app) as c: yield c

@pytest.fixture
def auth(client):
    r=client.post('/api/v1/ccm/auth/login',json={'username':'fco.sokha','password':'ccm2026'})
    assert r.status_code==200
    return {'Authorization':'Bearer '+r.json()['token']}

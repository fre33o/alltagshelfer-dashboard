"""Shared test setup: a config with two fake people, a temp data dir and a logged-in client."""
from __future__ import annotations

import os

os.environ["ALLTAGSHELFER_NO_AUTOAPP"] = "1"
os.environ.setdefault("SESSION_SECRET", "test-secret-" + "x" * 40)
os.environ["COOKIE_SECURE"] = "false"
os.environ["AI_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from app.core.auth import hash_password
from app.core.config import Config

PW = "test-password"
_HASH = hash_password(PW, n=2**10)  # fast hash for tests


def make_config(modules: dict | None = None) -> Config:
    return Config.model_validate({
        "household": {"name": "Test", "language": "de", "timezone": "Europe/Berlin"},
        "people": [
            {"id": "alex", "name": "Alex", "role": "admin", "password_hash": _HASH},
            {"id": "sam", "name": "Sam", "role": "member", "password_hash": _HASH,
             "modules": ["shopping", "notes"], "language": "en"},
        ],
        "modules": modules if modules is not None else {"notes": {}, "shopping": {}, "briefing": {}},
    })


@pytest.fixture
def app_factory(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    from app.main import create_app

    def make(modules: dict | None = None):
        return create_app(make_config(modules))

    return make


def login(client: TestClient, user: str = "alex") -> TestClient:
    r = client.post("/api/auth/login", json={"user": user, "password": PW})
    assert r.status_code == 200, r.text
    return client


@pytest.fixture
def client(app_factory):
    with TestClient(app_factory()) as c:
        yield login(c)

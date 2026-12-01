import pytest
from fastapi.testclient import TestClient

from app.core.auth import hash_password, verify_password
from app.core.config import Config
from tests.conftest import PW, login, make_config


def test_password_hash_roundtrip():
    h = hash_password("geheim123", n=2**10)
    assert verify_password("geheim123", h)
    assert not verify_password("falsch", h)
    assert not verify_password("x", "nonsense")


def test_config_needs_admin():
    with pytest.raises(ValueError):
        Config.model_validate({"people": [{"id": "a", "name": "A", "password_hash": "x"}]})


def test_login_and_me(app_factory):
    with TestClient(app_factory()) as c:
        assert c.get("/api/me").status_code == 401
        assert c.post("/api/auth/login", json={"user": "alex", "password": "wrong"}).status_code == 401
        login(c)
        me = c.get("/api/me").json()
        assert me["name"] == "Alex" and me["role"] == "admin"
        assert me["modules"] == ["shopping", "notes", "briefing"]
        assert me["ai"] is False


def test_member_sees_only_allowed_modules(app_factory):
    with TestClient(app_factory()) as c:
        login(c, "sam")
        me = c.get("/api/me").json()
        assert me["modules"] == ["shopping", "notes"]
        assert me["language"] == "en"
        assert c.get("/api/briefing").status_code == 403


def test_login_rate_limit(app_factory):
    with TestClient(app_factory()) as c:
        for _ in range(5):
            c.post("/api/auth/login", json={"user": "alex", "password": "wrong"})
        r = c.post("/api/auth/login", json={"user": "alex", "password": PW})
        assert r.status_code == 429


def test_unknown_module_fails(app_factory):
    with pytest.raises(RuntimeError):
        app_factory({"does_not_exist": {}})


def test_disabled_module_not_loaded(app_factory):
    with TestClient(app_factory({"notes": {"enabled": False}, "shopping": {}})) as c:
        login(c)
        assert c.get("/api/me").json()["modules"] == ["shopping"]
        assert c.get("/api/notes").status_code == 404


def test_template_module_works(app_factory, monkeypatch):
    # the template is a real module; load it under its folder name
    with TestClient(app_factory({"_template": {"start": 5}})) as c:
        login(c)
        assert c.get("/api/example").json() == {"value": 5}
        assert c.post("/api/example").json() == {"value": 6}


def test_language_switch(client):
    assert client.put("/api/me/language", json={"language": "en"}).status_code == 200
    assert client.get("/api/me").json()["language"] == "en"
    assert client.put("/api/me/language", json={"language": "fr"}).status_code == 422

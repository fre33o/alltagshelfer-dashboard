"""Integration test against a real Radicale server (skipped if radicale is not installed)."""
from __future__ import annotations

import socket
import subprocess
import sys
import time

import pytest
from fastapi.testclient import TestClient

from tests.conftest import login

pytest.importorskip("radicale")


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


@pytest.fixture
def radicale(tmp_path, monkeypatch):
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "radicale", "--server-hosts", f"127.0.0.1:{port}",
         "--storage-filesystem-folder", str(tmp_path / "radicale"), "--auth-type", "none"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    monkeypatch.setenv("CALDAV_USER", "household")
    monkeypatch.setenv("CALDAV_PASSWORD", "unused")
    yield f"http://127.0.0.1:{port}/household/"
    proc.terminate()
    proc.wait(timeout=5)


def test_calendar_crud_and_reminder(app_factory, radicale):
    mods = {"calendar": {"url": radicale, "calendars": [{"id": "family", "name": "Family"},
                                                         {"id": "alex", "name": "Alex"}]}, "briefing": {}}
    with TestClient(app_factory(mods)) as c:
        login(c)
        assert [k["id"] for k in c.get("/api/calendar/calendars").json()["calendars"]] == ["family", "alex"]
        r = c.post("/api/calendar/events", json={"title": "Elternabend", "start": "2026-03-10T19:00:00"})
        assert r.status_code == 200, r.text
        ev = r.json()
        c.post("/api/calendar/events", json={"title": "Müll raus", "start": "2026-03-10", "all_day": True,
                                             "kind": "reminder", "calendar": "alex",
                                             "repeat": {"freq": "weekly", "interval": 1}})
        evs = c.get("/api/calendar/events?start=2026-03-10&end=2026-03-25").json()
        titles = [(e["start"][:10], e["title"], e["kind"]) for e in evs]
        assert ("2026-03-10", "Elternabend", "event") in titles
        # weekly reminder shows up three times in the range
        assert [t for t in titles if t[1] == "Müll raus"] == [
            ("2026-03-10", "Müll raus", "reminder"), ("2026-03-17", "Müll raus", "reminder"),
            ("2026-03-24", "Müll raus", "reminder")]
        cid, name = ev["id"].split("/")
        r = c.put(f"/api/calendar/events/{cid}/{name}",
                  json={"title": "Elternabend Schule", "start": "2026-03-10T19:30:00", "calendar": "alex"})
        assert r.status_code == 200, r.text
        evs = c.get("/api/calendar/events?start=2026-03-10&end=2026-03-11").json()
        moved = next(e for e in evs if e["title"] == "Elternabend Schule")
        assert moved["calendar"] == "alex" and moved["start"].startswith("2026-03-10T19:30")
        assert c.delete(f"/api/calendar/events/alex/{name}").status_code == 200
        evs = c.get("/api/calendar/events?start=2026-03-10&end=2026-03-11").json()
        assert all(e["title"] != "Elternabend Schule" for e in evs)

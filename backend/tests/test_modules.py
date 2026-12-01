from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from icalendar import Calendar

from app.modules.briefing import current_slot
from app.modules.calendar import EventIn, Repeat, build_event, event_dict, repeat_of, to_ics
from app.modules.notes import parse, render
from app.modules.shopping import guess_category
from app.modules.weather import condition, parse as weather_parse
from tests.conftest import login

TZ = ZoneInfo("Europe/Berlin")


# ---------- notes ----------
def test_notes_parse_render_roundtrip():
    text = "## 2026-01-01 08:00\nErste\n\n## 2026-01-02 09:30\nZweite\nmit Zeile\n"
    entries = parse(text)
    assert [e["text"] for e in entries] == ["Erste", "Zweite\nmit Zeile"]
    assert parse(render(entries)) == entries


def test_notes_api(client):
    r = client.post("/api/notes", json={"text": "Milch nicht vergessen"})
    assert r.status_code == 200
    notes = client.get("/api/notes").json()
    assert notes[0]["text"] == "Milch nicht vergessen"
    assert client.delete(f"/api/notes/{notes[0]['id']}").status_code == 200
    assert client.get("/api/notes").json() == []


def test_notes_are_per_person(app_factory):
    with TestClient(app_factory()) as c:
        login(c, "alex")
        c.post("/api/notes", json={"text": "nur Alex"})
        login(c, "sam")
        assert c.get("/api/notes").json() == []


# ---------- shopping ----------
def test_guess_category():
    assert guess_category("Bananen") == "produce"
    assert guess_category("Vollmilch") == "dairy"
    assert guess_category("toilet paper") == "household"
    assert guess_category("Xyzzy") == "other"


def test_shopping_flow(client):
    lists = client.get("/api/shopping/lists").json()
    assert [l["name"] for l in lists] == ["Supermarkt", "Drogerie"]
    lid = lists[0]["id"]
    client.post(f"/api/shopping/lists/{lid}/items", json={"name": "Toilettenpapier"})
    client.post(f"/api/shopping/lists/{lid}/items", json={"name": "Äpfel"})
    data = client.get(f"/api/shopping/lists/{lid}/items").json()
    # supermarket route: produce before household
    assert [i["name"] for i in data["open"]] == ["Äpfel", "Toilettenpapier"]
    iid = data["open"][0]["id"]
    client.patch(f"/api/shopping/lists/{lid}/items/{iid}", json={"open": False})
    data = client.get(f"/api/shopping/lists/{lid}/items").json()
    assert [i["name"] for i in data["recent"]] == ["Äpfel"]
    # adding again re-opens the same row
    r = client.post(f"/api/shopping/lists/{lid}/items", json={"name": "äpfel "}).json()
    assert r["created"] is True and r["item"]["id"] == iid
    # custom route
    assert client.put(f"/api/shopping/lists/{lid}/route", json={"route": ["household", "produce"]}).status_code == 200
    data = client.get(f"/api/shopping/lists/{lid}/items").json()
    assert data["open"][0]["name"] == "Toilettenpapier"
    assert client.put(f"/api/shopping/lists/{lid}/route", json={"route": ["nope"]}).status_code == 400


def test_private_list_hidden_from_others(app_factory):
    with TestClient(app_factory()) as c:
        login(c, "alex")
        lid = c.post("/api/shopping/lists", json={"name": "Geschenke", "private": True}).json()["id"]
        login(c, "sam")
        assert all(l["id"] != lid for l in c.get("/api/shopping/lists").json())
        assert c.get(f"/api/shopping/lists/{lid}/items").status_code == 404


# ---------- weather ----------
def test_weather_parse():
    raw = {
        "current": {"time": "2026-01-01T10:00", "temperature_2m": 3.2, "weather_code": 61, "is_day": 1},
        "hourly": {"time": ["2026-01-01T09:00", "2026-01-01T10:00"], "temperature_2m": [2, 3],
                   "weather_code": [3, 61], "precipitation_probability": [10, 80]},
        "daily": {"time": ["2026-01-01"], "temperature_2m_max": [5], "temperature_2m_min": [-1],
                  "weather_code": [61], "precipitation_probability_max": [80]},
    }
    w = weather_parse(raw)
    assert w["condition"] == "rain"
    assert w["hourly"][0]["time"] == "2026-01-01T10:00"
    assert w["daily"][0]["max"] == 5
    assert condition(None) == "unknown"


# ---------- calendar (pure helpers) ----------
def test_build_event_timed_and_reminder():
    data = EventIn(title="Zahnarzt", start=datetime(2026, 3, 2, 9, 0), kind="reminder",
                   repeat=Repeat(freq="weekly", interval=2, until=date(2026, 6, 1)))
    ev = build_event(data, TZ, "Reminder")
    cal = Calendar.from_ical(to_ics(ev))
    ev2 = cal.walk("VEVENT")[0]
    d = event_dict("family", "x.ics", ev2, TZ, "Reminder", repeat_of(ev2))
    assert d["kind"] == "reminder"
    assert d["start"].startswith("2026-03-02T09:00")
    assert d["end"].startswith("2026-03-02T10:00")
    assert d["repeat"] == {"freq": "weekly", "interval": 2, "until": "2026-06-01"}


def test_build_event_all_day_end_inclusive():
    ev = build_event(EventIn(title="Urlaub", start=date(2026, 7, 1), end=date(2026, 7, 3), all_day=True),
                     TZ, "Reminder")
    d = event_dict("family", "x.ics", ev, TZ, "Reminder", None)
    assert d["all_day"] and d["start"] == "2026-07-01" and d["end"] == "2026-07-04"


# ---------- briefing ----------
def test_briefing_slot():
    times = ["06:30", "12:00", "18:00"]
    assert current_slot(datetime(2026, 1, 2, 13, 0), times) == "2026-01-02 12:00"
    assert current_slot(datetime(2026, 1, 2, 5, 0), times) == "2026-01-01 18:00"


def test_briefing_without_ai_lists_sources(client):
    lid = client.get("/api/shopping/lists").json()[0]["id"]
    client.post(f"/api/shopping/lists/{lid}/items", json={"name": "Brot"})
    text = client.get("/api/briefing?refresh=true").json()["text"]
    assert "Einkauf offen" in text and "Supermarkt 1" in text


def test_chat_without_key_returns_503(app_factory):
    with TestClient(app_factory({"chat": {}, "notes": {}})) as c:
        login(c)
        r = c.post("/api/chat", json={"message": "Hallo"})
        assert r.status_code == 503 and r.json()["detail"] == "no_ai_key"

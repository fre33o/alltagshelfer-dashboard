"""Calendar + reminders on any CalDAV server (Radicale is included in docker-compose).

config.yaml:
  calendar:
    url: http://radicale:5232/household/     # collection root of one CalDAV user
    calendars:                                # created automatically if missing
      - {id: family, name: Family, color: "#1E88E5"}
      - {id: alex,   name: Alex,   color: "#43A047"}
    default: family
    reminder_category: Reminder               # reminders = events with this CATEGORIES value
  .env: CALDAV_USER, CALDAV_PASSWORD

Each calendar is a CalDAV collection <url>/<id>/, each entry one .ics file.
Event ids used by the API: "<calendar id>/<file name>".
Phone sync works with any CalDAV app (e.g. DAVx5 on Android, built-in on iOS).
"""
from __future__ import annotations

import re
import time
import uuid
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from urllib.parse import quote, unquote
from zoneinfo import ZoneInfo

import recurring_ical_events
from fastapi import APIRouter, Depends, HTTPException, Query
from icalendar import Calendar, Event
from pydantic import BaseModel, Field

from app.core.auth import require_module
from app.core.config import secret
from app.core.module import AppContext, Module, Tool, ToolCall

_NS = {"d": "DAV:", "c": "urn:ietf:params:xml:ns:caldav"}
_NAME_OK = re.compile(r"^[A-Za-z0-9._@%+-]+\.ics$")
_FREQ = {"daily": "DAILY", "weekly": "WEEKLY", "monthly": "MONTHLY", "yearly": "YEARLY"}
CACHE_SECONDS = 30


class CalendarError(Exception):
    pass


class CalDef(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9_-]+$")
    name: str
    color: str = "#1E88E5"


class Repeat(BaseModel):
    freq: Literal["daily", "weekly", "monthly", "yearly"]
    interval: int = Field(1, ge=1, le=99)
    until: date | None = None


class EventIn(BaseModel):
    calendar: str | None = None
    title: str = Field(min_length=1, max_length=300)
    start: datetime | date
    end: datetime | date | None = None
    all_day: bool = False
    kind: Literal["event", "reminder"] = "event"
    location: str | None = None
    description: str | None = None
    repeat: Repeat | None = None


# ---------- pure helpers (unit tested) ----------

def categories(ev: Event) -> list[str]:
    raw = ev.get("CATEGORIES")
    if raw is None:
        return []
    out: list[str] = []
    for k in raw if isinstance(raw, list) else [raw]:
        cats = getattr(k, "cats", None)
        out += [str(c).strip() for c in (cats if cats is not None else str(k).split(","))]
    return [c for c in out if c]


def to_local(v, tz: ZoneInfo) -> datetime:
    if isinstance(v, datetime):
        return (v if v.tzinfo else v.replace(tzinfo=tz)).astimezone(tz)
    return datetime(v.year, v.month, v.day, tzinfo=tz)


def repeat_of(ev: Event) -> dict | None:
    rr = ev.get("RRULE")
    if not rr:
        return None
    rr = rr[0] if isinstance(rr, list) else rr
    first = lambda v, d: (v[0] if isinstance(v, list) and v else v) if v is not None else d  # noqa: E731
    freq = str(first(rr.get("FREQ"), "")).lower()
    until = first(rr.get("UNTIL"), None)
    if isinstance(until, datetime):
        until = until.date()
    simple = freq in _FREQ and set(rr) <= {"FREQ", "INTERVAL", "UNTIL", "WKST", "BYDAY", "BYMONTHDAY", "BYMONTH"}
    return {"freq": freq if simple else "custom", "interval": int(first(rr.get("INTERVAL"), 1)),
            "until": until.isoformat() if until else None}


def event_dict(cal_id: str, name: str, ev: Event, tz: ZoneInfo, reminder_cat: str, series: dict | None) -> dict:
    start = ev.decoded("DTSTART")
    if ev.get("DTEND"):
        end = ev.decoded("DTEND")
    elif ev.get("DURATION"):
        end = start + ev.decoded("DURATION")
    else:
        end = start + (timedelta(days=1) if not isinstance(start, datetime) else timedelta(0))
    all_day = not isinstance(start, datetime)
    return {
        "id": f"{cal_id}/{name}",
        "calendar": cal_id,
        "title": str(ev.get("SUMMARY", "")),
        "start": start.isoformat() if all_day else to_local(start, tz).isoformat(),
        "end": end.isoformat() if all_day else to_local(end, tz).isoformat(),
        "all_day": all_day,
        "kind": "reminder" if any(c.lower() == reminder_cat.lower() for c in categories(ev)) else "event",
        "location": str(ev.get("LOCATION", "")) or None,
        "description": str(ev.get("DESCRIPTION", "")) or None,
        "repeat": series,
    }


def build_event(data: EventIn, tz: ZoneInfo, reminder_cat: str, ev: Event | None = None) -> Event:
    ev = ev or Event()
    for k in ("SUMMARY", "DTSTART", "DTEND", "DURATION", "LOCATION", "DESCRIPTION", "RRULE", "CATEGORIES", "DTSTAMP"):
        if k in ev:
            del ev[k]
    if "UID" not in ev:
        ev.add("UID", f"{uuid.uuid4()}@alltagshelfer")
    ev.add("DTSTAMP", datetime.now(timezone.utc))
    ev.add("SUMMARY", data.title)
    start, end = data.start, data.end
    if data.all_day or not isinstance(start, datetime):
        s = start.date() if isinstance(start, datetime) else start
        e = end.date() if isinstance(end, datetime) else end
        ev.add("DTSTART", s)
        ev.add("DTEND", (e + timedelta(days=1)) if e and e >= s else s + timedelta(days=1))  # DTEND exclusive
    else:
        s = start if start.tzinfo else start.replace(tzinfo=tz)
        if isinstance(end, datetime):
            e = end if end.tzinfo else end.replace(tzinfo=tz)
        else:
            e = s + timedelta(hours=1)
        ev.add("DTSTART", s)
        ev.add("DTEND", max(e, s))
    if data.location:
        ev.add("LOCATION", data.location)
    if data.description:
        ev.add("DESCRIPTION", data.description)
    if data.kind == "reminder":
        ev.add("CATEGORIES", [reminder_cat])
    if data.repeat:
        rule: dict = {"FREQ": _FREQ[data.repeat.freq], "INTERVAL": data.repeat.interval}
        if data.repeat.until:
            u = data.repeat.until
            rule["UNTIL"] = u if not isinstance(ev.decoded("DTSTART"), datetime) else \
                datetime(u.year, u.month, u.day, 23, 59, 59, tzinfo=tz).astimezone(timezone.utc)
        ev.add("RRULE", rule)
    return ev


def to_ics(ev: Event) -> bytes:
    cal = Calendar()
    cal.add("PRODID", "-//Alltagshelfer-Dashboard//EN")
    cal.add("VERSION", "2.0")
    cal.add_component(ev)
    return cal.to_ical()


# ---------- module ----------

def setup(ctx: AppContext, settings: dict) -> Module:
    base = str(settings.get("url") or "").rstrip("/") + "/"
    if base == "/":
        raise RuntimeError("calendar: set modules.calendar.url")
    cals = [CalDef(**c) for c in settings.get("calendars", [])] or [CalDef(id="home", name="Home")]
    default = settings.get("default") or cals[0].id
    reminder_cat = settings.get("reminder_category", "Reminder")
    tz = ZoneInfo(ctx.config.household.timezone)
    auth = (secret("CALDAV_USER"), secret("CALDAV_PASSWORD"))
    cache: dict[tuple, tuple[float, list]] = {}

    def cal_ok(cid: str) -> CalDef:
        c = next((c for c in cals if c.id == cid), None)
        if not c:
            raise CalendarError(f"unknown calendar {cid}")
        return c

    async def dav(method: str, path: str, **kw):
        return await ctx.http.request(method, base + path, auth=auth if auth[0] else None, **kw)

    async def ensure_calendars():
        for c in cals:
            try:
                r = await dav("PROPFIND", f"{c.id}/", headers={"Depth": "0"})
                if r.status_code == 404:
                    body = f"""<?xml version="1.0" encoding="utf-8"?>
<c:mkcalendar xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:a="http://apple.com/ns/ical/">
 <d:set><d:prop><d:displayname>{c.name}</d:displayname><a:calendar-color>{c.color}</a:calendar-color>
 <c:supported-calendar-component-set><c:comp name="VEVENT"/></c:supported-calendar-component-set></d:prop></d:set>
</c:mkcalendar>"""
                    await dav("MKCALENDAR", f"{c.id}/", content=body.encode(),
                              headers={"Content-Type": "application/xml; charset=utf-8"})
            except Exception:  # server not up yet: try again on first use
                return

    async def report(cid: str, start: datetime, end: datetime) -> list[tuple[str, str]]:
        u = lambda d: d.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")  # noqa: E731
        body = f"""<?xml version="1.0" encoding="utf-8"?>
<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
 <d:prop><d:getetag/><c:calendar-data/></d:prop>
 <c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT">
  <c:time-range start="{u(start)}" end="{u(end)}"/></c:comp-filter></c:comp-filter></c:filter>
</c:calendar-query>"""
        r = await dav("REPORT", f"{cid}/", content=body.encode(),
                      headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"})
        if r.status_code == 404:
            await ensure_calendars()
            return []
        if r.status_code != 207:
            raise CalendarError(f"CalDAV {cid}: HTTP {r.status_code}")
        out = []
        for resp in ET.fromstring(r.content).findall("d:response", _NS):
            href = resp.findtext("d:href", default="", namespaces=_NS)
            data = resp.findtext(".//c:calendar-data", default="", namespaces=_NS)
            if href and data:
                out.append((unquote(href.rstrip("/").rsplit("/", 1)[-1]), data))
        return out

    async def events(start: datetime, end: datetime, only: list[str] | None = None) -> list[dict]:
        key = (start.isoformat(), end.isoformat(), tuple(only or []))
        hit = cache.get(key)
        if hit and time.time() - hit[0] < CACHE_SECONDS:
            return hit[1]
        out: list[dict] = []
        for c in cals:
            if only and c.id not in only:
                continue
            for name, ics in await report(c.id, start, end):
                cal = Calendar.from_ical(ics)
                main = next((v for v in cal.walk("VEVENT") if not v.get("RECURRENCE-ID")), None)
                series = repeat_of(main) if main is not None else None
                for ev in recurring_ical_events.of(cal).between(start, end):
                    out.append(event_dict(c.id, name, ev, tz, reminder_cat, series))
        out.sort(key=lambda e: (e["start"][:10], not e["all_day"], e["start"]))
        cache[key] = (time.time(), out)
        return out

    async def read_raw(cid: str, name: str) -> Calendar:
        cal_ok(cid)
        if not _NAME_OK.match(name):
            raise CalendarError("invalid id")
        r = await dav("GET", f"{cid}/{quote(name)}")
        if r.status_code == 404:
            raise HTTPException(404, "not_found")
        r.raise_for_status()
        return Calendar.from_ical(r.text)

    async def create(data: EventIn) -> dict:
        cid = data.calendar or default
        cal_ok(cid)
        ev = build_event(data, tz, reminder_cat)
        name = f"{uuid.uuid4().hex}.ics"
        r = await dav("PUT", f"{cid}/{name}", content=to_ics(ev),
                      headers={"Content-Type": "text/calendar; charset=utf-8", "If-None-Match": "*"})
        if r.status_code == 404:
            await ensure_calendars()
            r = await dav("PUT", f"{cid}/{name}", content=to_ics(ev),
                          headers={"Content-Type": "text/calendar; charset=utf-8"})
        if r.status_code not in (200, 201, 204):
            raise CalendarError(f"CalDAV PUT: HTTP {r.status_code}")
        cache.clear()
        return event_dict(cid, name, ev, tz, reminder_cat, repeat_of(ev))

    async def update(cid: str, name: str, data: EventIn) -> dict:
        old = await read_raw(cid, name)
        main = next(v for v in old.walk("VEVENT") if not v.get("RECURRENCE-ID"))
        ev = build_event(data, tz, reminder_cat, ev=main)
        target = data.calendar or cid
        cal_ok(target)
        r = await dav("PUT", f"{target}/{name}", content=to_ics(ev),
                      headers={"Content-Type": "text/calendar; charset=utf-8"})
        if r.status_code not in (200, 201, 204):
            raise CalendarError(f"CalDAV PUT: HTTP {r.status_code}")
        if target != cid:
            await dav("DELETE", f"{cid}/{quote(name)}")
        cache.clear()
        return event_dict(target, name, ev, tz, reminder_cat, repeat_of(ev))

    async def delete(cid: str, name: str):
        await read_raw(cid, name)
        r = await dav("DELETE", f"{cid}/{quote(name)}")
        if r.status_code not in (200, 204):
            raise CalendarError(f"CalDAV DELETE: HTTP {r.status_code}")
        cache.clear()

    def day_range(d: date, days: int = 1) -> tuple[datetime, datetime]:
        s = datetime(d.year, d.month, d.day, tzinfo=tz)
        return s, s + timedelta(days=days)

    # ---------- HTTP ----------
    router = APIRouter(prefix="/api/calendar", tags=["calendar"])
    allowed = Depends(require_module("calendar"))

    def wrap(e: CalendarError):
        return HTTPException(400, str(e))

    @router.get("/calendars")
    def list_calendars(_=allowed):
        return {"calendars": [c.model_dump() for c in cals], "default": default}

    @router.get("/events")
    async def get_events(start: date = Query(...), end: date = Query(...), _=allowed):
        if (end - start).days > 400:
            raise HTTPException(400, "range_too_long")
        try:
            s, _e = day_range(start)
            e, _x = day_range(end)
            return await events(s, e)
        except CalendarError as ex:
            raise wrap(ex)

    @router.post("/events")
    async def post_event(body: EventIn, _=allowed):
        try:
            return await create(body)
        except CalendarError as ex:
            raise wrap(ex)

    @router.put("/events/{cid}/{name}")
    async def put_event(cid: str, name: str, body: EventIn, _=allowed):
        try:
            return await update(cid, name, body)
        except CalendarError as ex:
            raise wrap(ex)

    @router.delete("/events/{cid}/{name}")
    async def del_event(cid: str, name: str, _=allowed):
        try:
            await delete(cid, name)
            return {"ok": True}
        except CalendarError as ex:
            raise wrap(ex)

    # ---------- AI tools ----------
    async def tool_list(call: ToolCall, args: dict):
        s = date.fromisoformat(args.get("start") or datetime.now(tz).date().isoformat())
        days = min(int(args.get("days") or 7), 62)
        a, b = day_range(s, days)
        return [{k: e[k] for k in ("id", "calendar", "title", "start", "end", "all_day", "kind")}
                for e in await events(a, b)]

    async def tool_create(call: ToolCall, args: dict):
        data = EventIn.model_validate(args)
        # avoid duplicates when the model calls twice
        a, b = day_range(data.start if isinstance(data.start, date) and not isinstance(data.start, datetime)
                         else data.start.date())
        for e in await events(a, b):
            if e["title"].strip().lower() == data.title.strip().lower():
                return {"created": False, "reason": "already exists", "event": e}
        return {"created": True, "event": await create(data)}

    async def tool_delete(call: ToolCall, args: dict):
        cid, _, name = str(args["id"]).partition("/")
        await delete(cid, name)
        return {"deleted": True}

    cal_desc = ", ".join(f"{c.id} ({c.name})" for c in cals)
    tools = [
        Tool("list_events", "List calendar events and reminders. start = ISO date (default today), days = how many days.",
             {"type": "object", "properties": {"start": {"type": "string", "format": "date"},
                                               "days": {"type": "integer", "minimum": 1, "maximum": 62}}}, tool_list),
        Tool("create_event",
             f"Create an event or a reminder (kind=reminder: a to-do with a date). Calendars: {cal_desc}. "
             f"Default calendar: {default}. Times are local ({ctx.config.household.timezone}), ISO format. "
             "For all-day entries pass a date and all_day=true.",
             {"type": "object", "required": ["title", "start"], "properties": {
                 "calendar": {"type": "string", "enum": [c.id for c in cals]},
                 "title": {"type": "string"}, "start": {"type": "string"}, "end": {"type": "string"},
                 "all_day": {"type": "boolean"}, "kind": {"type": "string", "enum": ["event", "reminder"]},
                 "location": {"type": "string"}, "description": {"type": "string"},
                 "repeat": {"type": "object", "properties": {
                     "freq": {"type": "string", "enum": list(_FREQ)}, "interval": {"type": "integer"},
                     "until": {"type": "string", "format": "date"}}}}}, tool_create),
        Tool("delete_event", "Delete an event by its id (from list_events). Deletes the whole series.",
             {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}}, tool_delete),
    ]

    async def briefing(person, lang: str) -> str | None:
        a, b = day_range(datetime.now(tz).date())
        es = await events(a, b)
        if not es:
            return "Heute keine Termine." if lang == "de" else "No events today."
        def line(e):
            t = "" if e["all_day"] else e["start"][11:16] + " "
            mark = ("Erinnerung: " if lang == "de" else "Reminder: ") if e["kind"] == "reminder" else ""
            return f"- {t}{mark}{e['title']}"
        head = "Heute:" if lang == "de" else "Today:"
        return head + "\n" + "\n".join(line(e) for e in es)

    return Module(id="calendar", router=router, tools=tools, briefing=briefing, on_startup=ensure_calendars)

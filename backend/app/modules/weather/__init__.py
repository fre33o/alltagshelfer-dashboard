"""Weather from Open-Meteo (https://open-meteo.com, no API key, worldwide).

config.yaml:
  weather:
    places:
      - {id: home, name: Home, lat: 52.52, lon: 13.40}

Open-Meteo is free for non-commercial use within fair limits; responses are cached for 10 minutes.
"""
from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.auth import require_module
from app.core.module import AppContext, Module, Tool, ToolCall

API = "https://api.open-meteo.com/v1/forecast"
CACHE_SECONDS = 600

# WMO weather codes -> neutral condition keys (translated in the frontend)
_WMO = {
    0: "clear", 1: "mostly_clear", 2: "partly_cloudy", 3: "cloudy", 45: "fog", 48: "fog",
    51: "drizzle", 53: "drizzle", 55: "drizzle", 56: "drizzle", 57: "drizzle",
    61: "rain", 63: "rain", 65: "heavy_rain", 66: "rain", 67: "heavy_rain",
    71: "snow", 73: "snow", 75: "snow", 77: "snow", 80: "showers", 81: "showers", 82: "heavy_rain",
    85: "snow", 86: "snow", 95: "thunder", 96: "thunder", 99: "thunder",
}
_TEXT = {
    "de": {"clear": "klar", "mostly_clear": "meist klar", "partly_cloudy": "teils bewölkt", "cloudy": "bewölkt",
           "fog": "Nebel", "drizzle": "Niesel", "rain": "Regen", "heavy_rain": "starker Regen", "snow": "Schnee",
           "showers": "Schauer", "thunder": "Gewitter", "unknown": "?"},
    "en": {"clear": "clear", "mostly_clear": "mostly clear", "partly_cloudy": "partly cloudy", "cloudy": "cloudy",
           "fog": "fog", "drizzle": "drizzle", "rain": "rain", "heavy_rain": "heavy rain", "snow": "snow",
           "showers": "showers", "thunder": "thunderstorm", "unknown": "?"},
}


class Place(BaseModel):
    id: str
    name: str
    lat: float
    lon: float


def condition(code: int | None) -> str:
    return _WMO.get(code if code is not None else -1, "unknown")


def parse(raw: dict) -> dict:
    """Turn an Open-Meteo answer into the shape the frontend uses."""
    cur = raw.get("current", {})
    h = raw.get("hourly", {})
    d = raw.get("daily", {})
    start = 0
    times = h.get("time", [])
    now = cur.get("time")
    if now and times:
        start = next((i for i, t in enumerate(times) if t >= now[:13]), 0)
    hourly = [
        {"time": times[i], "temp": h["temperature_2m"][i], "condition": condition(h["weather_code"][i]),
         "rain_chance": h.get("precipitation_probability", [None] * len(times))[i]}
        for i in range(start, min(start + 24, len(times)))
    ]
    daily = [
        {"date": d["time"][i], "max": d["temperature_2m_max"][i], "min": d["temperature_2m_min"][i],
         "condition": condition(d["weather_code"][i]),
         "rain_chance": d.get("precipitation_probability_max", [None] * len(d["time"]))[i]}
        for i in range(len(d.get("time", [])))
    ]
    return {
        "temp": cur.get("temperature_2m"), "feels_like": cur.get("apparent_temperature"),
        "humidity": cur.get("relative_humidity_2m"), "wind": cur.get("wind_speed_10m"),
        "condition": condition(cur.get("weather_code")), "is_day": bool(cur.get("is_day", 1)),
        "hourly": hourly, "daily": daily,
    }


def setup(ctx: AppContext, settings: dict) -> Module:
    places = [Place(**p) for p in settings.get("places", [])]
    if not places:
        raise RuntimeError("weather: add at least one entry under modules.weather.places")
    tz = ctx.config.household.timezone
    cache: dict[str, tuple[float, dict]] = {}

    async def fetch(place: Place) -> dict:
        hit = cache.get(place.id)
        if hit and time.time() - hit[0] < CACHE_SECONDS:
            return hit[1]
        params = {
            "latitude": place.lat, "longitude": place.lon, "timezone": tz, "forecast_days": 7,
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code,is_day",
            "hourly": "temperature_2m,weather_code,precipitation_probability",
            "daily": "temperature_2m_max,temperature_2m_min,weather_code,precipitation_probability_max",
        }
        r = await ctx.http.get(API, params=params)
        r.raise_for_status()
        data = {"id": place.id, "name": place.name, **parse(r.json())}
        cache[place.id] = (time.time(), data)
        return data

    def find(pid: str) -> Place:
        p = next((p for p in places if p.id == pid), None)
        if not p:
            raise HTTPException(404, "unknown_place")
        return p

    router = APIRouter(prefix="/api/weather", tags=["weather"])
    allowed = Depends(require_module("weather"))

    @router.get("")
    async def overview(_=allowed):
        out = []
        for p in places:
            try:
                w = await fetch(p)
                out.append({k: w[k] for k in ("id", "name", "temp", "condition", "is_day")}
                           | {"max": w["daily"][0]["max"] if w["daily"] else None,
                              "min": w["daily"][0]["min"] if w["daily"] else None})
            except Exception:
                out.append({"id": p.id, "name": p.name, "error": True})
        return out

    @router.get("/{pid}")
    async def detail(pid: str, _=allowed):
        return await fetch(find(pid))

    async def tool_weather(call: ToolCall, args: dict):
        p = find(args.get("place") or places[0].id) if args.get("place") else places[0]
        w = await fetch(p)
        return {"place": p.name, "now": w["temp"], "condition": w["condition"], "days": w["daily"][:3]}

    async def briefing(person, lang: str) -> str | None:
        w = await fetch(places[0])
        if not w["daily"]:
            return None
        t = _TEXT.get(lang, _TEXT["en"])
        d = w["daily"][0]
        word = "Wetter" if lang == "de" else "Weather"
        return f"{word} {places[0].name}: {t[d['condition']]}, {round(d['min'])} bis {round(d['max'])} °C" \
            if lang == "de" else f"{word} {places[0].name}: {t[d['condition']]}, {round(d['min'])} to {round(d['max'])} °C"

    tools = [Tool(
        name="get_weather",
        description="Current weather and 3-day forecast. Places: " + ", ".join(f"{p.id} ({p.name})" for p in places),
        parameters={"type": "object", "properties": {"place": {"type": "string", "enum": [p.id for p in places]}}},
        handler=tool_weather,
    )]
    return Module(id="weather", router=router, tools=tools, briefing=briefing)

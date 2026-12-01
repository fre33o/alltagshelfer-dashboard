"""Daily briefing: collects short summaries from all modules and lets the AI write a few friendly lines.

config.yaml:
  briefing:
    times: ["06:30", "12:00", "18:00"]   # a new briefing is written after each of these times
Without an AI key the briefing simply lists the module summaries.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Request

from app.core.ai import AIError
from app.core.auth import require_module
from app.core.config import Person
from app.core.module import AppContext, Module, ToolCall

log = logging.getLogger("briefing")
REFRESH_COOLDOWN = 60  # seconds


def current_slot(now: datetime, times: list[str]) -> str:
    """Key of the latest briefing time that has passed (before the first time: last one of yesterday)."""
    passed = [t for t in sorted(times) if t <= now.strftime("%H:%M")]
    if passed:
        return f"{now:%Y-%m-%d} {passed[-1]}"
    return f"{(now - timedelta(days=1)):%Y-%m-%d} {sorted(times)[-1]}"


def setup(ctx: AppContext, settings: dict) -> Module:
    times = settings.get("times") or ["06:30", "12:00", "18:00"]
    tz = ZoneInfo(ctx.config.household.timezone)
    cache: dict[tuple[str, str, str], dict] = {}
    last_refresh: dict[str, float] = {}

    async def collect(person: Person, lang: str) -> list[str]:
        parts = []
        for mid, m in ctx.modules.items():
            if m.briefing and person.may_use(mid):
                try:
                    t = await m.briefing(person, lang)
                    if t:
                        parts.append(t)
                except Exception as e:  # one broken source must not break the briefing
                    log.warning("briefing %s: %s", mid, e)
        return parts

    async def make(request: Request, person: Person, lang: str) -> dict:
        parts = await collect(person, lang)
        ai = request.app.state.ai
        text = "\n\n".join(parts)
        if ai.available and parts:
            language = "German" if lang == "de" else "English"
            system = (f"Write a short briefing for {person.name} in {language}: 2 to 5 short lines, "
                      "most important first, no greeting formula, no filler sentences, no invented facts.")
            try:
                text = (await ai.run(system, [{"role": "user", "content": text}], [],
                                     ToolCall(person=person, language=lang))).text or text
            except AIError as e:
                log.warning("briefing ai: %s", e)
        return {"text": text, "created": datetime.now(tz).isoformat(timespec="minutes")}

    router = APIRouter(prefix="/api/briefing", tags=["briefing"])

    @router.get("")
    async def get_briefing(request: Request, refresh: bool = False,
                           person: Person = Depends(require_module("briefing"))):
        lang = person.language or ctx.config.household.language
        k = (person.id, lang, current_slot(datetime.now(tz), times))
        # "rewrite" at most once a minute per person (each rewrite may be a paid AI call)
        fresh = refresh and time.time() - last_refresh.get(person.id, 0) > REFRESH_COOLDOWN
        if fresh or k not in cache:
            last_refresh[person.id] = time.time()
            cache[k] = await make(request, person, lang)
        return cache[k]

    return Module(id="briefing", router=router)

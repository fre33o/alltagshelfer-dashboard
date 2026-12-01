"""AI chat: the assistant can use the tools of every module the person is allowed to use.

config.yaml:
  chat:
    extra_instructions: ""     # optional, appended to the system prompt (tone, house rules, ...)
  ai: {provider, model, base_url}   # see app/core/ai.py
  .env: AI_API_KEY
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.core.ai import AIError
from app.core.auth import require_module
from app.core.config import Person
from app.core.module import AppContext, Module, Tool, ToolCall

_DAYS = {"de": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
         "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]}


class Msg(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=8000)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[Msg] = Field(default_factory=list, max_length=20)


def tools_for(ctx: AppContext, person: Person) -> list[Tool]:
    out: list[Tool] = []
    for mid, m in ctx.modules.items():
        if person.may_use(mid):
            out += m.tools
    return out


def system_prompt(ctx: AppContext, person: Person, lang: str, extra: str = "") -> str:
    tz = ZoneInfo(ctx.config.household.timezone)
    now = datetime.now(tz)
    day = _DAYS.get(lang, _DAYS["en"])[now.weekday()]
    language = "German" if lang == "de" else "English"
    return (
        f"You are the assistant of the household dashboard '{ctx.config.household.name}'. "
        f"You are talking to {person.name}. Now: {day}, {now:%Y-%m-%d %H:%M} ({ctx.config.household.timezone}). "
        f"Answer in {language}, short and friendly, suitable for a phone screen. "
        "Use the tools to read or change calendar, shopping lists, notes and weather. "
        "When the user asks you to add something, do it right away instead of asking back, "
        "unless important information is missing. Never invent data a tool did not return."
        + (f"\n\n{extra}" if extra else "")
    )


def setup(ctx: AppContext, settings: dict) -> Module:
    extra = settings.get("extra_instructions", "")
    router = APIRouter(prefix="/api/chat", tags=["chat"])

    @router.post("")
    async def chat(body: ChatIn, request: Request, person: Person = Depends(require_module("chat"))):
        ai = request.app.state.ai
        lang = person.language or ctx.config.household.language
        msgs = [m.model_dump() for m in body.history] + [{"role": "user", "content": body.message}]
        try:
            res = await ai.run(system_prompt(ctx, person, lang, extra), msgs, tools_for(ctx, person),
                               ToolCall(person=person, language=lang))
        except AIError as e:
            raise HTTPException(503, "no_ai_key" if str(e) == "no_ai_key" else "ai_error")
        return {"reply": res.text, "actions": [{"tool": a["tool"]} for a in res.actions]}

    return Module(id="chat", router=router)

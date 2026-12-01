"""Notes: quick notes as plain Markdown files, one file per person.

config.yaml:
  notes:
    folder: null      # default: <DATA_DIR>/notes. Point it at a folder of your Obsidian vault if you like.

Format (easy to read in any Markdown editor):
  ## 2026-01-31 08:15
  Buy a birthday present
"""
from __future__ import annotations

import hashlib
import re
import threading
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.auth import require_module
from app.core.config import Person
from app.core.module import AppContext, Module, Tool, ToolCall

_HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2} \d{2}:\d{2})\s*$", re.M)
_lock = threading.Lock()


def parse(text: str) -> list[dict]:
    """Split a notes file into entries (oldest first)."""
    parts = _HEAD.split(text)
    out = []
    for i in range(1, len(parts) - 1, 2):
        stamp, body = parts[i], parts[i + 1].strip("\n").rstrip()
        eid = hashlib.sha1(f"{stamp}\n{body}".encode()).hexdigest()[:12]
        out.append({"id": eid, "time": stamp, "text": body})
    return out


def render(entries: list[dict]) -> str:
    return "".join(f"\n## {e['time']}\n{e['text']}\n" for e in entries).lstrip("\n")


class NoteIn(BaseModel):
    text: str = Field(min_length=1, max_length=10000)


def setup(ctx: AppContext, settings: dict) -> Module:
    folder = Path(settings.get("folder") or ctx.data_dir / "notes")
    folder.mkdir(parents=True, exist_ok=True)
    tz = ZoneInfo(ctx.config.household.timezone)

    def file(person: Person) -> Path:
        return folder / f"{person.id}.md"

    def read(person: Person) -> list[dict]:
        f = file(person)
        return parse(f.read_text(encoding="utf-8")) if f.exists() else []

    def add(person: Person, text: str) -> dict:
        stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M")
        with _lock:
            with file(person).open("a", encoding="utf-8") as fh:
                fh.write(f"\n## {stamp}\n{text.strip()}\n")
        return read(person)[-1]

    router = APIRouter(prefix="/api/notes", tags=["notes"])
    allowed = require_module("notes")

    @router.get("")
    def list_notes(person: Person = Depends(allowed)):
        return list(reversed(read(person)))

    @router.post("")
    def create(body: NoteIn, person: Person = Depends(allowed)):
        return add(person, body.text)

    @router.delete("/{eid}")
    def delete(eid: str, person: Person = Depends(allowed)):
        with _lock:
            entries = read(person)
            rest = [e for e in entries if e["id"] != eid]
            if len(rest) == len(entries):
                raise HTTPException(404, "not_found")
            file(person).write_text(render(rest), encoding="utf-8")
        return {"ok": True}

    async def tool_add(call: ToolCall, args: dict):
        e = add(call.person, str(args["text"]))
        return {"saved": True, "time": e["time"]}

    async def tool_list(call: ToolCall, args: dict):
        return list(reversed(read(call.person)))[: int(args.get("limit") or 10)]

    tools = [
        Tool("add_note", "Save a short note for the current person.",
             {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}, tool_add),
        Tool("list_notes", "Show the latest notes of the current person (newest first).",
             {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 50}}}, tool_list),
    ]
    return Module(id="notes", router=router, tools=tools)

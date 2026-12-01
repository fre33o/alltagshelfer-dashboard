"""TEMPLATE for a new module. Copy this folder to app/modules/<your_id>/ and replace "example".

Checklist (see docs/en/modules.md):
1. Rename: folder name = module id = prefix of the routes = id in Module(...).
2. Enable it in config.yaml:   modules: { <your_id>: { enabled: true, ...settings } }
3. Add a tile + page in frontend/src/lib/modules/<your_id>/ and register it in frontend/src/lib/modules/index.ts.
4. Add texts to frontend/src/lib/i18n/de.ts AND en.ts.
5. Write tests in backend/tests/test_<your_id>.py and run scripts/check.sh.

This example keeps a simple counter per person.
"""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends

from app.core.auth import require_module
from app.core.config import Person
from app.core.module import AppContext, Module, Tool, ToolCall

MODULE_ID = "example"


def setup(ctx: AppContext, settings: dict) -> Module:
    # settings = everything under modules.example in config.yaml
    start = int(settings.get("start", 0))
    file = ctx.data_dir / f"{MODULE_ID}.json"

    def load() -> dict:
        return json.loads(file.read_text()) if file.exists() else {}

    def bump(person_id: str) -> int:
        data = load()
        data[person_id] = data.get(person_id, start) + 1
        file.write_text(json.dumps(data))
        return data[person_id]

    router = APIRouter(prefix=f"/api/{MODULE_ID}", tags=[MODULE_ID])
    allowed = require_module(MODULE_ID)

    @router.get("")
    def get_value(person: Person = Depends(allowed)):
        return {"value": load().get(person.id, start)}

    @router.post("")
    def increase(person: Person = Depends(allowed)):
        return {"value": bump(person.id)}

    # optional: a tool so the AI chat can use the module
    async def tool_bump(call: ToolCall, args: dict):
        return {"value": bump(call.person.id)}

    tools = [Tool("example_increase", "Increase the example counter by one.",
                  {"type": "object", "properties": {}}, tool_bump)]

    # optional: one line for the daily briefing
    async def briefing(person: Person, lang: str) -> str | None:
        v = load().get(person.id, start)
        return f"Zähler: {v}" if lang == "de" else f"Counter: {v}"

    return Module(id=MODULE_ID, router=router, tools=tools, briefing=briefing)

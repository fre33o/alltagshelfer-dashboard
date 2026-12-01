"""AI layer: tool loop for both providers against a fake HTTP server (no real API calls)."""
import asyncio
import json

import httpx

from app.core.ai import AI
from app.core.config import AISettings, Person
from app.core.module import Tool, ToolCall

PERSON = Person(id="alex", name="Alex", role="admin", password_hash="x")


def _tool():
    seen = []

    async def handler(call, args):
        seen.append(args)
        return {"ok": True, "who": call.person.id}

    return Tool("add_note", "save", {"type": "object", "properties": {"text": {"type": "string"}}}, handler), seen


def test_anthropic_tool_loop():
    calls = []

    def handle(req: httpx.Request):
        body = json.loads(req.content)
        calls.append(body)
        if len(calls) == 1:
            return httpx.Response(200, json={"stop_reason": "tool_use", "content": [
                {"type": "tool_use", "id": "t1", "name": "add_note", "input": {"text": "Milch"}}]})
        assert body["messages"][-1]["content"][0]["type"] == "tool_result"
        return httpx.Response(200, json={"stop_reason": "end_turn", "content": [{"type": "text", "text": "Erledigt."}]})

    tool, seen = _tool()

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
            ai = AI(AISettings(), "key", http)
            return await ai.run("sys", [{"role": "user", "content": "Notiz Milch"}], [tool],
                                ToolCall(PERSON, "de"))

    res = asyncio.run(run())
    assert res.text == "Erledigt." and seen == [{"text": "Milch"}]
    assert calls[0]["tools"][0]["input_schema"]["type"] == "object"


def test_openai_compatible_without_key():
    def handle(req: httpx.Request):
        assert "authorization" not in req.headers
        body = json.loads(req.content)
        if body["messages"][-1]["role"] == "user":
            return httpx.Response(200, json={"choices": [{"message": {"content": None, "tool_calls": [
                {"id": "c1", "type": "function", "function": {"name": "add_note", "arguments": "{\"text\":\"Brot\"}"}}]}}]})
        return httpx.Response(200, json={"choices": [{"message": {"content": "Done."}}]})

    tool, seen = _tool()

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
            ai = AI(AISettings(provider="openai", model="llama3", base_url="http://ollama:11434/v1"), "", http)
            assert ai.available
            return await ai.run("sys", [{"role": "user", "content": "x"}], [tool], ToolCall(PERSON, "en"))

    res = asyncio.run(run())
    assert res.text == "Done." and seen == [{"text": "Brot"}] and res.actions[0]["result"]["who"] == "alex"

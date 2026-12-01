"""Small provider-neutral AI layer with tool use.

Supported providers (config.yaml -> ai.provider):
- "anthropic": Claude via the Anthropic Messages API (default).
- "openai":    any OpenAI-compatible Chat Completions API (OpenAI, OpenRouter, DeepSeek,
               a local Ollama at http://localhost:11434/v1, ...). Set ai.base_url.

The API key comes from the environment variable AI_API_KEY (may be empty for local Ollama).
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from .config import AISettings
from .module import Tool, ToolCall

log = logging.getLogger("ai")
MAX_ROUNDS = 6


class AIError(Exception):
    pass


@dataclass
class AIResult:
    text: str
    actions: list[dict] = field(default_factory=list)  # tools that were executed: {tool, input, result}


class AI:
    def __init__(self, settings: AISettings, api_key: str, http: httpx.AsyncClient):
        self.s = settings
        self.key = api_key
        self.http = http

    @property
    def available(self) -> bool:
        # local OpenAI-compatible servers (Ollama) work without a key
        return bool(self.key) or (self.s.provider == "openai" and bool(self.s.base_url))

    async def run(self, system: str, messages: list[dict], tools: list[Tool], call: ToolCall) -> AIResult:
        """messages: [{"role": "user"|"assistant", "content": str}, ...]"""
        if not self.available:
            raise AIError("no_ai_key")
        if self.s.provider == "anthropic":
            return await self._anthropic(system, messages, tools, call)
        return await self._openai(system, messages, tools, call)

    async def _exec(self, tools: list[Tool], name: str, args: dict, call: ToolCall, actions: list) -> str:
        tool = next((t for t in tools if t.name == name), None)
        if not tool:
            return json.dumps({"error": f"unknown tool {name}"})
        try:
            result = await tool.handler(call, args or {})
        except Exception as e:  # tool errors go back to the model, not to the user
            log.warning("tool %s failed: %s", name, e)
            result = {"error": str(e)}
        actions.append({"tool": name, "input": args, "result": result})
        return json.dumps(result, ensure_ascii=False, default=str)

    # ---------- Anthropic ----------
    async def _anthropic(self, system, messages, tools, call) -> AIResult:
        url = (self.s.base_url or "https://api.anthropic.com").rstrip("/") + "/v1/messages"
        headers = {"x-api-key": self.key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
        msgs: list[dict] = [{"role": m["role"], "content": m["content"]} for m in messages]
        spec = [{"name": t.name, "description": t.description, "input_schema": t.parameters} for t in tools]
        actions: list[dict] = []
        for _ in range(MAX_ROUNDS):
            body: dict[str, Any] = {"model": self.s.model, "max_tokens": self.s.max_tokens,
                                    "system": system, "messages": msgs}
            if spec:
                body["tools"] = spec
            r = await self.http.post(url, headers=headers, json=body, timeout=90)
            if r.status_code >= 400:
                raise AIError(f"anthropic {r.status_code}: {r.text[:300]}")
            data = r.json()
            content = data.get("content", [])
            uses = [c for c in content if c.get("type") == "tool_use"]
            if data.get("stop_reason") != "tool_use" or not uses:
                text = "".join(c.get("text", "") for c in content if c.get("type") == "text")
                return AIResult(text.strip(), actions)
            msgs.append({"role": "assistant", "content": content})
            results = []
            for u in uses:
                out = await self._exec(tools, u["name"], u.get("input") or {}, call, actions)
                results.append({"type": "tool_result", "tool_use_id": u["id"], "content": out})
            msgs.append({"role": "user", "content": results})
        return AIResult("", actions)

    # ---------- OpenAI-compatible ----------
    async def _openai(self, system, messages, tools, call) -> AIResult:
        url = (self.s.base_url or "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
        headers = {"content-type": "application/json"}
        if self.key:
            headers["authorization"] = f"Bearer {self.key}"
        msgs: list[dict] = [{"role": "system", "content": system}] + [
            {"role": m["role"], "content": m["content"]} for m in messages]
        spec = [{"type": "function", "function": {"name": t.name, "description": t.description,
                                                  "parameters": t.parameters}} for t in tools]
        actions: list[dict] = []
        for _ in range(MAX_ROUNDS):
            body: dict[str, Any] = {"model": self.s.model, "max_tokens": self.s.max_tokens, "messages": msgs}
            if spec:
                body["tools"] = spec
            r = await self.http.post(url, headers=headers, json=body, timeout=90)
            if r.status_code >= 400:
                raise AIError(f"openai {r.status_code}: {r.text[:300]}")
            msg = r.json()["choices"][0]["message"]
            calls = msg.get("tool_calls") or []
            if not calls:
                return AIResult((msg.get("content") or "").strip(), actions)
            msgs.append({"role": "assistant", "content": msg.get("content"), "tool_calls": calls})
            for c in calls:
                try:
                    args = json.loads(c["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                out = await self._exec(tools, c["function"]["name"], args, call, actions)
                msgs.append({"role": "tool", "tool_call_id": c["id"], "content": out})
        return AIResult("", actions)

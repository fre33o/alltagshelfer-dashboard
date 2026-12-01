"""The module contract. Every feature (weather, calendar, shopping, ...) is a module.

A module is a Python package in app/modules/<id>/ with a function

    def setup(ctx: AppContext, settings: dict) -> Module

that returns a Module: an optional FastAPI router, optional AI tools and an optional
briefing function. The core loads only modules listed (and enabled) in config.yaml.
Copy app/modules/_template to start a new one. See docs/en/modules.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Awaitable, Callable

import httpx
from fastapi import APIRouter

if TYPE_CHECKING:
    from .config import Config, Person


@dataclass
class AppContext:
    """Shared things a module may use."""
    config: "Config"
    http: httpx.AsyncClient          # shared HTTP client, closed on shutdown
    data_dir: Any                    # pathlib.Path, module data goes into data_dir / <module id>
    modules: dict[str, "Module"] = field(default_factory=dict)  # all loaded modules (filled after setup)


@dataclass
class ToolCall:
    """Who is calling a tool and in which language the answer should be."""
    person: "Person"
    language: str


@dataclass
class Tool:
    """A function the AI chat may call. parameters is a JSON schema (type: object)."""
    name: str
    description: str
    parameters: dict
    handler: Callable[[ToolCall, dict], Awaitable[Any]]


@dataclass
class Module:
    id: str
    router: APIRouter | None = None
    tools: list[Tool] = field(default_factory=list)
    # returns a short plain-text summary for the daily briefing, or None
    briefing: Callable[["Person", str], Awaitable[str | None]] | None = None
    on_startup: Callable[[], Awaitable[None]] | None = None
    on_shutdown: Callable[[], Awaitable[None]] | None = None

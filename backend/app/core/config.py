"""Load and validate config.yaml (household, people, modules, AI) and secrets from the environment.

Everything personal lives in config.yaml (never committed). Secrets (API keys, passwords for
external services, session secret) live in .env / environment variables only.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field, field_validator

Language = Literal["de", "en"]
Role = Literal["admin", "member"]


class Person(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9_-]{1,32}$")
    name: str
    role: Role = "member"
    password_hash: str
    color: str = "#8ab4ff"
    language: Language | None = None
    # "all" or a list of module ids this person may use
    modules: Literal["all"] | list[str] = "all"

    def may_use(self, module_id: str) -> bool:
        return self.modules == "all" or module_id in self.modules


class Household(BaseModel):
    name: str = "Alltagshelfer"
    language: Language = "de"
    timezone: str = "Europe/Berlin"


class AISettings(BaseModel):
    # "anthropic" or "openai" (= any OpenAI-compatible API: OpenAI, OpenRouter, Ollama, ...)
    provider: Literal["anthropic", "openai"] = "anthropic"
    model: str = "claude-haiku-5-5"
    base_url: str | None = None
    max_tokens: int = 1024


class Config(BaseModel):
    household: Household = Household()
    people: list[Person]
    ai: AISettings = AISettings()
    # module id -> module settings; a module runs only if present and enabled is not false
    modules: dict[str, dict[str, Any]] = {}

    @field_validator("people")
    @classmethod
    def _unique_people(cls, v: list[Person]) -> list[Person]:
        ids = [p.id for p in v]
        if len(ids) != len(set(ids)):
            raise ValueError("person ids must be unique")
        if not any(p.role == "admin" for p in v):
            raise ValueError("at least one person needs role: admin")
        return v

    def person(self, pid: str) -> Person | None:
        return next((p for p in self.people if p.id == pid), None)

    def enabled_modules(self) -> list[str]:
        return [m for m, s in self.modules.items() if (s or {}).get("enabled", True)]


def load_config(path: str | Path | None = None) -> Config:
    path = Path(path or os.getenv("CONFIG_FILE", "config.yaml"))
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Copy config.example.yaml to config.yaml and adjust it.")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return Config.model_validate(data)


def secret(name: str, default: str = "") -> str:
    """Read a secret from the environment (.env is loaded at startup)."""
    return os.getenv(name, default)


def data_dir() -> Path:
    d = Path(os.getenv("DATA_DIR", "data"))
    d.mkdir(parents=True, exist_ok=True)
    return d

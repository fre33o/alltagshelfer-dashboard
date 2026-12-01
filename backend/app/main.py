"""Alltagshelfer-Dashboard backend: core app + module loader.

Start locally:  uvicorn app.main:app --port 8787   (from the backend/ folder)
"""
from __future__ import annotations

import importlib
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .core import auth
from .core.ai import AI
from .core.config import Config, Language, Person, data_dir, load_config, secret
from .core.module import AppContext, Module

log = logging.getLogger("app")

# order in which tiles appear on the home screen
MODULE_ORDER = ["weather", "calendar", "shopping", "notes", "briefing", "chat", "voice"]


class LanguageIn(BaseModel):
    language: Language


def _load_modules(ctx: AppContext) -> dict[str, Module]:
    loaded: dict[str, Module] = {}
    for mid in ctx.config.enabled_modules():
        try:
            pkg = importlib.import_module(f"app.modules.{mid}")
        except ModuleNotFoundError as e:
            raise RuntimeError(f"config.yaml enables unknown module '{mid}'") from e
        settings = ctx.config.modules.get(mid) or {}
        loaded[mid] = pkg.setup(ctx, settings)
    return loaded


def create_app(config: Config | None = None) -> FastAPI:
    load_dotenv()
    config = config or load_config()
    session_secret = secret("SESSION_SECRET")
    if len(session_secret) < 32:
        raise RuntimeError("SESSION_SECRET missing or shorter than 32 characters (see .env.example)")

    http = httpx.AsyncClient(timeout=20, headers={"user-agent": "Alltagshelfer-Dashboard"})
    ctx = AppContext(config=config, http=http, data_dir=data_dir())
    ctx.modules = _load_modules(ctx)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        for m in ctx.modules.values():
            if m.on_startup:
                await m.on_startup()
        yield
        for m in ctx.modules.values():
            if m.on_shutdown:
                await m.on_shutdown()
        await http.aclose()

    app = FastAPI(title="Alltagshelfer-Dashboard", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.state.config = config
    app.state.ctx = ctx
    app.state.session_secret = session_secret
    secure = os.getenv("COOKIE_SECURE", "auto").lower()
    app.state.cookie_secure = True if secure == "true" else False if secure == "false" else "auto"
    app.state.trust_proxy = os.getenv("TRUST_PROXY", "false").lower() == "true"
    app.state.ai = AI(config.ai, secret("AI_API_KEY"), http)

    app.include_router(auth.router)
    for m in ctx.modules.values():
        if m.router:
            app.include_router(m.router)

    @app.get("/api/health")
    def health():
        return {"ok": True}

    @app.get("/api/me")
    def me(request: Request, person: Person = Depends(auth.current_person)):
        mods = [m for m in MODULE_ORDER if m in ctx.modules and person.may_use(m)]
        mods += [m for m in ctx.modules if m not in mods and person.may_use(m)]
        return {
            "id": person.id, "name": person.name, "role": person.role, "color": person.color,
            "language": person.language or config.household.language,
            "household": config.household.name, "modules": mods,
            "ai": request.app.state.ai.available,
        }

    @app.put("/api/me/language")
    def set_language(body: LanguageIn, person: Person = Depends(auth.current_person)):
        # kept in memory only; the frontend also remembers it. Permanent default: config.yaml
        person.language = body.language
        return {"ok": True}

    _serve_frontend(app)
    return app


def _serve_frontend(app: FastAPI) -> None:
    """Optional: serve the built frontend (STATIC_DIR=../frontend/build) so one process is enough.
    In docker-compose, Caddy serves the frontend instead."""
    static = os.getenv("STATIC_DIR")
    if not static or not Path(static, "index.html").exists():
        return
    root = Path(static).resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "not_found")
        f = (root / path).resolve()
        if path and f.is_file() and root in f.parents:
            return FileResponse(f)
        return FileResponse(root / "index.html", headers={"cache-control": "no-cache"})


def _app_or_none():
    # allow "import app.main" in tests without a config.yaml
    if os.getenv("ALLTAGSHELFER_NO_AUTOAPP"):
        return None
    return create_app()


app = _app_or_none()

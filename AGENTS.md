# AGENTS.md: instructions for AI coding assistants

This file is read by AI coding tools (Claude Code, Codex, opencode, Cursor, Aider, ...).
Reply to the user in the language they write in (German or English).

## What this is

Alltagshelfer-Dashboard: a self-hosted household dashboard as a phone web app (PWA).
Modules: weather, calendar + reminders (CalDAV), shopping lists, notes, daily briefing, AI chat, voice (optional).
Every household adapts it to its own needs, usually with the help of an AI assistant like you.

## Layout

```
backend/            Python 3.12+, FastAPI
  app/main.py       app factory, module loader, /api/me
  app/core/         config.py (config.yaml), auth.py (login, roles), ai.py (AI providers), module.py (module contract)
  app/modules/<id>/ one package per module, each exposes setup(ctx, settings) -> Module
  app/modules/_template/  copy this to start a new module
  tests/            pytest, one file per area
frontend/           SvelteKit 3 + Svelte 5 (runes), static single page app
  src/lib/modules/<id>/   Tile.svelte (home screen) + helpers; registry in src/lib/modules/index.ts
  src/routes/<id>/        pages of a module
  src/lib/i18n/de.ts, en.ts   all UI texts, both languages
  src/lib/theme.css   design tokens (colours, radius, font); components use only these variables
config.example.yaml personal settings (copied to config.yaml, never committed)
.env.example        secrets (copied to .env, never committed)
docs/de, docs/en    user documentation
```

## Commands

- Backend tests: `cd backend && python -m pytest -q`
- Frontend type check + build: `cd frontend && npm run check && npm run build`
- Everything incl. privacy scan: `sh scripts/check.sh`
- Run locally: see docs/en/setup.md ("Run without Docker")

Always run the checks after a change and fix what fails before you report success.

## Rules

1. **No personal data in the repository.** Names, addresses, towns, coordinates of homes, e-mail addresses,
   phone numbers, IPs, API keys and passwords belong only in `config.yaml` or `.env` (both git-ignored).
   Examples and tests use invented data (Alex, Sam, Berlin centre). Run `sh scripts/privacy-check.sh` before committing.
2. **New feature = new module.** Copy `backend/app/modules/_template`, follow the checklist in its docstring
   and docs/en/modules.md. Do not put feature code into `app/main.py` or `app/core/`.
3. **Both languages.** Every new UI text goes into `de.ts` AND `en.ts` (the type check fails otherwise).
   Backend texts that reach the user (briefing lines) get a German and an English variant.
4. **Only theme variables** from `theme.css` in components, no fixed colours. Touch targets at least 44 px.
5. **Permissions:** every module route depends on `require_module("<id>")`; admin-only things on `require_admin`.
6. **Secrets** are read with `app.core.config.secret("NAME")` and documented in `.env.example`.
7. **External services:** prefer free services without API keys or self-hosted ones; respect their usage rules
   (set a User-Agent, cache results). Document new services in the module docstring.
8. **Tests:** each module has tests in `backend/tests/`. External HTTP calls are mocked (see tests/test_ai.py).
9. Keep the code simple and readable; comments explain *why*, not *what*.

## Module contract (short)

```python
def setup(ctx: AppContext, settings: dict) -> Module:
    router = APIRouter(prefix="/api/<id>")      # HTTP endpoints
    tools = [Tool(name, description, json_schema, handler)]   # functions the AI chat may call
    async def briefing(person, lang) -> str | None: ...       # one line for the daily briefing
    return Module(id="<id>", router=router, tools=tools, briefing=briefing)
```

Enable it in `config.yaml` under `modules: {<id>: {...settings}}` and add a tile in the frontend registry.

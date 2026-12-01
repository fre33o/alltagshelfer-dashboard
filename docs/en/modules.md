# Writing a module

A module is one feature: a backend package and (usually) a tile plus a page in the frontend.

## Backend

1. Copy `backend/app/modules/_template` to `backend/app/modules/<id>` (`<id>`: lower case, e.g. `waste`).
2. In `__init__.py` set `MODULE_ID = "<id>"` and write `setup(ctx, settings)`:
   - `settings` = the block `modules.<id>` from `config.yaml`
   - `ctx.http` = shared async HTTP client, `ctx.data_dir` = folder for your files,
     `ctx.config` = the whole config (household, people)
   - routes under `/api/<id>`, each with `Depends(require_module("<id>"))`
   - optional `tools` (the AI chat can call them) and `briefing(person, lang)` (one line, German and English)
3. Enable it in `config.yaml`: `modules: { <id>: { ...your settings } }`
4. Tests in `backend/tests/test_<id>.py`. Mock external HTTP calls (`httpx.MockTransport`).

## Frontend

1. `frontend/src/lib/modules/<id>/Tile.svelte`: the card on the home screen (loads its own data with `api.get`).
2. Register it in `frontend/src/lib/modules/index.ts`.
3. Optional page: `frontend/src/routes/<id>/+page.svelte` with `PageHeader`.
4. Texts: add keys to `src/lib/i18n/de.ts` **and** `en.ts`, use `t('key')`.
5. Only colours from `src/lib/theme.css`.

## Check

`sh scripts/check.sh` runs the backend tests, the frontend type check and build, and the privacy scan.

## Tile order

The home screen shows modules in the order of `MODULE_ORDER` in `backend/app/main.py`, unknown ones after that.

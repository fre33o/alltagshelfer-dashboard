# Setup

## 1. Configuration

```sh
cp config.example.yaml config.yaml
cp .env.example .env
```

**`.env`** (secrets):
- `SESSION_SECRET`: random, at least 32 characters: `python -c "import secrets; print(secrets.token_urlsafe(48))"`
- `AI_API_KEY`: key of your AI provider (empty = no chat/AI briefing; not needed for local Ollama)
- `CALDAV_USER` / `CALDAV_PASSWORD`: login for the calendar server

**`config.yaml`** (everything personal):
- `household`: name, default language (`de`/`en`), time zone
- `people`: one entry per person. `password_hash` comes from `docker compose run --rm backend python -m app.hash_password`
  (without Docker: `pip install -r backend/requirements.txt`, then `cd backend && python -m app.hash_password`).
  `role: admin` may do everything, `modules: [calendar, shopping]` limits what a person sees.
- `ai`: `provider: anthropic` (Claude) or `provider: openai` for any OpenAI-compatible API
  (OpenAI, OpenRouter, DeepSeek, local Ollama with `base_url: http://ollama:11434/v1`).
- `modules`: only modules listed here are active. Remove a block to switch a module off,
  or set `enabled: false`.

Weather places: use coordinates of a public spot near you (town centre), not your exact address.

## 2a. Run with Docker (recommended)

```sh
mkdir -p data/app data/radicale data/caddy   # the backend container runs as uid 1000; on Linux: sudo chown 1000 data/app if needed
docker compose up -d --build
```

- App: `http://<server>:8080` (port via `HTTP_PORT` in `.env`)
- Data: `data/` (calendar, shopping lists, notes): back this folder up.
- Update: `git pull && docker compose up -d --build`

Works on amd64 and arm64 (Raspberry Pi 4/5).

## 2b. Run without Docker

Needs Python 3.12+ and Node 20+.

```sh
# calendar server (in its own terminal)
pip install radicale
python -m radicale --server-hosts 127.0.0.1:5232 --storage-filesystem-folder ./data/radicale --auth-type none

# backend
cd backend
pip install -r requirements.txt
# in config.yaml: calendar url http://127.0.0.1:5232/household/
cd ../frontend && npm install && npm run build && cd ../backend
CONFIG_FILE=../config.yaml DATA_DIR=../data STATIC_DIR=../frontend/build uvicorn app.main:app --port 8787
```

Open `http://localhost:8787`. On Windows set the variables with `set NAME=value` (cmd) or `$env:NAME="value"` (PowerShell).

For frontend development: `cd frontend && npm run dev` (port 5173, forwards `/api` to 8787).

## 3. Calendar on the phone

Radicale in docker-compose is only reachable inside the private Docker network. To sync with a phone
calendar app (DAVx5 on Android, built-in on iOS):

1. In `deploy/radicale/config` set `[auth] type = htpasswd`, `htpasswd_filename = /data/users`,
   `htpasswd_encryption = bcrypt` and create `data/radicale/users` (e.g. with `htpasswd -B`).
2. Make Radicale reachable over HTTPS (e.g. a second site in the Caddyfile or via Tailscale).
3. In the phone app use `https://<server>/` with the user from `CALDAV_USER`.

Existing calendars can be imported as `.ics` files with any CalDAV app.

## 4. Install on the phone

Open the app in the phone browser over HTTPS, then "Add to home screen" / "Install app".

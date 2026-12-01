# Einrichten

## 1. Konfiguration

```sh
cp config.example.yaml config.yaml
cp .env.example .env
```

**`.env`** (Geheimnisse):
- `SESSION_SECRET`: zufällig, mindestens 32 Zeichen: `python -c "import secrets; print(secrets.token_urlsafe(48))"`
- `AI_API_KEY`: Schlüssel deines KI-Anbieters (leer = kein Chat, Briefing ohne KI; für lokales Ollama nicht nötig)
- `CALDAV_USER` / `CALDAV_PASSWORD`: Zugang zum Kalender-Server

**`config.yaml`** (alles Persönliche):
- `household`: Name, Standardsprache (`de`/`en`), Zeitzone
- `people`: ein Eintrag pro Person. `password_hash` erzeugst du mit `docker compose run --rm backend python -m app.hash_password`
  (ohne Docker: `pip install -r backend/requirements.txt`, dann `cd backend && python -m app.hash_password`).
  `role: admin` darf alles, `modules: [calendar, shopping]` legt fest, was eine Person sieht.
- `ai`: `provider: anthropic` (Claude) oder `provider: openai` für jede OpenAI-kompatible Schnittstelle
  (OpenAI, OpenRouter, DeepSeek, lokales Ollama mit `base_url: http://ollama:11434/v1`).
- `modules`: Nur hier aufgeführte Bausteine sind aktiv. Block löschen = Baustein aus, oder `enabled: false`.

Wetterorte: Koordinaten eines öffentlichen Ortes in der Nähe (Ortsmitte), nicht die eigene Adresse.

## 2a. Mit Docker starten (empfohlen)

```sh
mkdir -p data/app data/radicale data/caddy   # das Backend läuft als uid 1000; unter Linux ggf. sudo chown 1000 data/app
docker compose up -d --build
```

- App: `http://<server>:8080` (Port über `HTTP_PORT` in `.env`)
- Daten: `data/` (Kalender, Einkaufslisten, Notizen). Diesen Ordner sichern.
- Aktualisieren: `git pull && docker compose up -d --build`

Läuft auf amd64 und arm64 (Raspberry Pi 4/5).

## 2b. Ohne Docker starten

Braucht Python 3.12+ und Node 20+.

```sh
# Kalender-Server (eigenes Terminal)
pip install radicale
python -m radicale --server-hosts 127.0.0.1:5232 --storage-filesystem-folder ./data/radicale --auth-type none

# Backend
cd backend
pip install -r requirements.txt
# in config.yaml: Kalender-url http://127.0.0.1:5232/household/
cd ../frontend && npm install && npm run build && cd ../backend
CONFIG_FILE=../config.yaml DATA_DIR=../data STATIC_DIR=../frontend/build uvicorn app.main:app --port 8787
```

Dann `http://localhost:8787` öffnen. Unter Windows Variablen mit `set NAME=wert` (cmd) oder `$env:NAME="wert"` (PowerShell) setzen.

Zum Entwickeln am Frontend: `cd frontend && npm run dev` (Port 5173, leitet `/api` an 8787 weiter).

## 3. Kalender aufs Handy

Radicale ist im docker-compose nur im internen Docker-Netz erreichbar. Für den Abgleich mit einer
Kalender-App (DAVx5 unter Android, unter iOS eingebaut):

1. In `deploy/radicale/config` `[auth] type = htpasswd`, `htpasswd_filename = /data/users`,
   `htpasswd_encryption = bcrypt` setzen und `data/radicale/users` anlegen (z. B. mit `htpasswd -B`).
2. Radicale per HTTPS erreichbar machen (z. B. zweite Seite im Caddyfile oder über Tailscale).
3. In der Handy-App `https://<server>/` mit dem Benutzer aus `CALDAV_USER` eintragen.

Bestehende Kalender lassen sich als `.ics`-Datei mit jeder CalDAV-App importieren.

## 4. Aufs Handy legen

App im Handy-Browser über HTTPS öffnen, dann "Zum Startbildschirm hinzufügen" bzw. "App installieren".

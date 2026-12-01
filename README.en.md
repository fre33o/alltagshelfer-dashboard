# Alltagshelfer-Dashboard

[Deutsch](README.md) · **English**

*"Alltagshelfer" is German for "everyday helper".*

A self-hosted household dashboard: a phone web app with weather, calendar and reminders, shopping lists, notes, a daily briefing and an AI assistant that adds events and fills lists for you. It runs on your own computer, Raspberry Pi or NAS.

The project is made to be **customised with your own AI**, e.g. Claude Code, Codex, opencode or Cursor. [`AGENTS.md`](AGENTS.md) explains the structure and the rules, and with the module template your AI can reliably add features of its own.

<p>
<img src="docs/screenshots/home-en.png" width="240" alt="Home screen">
<img src="docs/screenshots/shopping.png" width="240" alt="Shopping list">
<img src="docs/screenshots/calendar-new.png" width="240" alt="New event">
</p>

*Screenshots with invented data.*

## Features

| Module | What it does |
|---|---|
| Weather | Now, 24 hours, 7 days for several places (Open-Meteo, no API key) |
| Calendar | Events and reminders with repeat rules, several coloured calendars, phone sync via CalDAV (Radicale included) |
| Shopping | Shared and private lists, items sorted by your route through the store, "recently bought" to re-add quickly |
| Notes | Quick notes as one Markdown file per person (optionally inside your Obsidian vault) |
| Briefing | A short summary of the day from all modules |
| Assistant | AI chat that adds events, fills shopping lists, saves notes. Claude, any OpenAI-compatible provider, or local with Ollama |
| Voice (optional) | Speech input with whisper.cpp and read-aloud with Piper, both local |

Several people with roles (admin/member) and their own module selection. German and English UI with a switch, light and dark mode, installable on the phone.

## Quick start with Docker

```sh
git clone <this repo> alltagshelfer && cd alltagshelfer
cp config.example.yaml config.yaml     # household, people, places, calendars
cp .env.example .env                   # SESSION_SECRET and optionally AI_API_KEY
mkdir -p data/app data/radicale data/caddy
docker compose build
docker compose run --rm backend python -m app.hash_password   # password hash per person for config.yaml
docker compose up -d
```

Open `http://<your-server>:8080` (fine for a first test in your home network). Phones need HTTPS (e.g. Tailscale or your own domain): see [docs/en/access.md](docs/en/access.md).

Details, including running without Docker: [docs/en/setup.md](docs/en/setup.md).

## Customise it with your AI

1. Open the folder in your AI tool; it reads `AGENTS.md` / `CLAUDE.md` automatically.
2. Say what you want, e.g. *"Build a module 'waste collection' that shows the dates from this ICS URL on the home screen."*
3. The AI copies `backend/app/modules/_template`, writes tests and runs `sh scripts/check.sh`.

Ready-made prompts: [docs/en/recipes.md](docs/en/recipes.md). Ideas for modules of your own (e.g. train departures): [docs/ideas/](docs/ideas/).

## Privacy

- All data stays on your server (`data/`): calendar, lists, notes.
- Only chat messages and a short briefing summary go to the AI provider. Without `AI_API_KEY` nothing leaves the server; with Ollama the AI is local too.
- Weather comes from Open-Meteo (only the coordinates from `config.yaml` are sent).
- Personal settings live only in `config.yaml` and `.env`, both git-ignored.

## License

MIT, see [LICENSE](LICENSE). Font: Manrope (SIL Open Font License). Icons are the device's emoji.

# Alltagshelfer-Dashboard

**Deutsch** · [English](README.en.md)

Ein Dashboard für den Haushalt, das du selbst betreibst: eine Web-App fürs Handy mit Wetter, Kalender und Erinnerungen, Einkaufslisten, Notizen, einem täglichen Briefing und einem KI-Assistenten, der Termine einträgt und Listen füllt. Alles läuft auf deinem eigenen Rechner, Raspberry Pi oder NAS.

Das Projekt ist dafür gedacht, **mit deiner eigenen KI angepasst zu werden**, z. B. mit Claude Code, Codex, opencode oder Cursor. In [`AGENTS.md`](AGENTS.md) steht, wie der Code aufgebaut ist und welche Regeln gelten. Mit der Vorlage für neue Bausteine baut deine KI zuverlässig eigene Funktionen dazu.

<p>
<img src="docs/screenshots/home.png" width="240" alt="Startseite">
<img src="docs/screenshots/shopping.png" width="240" alt="Einkaufsliste">
<img src="docs/screenshots/calendar-new.png" width="240" alt="Neuer Termin">
</p>

*Bildschirmfotos mit erfundenen Daten.*

## Was drin ist

| Baustein | Was er kann |
|---|---|
| Wetter | Jetzt, 24 Stunden, 7 Tage für mehrere Orte (Open-Meteo, ohne API-Key) |
| Kalender | Termine und Erinnerungen mit Wiederholung, mehrere farbige Kalender, Sync mit dem Handy über CalDAV (Radicale ist dabei) |
| Einkauf | Gemeinsame und private Listen, Artikel nach Laufweg im Laden sortiert, "zuletzt gekauft" zum schnellen Wiederhinzufügen |
| Notizen | Schnelle Notizen als Markdown-Datei pro Person (auf Wunsch direkt in deinem Obsidian-Vault) |
| Briefing | Kurze Zusammenfassung des Tages aus allen Bausteinen |
| Assistent | KI-Chat, der Termine einträgt, Einkaufslisten füllt, Notizen speichert. Claude, OpenAI-kompatible Anbieter oder lokal mit Ollama |
| Sprache (optional) | Spracheingabe mit whisper.cpp und Vorlesen mit Piper, beides lokal |

Dazu kommen mehrere Personen mit Rollen (Admin/Mitglied) und eigenen Bausteinen. Die Oberfläche gibt es auf Deutsch und Englisch zum Umschalten, mit hellem und dunklem Modus. Man kann sie als App aufs Handy legen.

## Schnellstart mit Docker

```sh
git clone <dieses Repo> alltagshelfer && cd alltagshelfer
cp config.example.yaml config.yaml     # Haushalt, Personen, Orte, Kalender anpassen
cp .env.example .env                   # SESSION_SECRET und ggf. AI_API_KEY eintragen
mkdir -p data/app data/radicale data/caddy
docker compose build
docker compose run --rm backend python -m app.hash_password   # Passwort-Hash je Person für config.yaml
docker compose up -d
```

Danach läuft die App unter `http://<dein-server>:8080` (zum ersten Test im Heimnetz). Für das Handy brauchst du HTTPS, z. B. über Tailscale oder eine eigene Domain. Wie das geht, steht in [docs/de/zugang.md](docs/de/zugang.md).

Ausführlich: [docs/de/einrichten.md](docs/de/einrichten.md), auch ohne Docker.

## Mit deiner KI anpassen

1. Öffne den Ordner in deinem KI-Werkzeug. Es liest `AGENTS.md` bzw. `CLAUDE.md` automatisch.
2. Sag, was du willst, z. B.: *"Baue ein Modul Müllabfuhr, das die Termine aus dieser ICS-Adresse auf der Startseite zeigt."*
3. Die KI kopiert die Vorlage `backend/app/modules/_template`, schreibt Tests und prüft alles mit `sh scripts/check.sh`.

Fertige Aufträge zum Kopieren findest du in [docs/de/rezepte.md](docs/de/rezepte.md), Ideen für eigene Bausteine (z. B. Bahn-Abfahrten) in [docs/ideas/](docs/ideas/).

## Datenschutz

- Alle Daten bleiben auf deinem Server: Kalender, Listen und Notizen liegen in `data/`.
- An die KI gehen nur Chat-Nachrichten und für das Briefing eine kurze Zusammenfassung. Ohne `AI_API_KEY` geht gar nichts nach außen, mit Ollama bleibt auch die KI lokal.
- Das Wetter kommt von Open-Meteo. Dabei werden nur die Koordinaten aus `config.yaml` übermittelt.
- Persönliches gehört nur in `config.yaml` und `.env`, beide sind in `.gitignore`.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Die Schrift Manrope steht unter der SIL Open Font License. Symbole sind Emoji des jeweiligen Geräts.

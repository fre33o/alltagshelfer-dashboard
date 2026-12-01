# Zugriff vom Handy (HTTPS)

Handys brauchen HTTPS, damit sich die App installieren lässt und das Mikrofon funktioniert. Zwei übliche Wege:

## A. Tailscale (am einfachsten, nichts offen im Internet)

1. Tailscale auf dem Server und jedem Handy installieren, mit demselben Konto anmelden.
2. Auf dem Server: `tailscale serve --bg 8080`
3. Auf dem Handy `https://<servername>.<dein-tailnet>.ts.net` öffnen.

Nur Geräte in deinem Tailnet erreichen das Dashboard. Tailscale verschlüsselt die Verbindung. Mit `COOKIE_SECURE=true` in `.env` ist das Login-Cookie zusätzlich als Secure markiert.

## B. Eigene Domain mit automatischem Zertifikat

1. Einen DNS-Namen (z. B. `home.example.org`) auf deinen Server zeigen lassen, Ports 80 und 443 weiterleiten.
2. In `.env`: `SITE_ADDRESS=home.example.org`
3. In `docker-compose.yml` beim Dienst `web` `80:80` und `443:443` freigeben.
4. `docker compose up -d`. Caddy holt das Zertifikat selbst.

Das Dashboard ist dann aus dem Internet erreichbar. Nutze starke Passwörter. Fehlversuche beim Login
werden gebremst (5 Versuche pro 10 Minuten und Adresse). Halte das System aktuell.

## Sicherheit

- Im Haushalt vertraut man sich: Wer einen Baustein nutzen darf, kann gemeinsame Listen und alle Kalender
  ändern (auch eine gemeinsame Liste privat machen oder löschen). Mit `modules:` in config.yaml begrenzt du, was jemand sieht.
- Eine Anmeldung gilt 90 Tage. Abmelden macht ein gestohlenes Cookie nicht ungültig. Wer `SESSION_SECRET`
  ändert, meldet sofort alle ab.

- Nie ohne Login betreiben, Radicale nie ohne htpasswd ins Netz stellen.
- `SESSION_SECRET` geheim halten. Wer es ändert, meldet alle ab.
- `data/` und `config.yaml` sichern.

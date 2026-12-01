# Access from the phone (HTTPS)

Phones need HTTPS for installing the app and for the microphone. Two common ways:

## A. Tailscale (simplest, nothing exposed to the internet)

1. Install Tailscale on the server and on every phone, log in with the same account.
2. On the server: `tailscale serve --bg 8080`
3. Open `https://<server-name>.<your-tailnet>.ts.net` on the phone.

Only devices in your tailnet can reach the dashboard. Tailscale encrypts the connection; with `COOKIE_SECURE=true` in `.env` the login cookie is also marked Secure.

## B. Own domain with automatic certificates

1. Point a DNS name (e.g. `home.example.org`) to your server and forward ports 80 and 443.
2. In `.env`: `SITE_ADDRESS=home.example.org`
3. In `docker-compose.yml` publish `80:80` and `443:443` for the `web` service.
4. `docker compose up -d`: Caddy fetches the certificate itself.

The dashboard is then reachable from the internet. Use strong passwords; failed logins are
rate limited (5 attempts per 10 minutes per address). Keep the system updated.

## Security notes

- Everyone in the household is trusted: every person with a module can change shared lists and all
  calendars (also make a shared list private or delete it). Use `modules:` in config.yaml to limit what someone sees.
- A login stays valid for 90 days. Sign out does not invalidate a stolen cookie; changing `SESSION_SECRET`
  logs everyone out immediately.

- Never run without a login in front, never publish Radicale without htpasswd.
- `SESSION_SECRET` must stay secret; changing it logs everyone out.
- Back up `data/` and `config.yaml`.

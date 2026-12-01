# Einen Baustein (Modul) schreiben

Ein Modul ist eine Funktion: ein Backend-Paket und meist eine Kachel plus Seite im Frontend.

## Backend

1. `backend/app/modules/_template` nach `backend/app/modules/<id>` kopieren (`<id>`: klein geschrieben, z. B. `muell`).
2. In `__init__.py` `MODULE_ID = "<id>"` setzen und `setup(ctx, settings)` schreiben:
   - `settings` = der Block `modules.<id>` aus `config.yaml`
   - `ctx.http` = gemeinsamer HTTP-Client, `ctx.data_dir` = Ordner für eigene Dateien,
     `ctx.config` = gesamte Konfiguration (Haushalt, Personen)
   - Routen unter `/api/<id>`, jede mit `Depends(require_module("<id>"))`
   - optional `tools` (der KI-Chat kann sie aufrufen) und `briefing(person, lang)` (eine Zeile, deutsch und englisch)
3. In `config.yaml` einschalten: `modules: { <id>: { ...Einstellungen } }`
4. Tests in `backend/tests/test_<id>.py`. Externe HTTP-Aufrufe simulieren (`httpx.MockTransport`).

## Frontend

1. `frontend/src/lib/modules/<id>/Tile.svelte`: die Karte auf der Startseite (lädt ihre Daten selbst mit `api.get`).
2. In `frontend/src/lib/modules/index.ts` eintragen.
3. Optional eine Seite: `frontend/src/routes/<id>/+page.svelte` mit `PageHeader`.
4. Texte: Schlüssel in `src/lib/i18n/de.ts` **und** `en.ts`, im Code `t('schluessel')`.
5. Nur Farben aus `src/lib/theme.css`.

## Prüfen

`sh scripts/check.sh` führt Backend-Tests, Typprüfung, Build und den Datenschutz-Scan aus.

## Reihenfolge der Kacheln

Die Startseite zeigt die Module in der Reihenfolge von `MODULE_ORDER` in `backend/app/main.py`, unbekannte dahinter.

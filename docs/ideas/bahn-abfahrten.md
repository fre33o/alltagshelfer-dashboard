# Idee: Bahn-Abfahrten

*Nicht im Paket enthalten. Wer das möchte, baut es mit der eigenen KI nach (Auftrag unten).*

## Was die Kachel kann

- Zwei feste Strecken, z. B. "Hin" (Wohnort zur Arbeit) und "Rück", nebeneinander auf der Startseite
- Je Strecke die nächsten Abfahrten mit Verspätung, Gleis, Gleiswechsel und Ausfällen
- Tippen öffnet eine Seite mit mehr Abfahrten, Zwischenhalten und Meldungen (Ersatzverkehr, Bauarbeiten)
- Nur Züge, die wirklich über das Ziel fahren (Filter über die Fahrtroute), Ersatzbusse eingeschlossen

## Mögliche Datenquellen

| Quelle | Hinweis |
|---|---|
| db-rest (selbst gehostet, Docker) | Open-Source-Schnittstelle zu den DB-Daten, eigene Instanz = keine fremde Last |
| db-infoscreen (selbst gehostet) | Open-Source-Abfahrtstafel mit JSON-Ausgabe |
| öffentliche Instanzen dieser Projekte | bequem, aber private Projekte mit begrenzter Kapazität: Nutzungsregeln lesen, sparsam abfragen, eigenen User-Agent setzen |
| Transitous | gemeinschaftlicher, europaweiter Fahrplandienst, Nutzungsregeln beachten |
| APIs von Verkehrsverbünden | oft offizielle Schnittstellen mit Schlüssel, je nach Region |

Vor dem Einbau die Nutzungsbedingungen der gewählten Quelle prüfen und Ergebnisse 30 bis 60 Sekunden zwischenspeichern.

## Auftrag für deine KI

> Baue ein Modul `trains` nach docs/ideas/bahn-abfahrten.md. Einstellungen in config.yaml:
> `source_url` (eine db-rest-Instanz), `routes: [{id: hin, name: Hin, from: <Bahnhof>, to: <Ziel>}, ...]`.
> Backend: /api/trains (alle Strecken, je 3 Abfahrten) und /api/trains/{id} (Detail), 45 Sekunden Cache,
> eigener User-Agent. Nur Fahrten, deren Halte das Ziel enthalten. Kachel mit beiden Strecken nebeneinander,
> Detailseite mit Verspätung, Gleis, Zwischenhalten, Meldungen. Texte deutsch und englisch, Tests mit
> simulierten Antworten, danach scripts/check.sh.

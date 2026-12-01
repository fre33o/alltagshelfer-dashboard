# Rezepte: Aufträge für deine KI

Einen Auftrag in dein KI-Werkzeug kopieren (im Ordner dieses Repos geöffnet). Es liest zuerst AGENTS.md.

**Müllabfuhr-Termine**
> Baue ein Modul `waste`, das einmal am Tag den ICS-Kalender unter <URL> liest, die nächsten drei
> Abholtermine als Kachel auf der Startseite zeigt und die Abholung von morgen ins Briefing schreibt.
> Einstellungen in config.yaml. HTTP-Aufruf in den Tests simulieren, scripts/check.sh ausführen.

**Andere Wetterquelle**
> Ergänze im Wetter-Modul eine Einstellung `source: brightsky`, die die Bright-Sky-API (DWD-Daten,
> nur Deutschland) statt Open-Meteo nutzt. Gleiche Antwortform, mit Tests.

**Eigene Farben**
> Stelle das Design auf einen warmen Grünton als Akzent und etwas rundere Karten um. Nur theme.css ändern.

**Weitere Sprache**
> Ergänze Französisch als dritte Sprache: fr.ts mit allen Schlüsseln, Umschalter auf der Startseite und beim Login.

**Geburtstage auf der Startseite**
> Zeige Geburtstage aus dem Kalender `birthdays` (ganztägig, jährlich) mit Alter, wenn das Geburtsjahr in der Beschreibung steht.

**Bahn-Abfahrten**
> Lies docs/ideas/bahn-abfahrten.md und baue das dort beschriebene Modul.

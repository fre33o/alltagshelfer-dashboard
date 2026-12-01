# Idea: train departures

*Not included. If you want it, let your AI build it (prompt below).*

## What the tile does

- Two fixed routes, e.g. "to work" and "home", side by side on the home screen
- Next departures per route with delay, platform, platform changes and cancellations
- Tap for a page with more departures, intermediate stops and messages (replacement buses, works)
- Only trains that really go to the destination (filter by the trip's stops), replacement buses included

## Possible data sources

| Source | Note |
|---|---|
| db-rest (self-hosted, Docker) | open source API for Deutsche Bahn data; your own instance puts no load on others |
| db-infoscreen (self-hosted) | open source departure board with JSON output |
| public instances of these projects | convenient, but private projects with limited capacity: read their rules, poll sparingly, set a User-Agent |
| Transitous | community-run Europe-wide routing service, respect its usage policy |
| transport authority APIs | often official APIs with a key, depending on region or country |

Check the terms of the source before building and cache results for 30 to 60 seconds.

## Prompt for your AI

> Build a module `trains` as described in docs/ideas/train-departures.md. Settings in config.yaml:
> `source_url` (a db-rest instance), `routes: [{id: out, name: To work, from: <station>, to: <destination>}, ...]`.
> Backend: /api/trains (all routes, 3 departures each) and /api/trains/{id} (detail), 45 s cache, own User-Agent.
> Only trips whose stops include the destination. Tile with both routes side by side, detail page with delay,
> platform, stops, messages. Texts in German and English, tests with mocked responses, then run scripts/check.sh.

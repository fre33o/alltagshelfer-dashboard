# Recipes: prompts for your AI

Copy a prompt into your AI coding tool (opened in this repository). It reads AGENTS.md first.

**Waste collection dates**
> Build a module `waste` that reads the ICS calendar at <URL> once a day, shows the next three
> collection dates on a home tile and adds tomorrow's collection to the briefing. Settings in config.yaml.
> Mock the HTTP call in the tests and run scripts/check.sh.

**Different weather source**
> Add an optional setting `source: brightsky` to the weather module that uses the Bright Sky API
> (DWD data, Germany only) instead of Open-Meteo. Keep the same response shape, add tests.

**Own colours**
> Change the theme to a warm green accent and slightly rounder cards. Only edit theme.css.

**A new language**
> Add French as a third UI language: fr.ts with all keys, the switch on the home screen and on the login page.

**Birthdays on the home screen**
> Show birthdays from the calendar `birthdays` (all-day, yearly) with the age, if the year of birth is in the description.

**Train departures**
> Read docs/ideas/train-departures.md and build the module described there.

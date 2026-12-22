# Forage app: instructions for Claude Code

A private learning app for identifying foraged plants and mushrooms. Read README.md first.

## Setup and running
- Use `uv` for Python and dependencies. Never use pip, venv, conda or another environment tool.
- Run: `uv run streamlit run app.py --server.port 8565 --server.headless true` (preview config:
  `.claude/launch.json`, name "forage-app").
- Keep `pyproject.toml` and `requirements.txt` in sync. Don't delete `requirements.txt`.
- Tests: `uv run pytest`. After any change to `data/species.toml`, run
  `uv run python scripts/verify_species.py` first.
- Private app: never create a GitHub repo, push, publish or deploy unless the user asks.

## Safety (the most important part)
- Every edible keeps its dangerous lookalikes, a warning sign and how to tell them apart, plus
  the "confirm with a local expert, never eat based on this app" reminders.
- Every mushroom stays "experts-only"; an edible with a deadly lookalike is never "beginner"
  (the tests enforce both).
- Never write an iNaturalist taxon ID from memory. Resolve IDs by exact scientific name and
  kingdom with `scripts/verify_species.py`. Remembered IDs were wrong three times while
  building this, including one that pointed to a toxic plant.
- Write species text in your own words, and check safety facts against reputable sources.

## Data sources
- iNaturalist API: at most 1 request a second, cached; only openly licensed photos, with credit.
- OpenStreetMap Nominatim: follow https://operations.osmfoundation.org/policies/nominatim/
  (1 request a second at most, app User-Agent with no personal details, cache, credit, no
  autocomplete, no street addresses).
- Falling Fruit: one-time download, CC BY-NC-SA; keep each spot's author/source credit.
  Downloading a new copy needs the user's OK.
- ForageMap: not used (no terms, license or API). Don't scrape any site.

## Style
- Plain language, no emojis anywhere (UI, docs, captions).

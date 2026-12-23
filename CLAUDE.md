# Forage app: instructions for Claude Code

A learning app for identifying foraged plants and mushrooms. It runs locally with saved
progress, and online (Streamlit Community Cloud, public) without saved progress; see
forage/mode.py. Read README.md first.

## Setup and running
- Use `uv` for Python and dependencies. Never use pip, venv, conda or another environment tool.
- Run: `uv run streamlit run app.py --server.port 8565 --server.headless true --server.address localhost`
  (preview config: `.claude/launch.json`, name "forage-app"). Keep `--server.address` out of
  `.streamlit/config.toml`, because Streamlit Cloud reads that file too.
- Keep `pyproject.toml` and `requirements.txt` in sync. Don't delete `requirements.txt`.
- Tests: `uv run pytest`. After any change to `data/species.toml`, run
  `uv run python scripts/verify_species.py` first.
- Pushing: two steps, each with the user's OK. `dev` first, then `main` (Streamlit Cloud deploys
  `main`). Commits use the GitHub no-reply email, not a personal one.
- Online version: nothing may depend on saved files (Community Cloud wipes them on sleep and
  restart); progress features only run locally.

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
- The look matches the MACSC Recipe Finder (`~/Downloads/macsc-recipe-finder`): light colours
  and fonts in `.streamlit/config.toml`, everything else (dark mode, text sizes, buttons, cards,
  alerts) in `forage/style.py`. The tests check the two stay in sync.
- Keep the existing side menu, and don't add other side panels (the user's choice).
- Bordered boxes use `style.card(name)` (or `danger=True` for a red outline) so they get the
  outline. Safety colours stay: red, amber and green outlines on alerts, coloured badges.
- Dark mode is painted over Streamlit's light theme with CSS, so check any new kind of widget in
  both colour modes and at all three text sizes. `:red[...]` is the only coloured text; in dark
  mode coloured text shows in the danger colour.

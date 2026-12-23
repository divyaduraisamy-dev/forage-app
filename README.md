# Forage

An app for learning to identify wild plants and mushrooms of northeastern North America,
along with their dangerous lookalikes. It teaches a few new species a day, quizzes you with
spaced review, and shows which species have been recorded near a place.

It runs two ways from the same code:

- **On your computer:** everything, including daily lessons and saved progress.
- **Online (Streamlit Community Cloud):** the library, the nearby search and practice quizzes.
  It saves nothing, because Community Cloud wipes an app's files whenever it sleeps or
  restarts. The app switches by itself: opened at `localhost` it's the full version.

**Learning tool only.** Never eat anything because of this app. Confirm every find in person
with a local expert. When in doubt, throw it out. Poison Help (US): 1-800-222-1222, or 911 in an
emergency.

## Run it

In Terminal:

```bash
cd ~/Downloads/forage-app
uv run streamlit run app.py --server.port 8565 --server.headless true --server.address localhost
```

Then open http://localhost:8565 in your browser. `--server.address localhost` keeps it to your
computer, so other devices on your network can't open it. To stop it, press Ctrl+C in Terminal.

uv installs Python and everything the app needs the first time you run it.

## What's in it

- **Today:** review what's due, learn new species (3 a day by default; change it in the
  sidebar), then a short quiz on today's new ones. Once you're done, you can practice or learn
  one more.
- **Library:** every edible species and every dangerous lookalike, one card at a time.
- **Practice:** quiz yourself on any species, without saving anything.
- **Near a place:** type a town, park or trail (or coordinates). See which species on your list
  have research-grade iNaturalist sightings nearby, whether they've been seen this month, which
  dangerous lookalikes are recorded there too, and Falling Fruit's mapped spots.
- **Progress:** learned, mastered, due, streak and accuracy.
- **Safety & sources:** the safety rules, mushroom rules, and where every piece of data comes
  from.

## How it looks

The app uses the MACSC Recipe Finder's look: black text on cream, Rubik for text and Londrina
Solid for headings, rounded buttons, and outlined cards. At the top of every page there's a
**Text size** switch (A, A+, A++) and a half-circle button that switches between light and dark.
Like the Recipe Finder, the choice lasts while the browser tab is open. Warnings keep their
meaning in both modes: red outlines for danger, amber for caution, green for right answers.

The colours and fonts are in `.streamlit/config.toml`; the dark colours and the rest of the
styling are in `forage/style.py`.

## How spaced review works

Each species you learn sits in a box. A right answer on a review day moves it up a box, so the
next review waits longer: 1, 3, 7, 14, 30, then 60 days. A wrong answer, any day, brings it back
tomorrow. Practice answers don't change the schedule, except that a miss brings a species back
tomorrow.

## Your data

- `data/progress.db`: your progress, on your computer only (not in git). Delete it to start over.
- `data/cache.db`: saved answers from iNaturalist and OpenStreetMap, so the app doesn't ask twice
  (not in git). Safe to delete.
- `data/fallingfruit/raw/`: the Falling Fruit download (not in git).
- `data/fallingfruit/spots.db`: the spots table built from it, in git so the online version has
  it too. Its license and credits are in `data/fallingfruit/NOTICE.md`.

## Changing the species list

The species, their lookalikes and all the safety text live in `data/species.toml`, with notes at
the top on each field. After any change, check the names against iNaturalist and run the tests:

```bash
uv run python scripts/verify_species.py
```

```bash
uv run pytest
```

The check script looks up every species by its exact scientific name and refuses to save if
anything doesn't match. Never type an iNaturalist ID from memory: while building this app, an ID
remembered for ramps turned out to be Jack-in-the-pulpit.

## Refreshing the Falling Fruit spots

Falling Fruit offers its whole database as a download on its data page
(https://fallingfruit.org/about/data). To refresh, put new copies of `locations.csv.bz2` and
`types.csv.bz2` in `data/fallingfruit/raw/` and rebuild the table:

```bash
uv run python -I scripts/import_fallingfruit.py data/fallingfruit/raw data/taxa.json data/fallingfruit/spots.db
```

## Data sources and their rules

- **iNaturalist** (https://api.inaturalist.org/v1/docs/): photos and research-grade sightings.
  The API is for building apps, not scraping. The app waits a second between requests (they ask
  for under 60 a minute and 10,000 a day) and caches answers. Only openly licensed photos are
  shown, each with its photographer's credit and license.
- **OpenStreetMap Nominatim** (https://operations.osmfoundation.org/policies/nominatim/): turns
  a typed place into a map point. Its rules: at most one request a second, the app names itself
  in each request, results are cached, OpenStreetMap is credited, no search-as-you-type, and no
  personal data such as home addresses (the app refuses street addresses). Its address lives in
  `settings.toml`, so it can be switched without changing code.
- **Falling Fruit** (https://fallingfruit.org/about/data): mapped trees and plants, licensed CC
  BY-NC-SA 4.0 unless a source says otherwise. Personal, non-commercial use with credit is fine.
  Each spot keeps its author and source. Falling Fruit doesn't guarantee its data.
- **USDA PLANTS** (https://plants.usda.gov): each plant card links to its USDA profile, which
  shows the states and provinces where it's recorded. `data/usda.json` comes from the Complete
  PLANTS Checklist, public U.S. government data that USDA asks to be cited (the citation is on
  the app's Safety & sources page). To refresh it with a newer checklist:
  `uv run python -I scripts/add_usda_plants.py ~/Downloads/plantlst.txt`
- **Go Botany** (Native Plant Trust) and **Wikipedia**: reference links on the cards.
- **Fonts:** Rubik and Londrina Solid (SIL Open Font License), which your browser loads from
  Google Fonts.
- **Not used:** ForageMap (no terms of use, license, API or download, so no permission to reuse
  its spots) and GBIF (not needed while iNaturalist covers sightings).

The species text was written for this app in plain language, not copied from any book or site,
and fact-checked against reputable sources (university extension services, Health Canada, Go
Botany, and the public-domain U.S. Army survival manual FM 3-05.70). Where a survival manual is
less cautious than a learning app should be, the app stays cautious. It is still a study aid, not
a field guide.

## Switching a service off without changing code

Nominatim's policy asks that an app can switch services at any time. Set these as environment
variables, or as root-level keys in the Streamlit Cloud app's Secrets box:

- `FORAGE_GEOCODER_URL`: another geocoding service address, or `""` to turn place-name search off
  (coordinates still work).
- `FORAGE_USER_AGENT`: the name the app gives itself in requests.
- `FORAGE_MODE`: `local` or `online`, to force a version.

## Project rules

- Use `uv` for everything Python (no pip, venv or conda).
- Keep `pyproject.toml` and `requirements.txt` in sync.
- No secrets are needed. If one ever is, it goes in `.streamlit/secrets.toml`, which git ignores.
- Updates reach GitHub in two steps, each with the owner's OK: the `dev` branch first, then `main`
  (which Streamlit Community Cloud deploys).

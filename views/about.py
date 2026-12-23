"""Safety & sources: the rules, where help is, and where every piece of data comes from."""

import streamlit as st

from forage import fallingfruit, geocode, ui
from forage.mode import is_online
from forage.species import catalog, taxa_checked_on, usda

cat = catalog()

st.title("Safety & sources")

st.markdown("## Safety first")
st.error(
    "**This app is a study aid, not a field guide.** Never eat a wild plant or mushroom because "
    "of anything here. Before eating anything, have a local expert confirm the ID in person.",
    icon=":material/health_and_safety:",
)
st.markdown(
    f"""
- **If someone may have eaten something poisonous (US):** call **Poison Help {ui.POISON_HELP}**
  (free, 24/7). Call **911** if they have trouble breathing, have a seizure, or collapse. Keep a
  sample of what was eaten.
- **When in doubt, throw it out.** If any feature doesn't match, it's not a match.
- **Check every lookalike, every time.** Each card puts the dangerous lookalikes first.
- **Know the place:** ask permission on private land, follow park rules (many ban picking), and
  skip roadsides, sprayed lawns, old orchards and polluted water.
- **Pick kindly:** take a little from big patches, never rare plants, and leave plenty for
  wildlife.
- **Try new foods carefully:** a small amount the first time, cooked when the card says so, and
  not if you're pregnant or have allergies the card mentions.
- **Skip the "universal edibility test"** from survival manuals for unknown plants. It's meant for
  emergencies, and a small taste of a plant like water hemlock can kill.
"""
)

st.markdown("### Mushrooms")
ui.mushroom_rules()

st.markdown("## How the app works")
st.markdown(
    f"""
- **Daily lessons:** each day teaches a few new species (you set how many in the sidebar), in
  order from beginner-friendly to experts-only. There are {len(cat.edibles)} edible species and
  {len(cat.lookalike_only)} lookalikes.
- **Quizzes:** name it from a photo (with its lookalikes as the wrong answers), spot the
  dangerous lookalike, pick the warning sign, and season questions.
- **Spaced review:** a right answer on a review day moves a species up a box, so the next review
  waits longer (1, 3, 7, 14, 30, then 60 days). A miss brings it back tomorrow.
- **Your progress** stays on your own computer, in `data/progress.db`. The online version
  (on Streamlit Community Cloud) has the library, nearby search and practice, and saves nothing.
"""
)

st.markdown("## Where the data comes from")
st.markdown(
    f"""
- **Species text:** written for this app in plain language (not copied from any book or site),
  and checked against reputable sources: university extension services, Health Canada, Go Botany,
  and the U.S. Army survival manual FM 3-05.70 (public domain). Where a survival manual is less
  cautious (pokeweed, for one), the app stays cautious. Every card links to its references.
- **Names and IDs:** each species is matched to iNaturalist by its exact scientific name by
  `scripts/verify_species.py` (last checked: {taxa_checked_on() or "never"}).
- **Photos:** [iNaturalist](https://www.inaturalist.org) research-grade observations with open
  licenses (CC0 or Creative Commons). Every photo shows its photographer's credit and license,
  and links to the observation.
- **Sightings near a place:** the [iNaturalist API](https://api.inaturalist.org/v1/docs/),
  research-grade only. The app keeps well under their limits (about one request a second,
  cached).
- **Place search:** [OpenStreetMap Nominatim]({geocode.POLICY_URL}): one search per click, never
  more than one a second, results cached, no street addresses. {geocode.ATTRIBUTION}
  ([copyright]({geocode.COPYRIGHT_URL})).
- **Mapped spots:** [Falling Fruit]({fallingfruit.DATA_PAGE}), from a one-time download
  ({fallingfruit.meta().get("downloaded", "not downloaded yet")}), licensed
  [CC BY-NC-SA 4.0]({fallingfruit.LICENSE_URL}) unless a source says otherwise. Each spot keeps
  its author and source. Falling Fruit doesn't guarantee its data.
- **USDA names and state maps:** each plant card links to its USDA PLANTS profile, which shows
  the states and provinces where it's recorded, and notes USDA's name when it differs. Citation:
  {usda()["citation"] or "USDA PLANTS (not matched yet)"}
- **Map tiles:** © OpenStreetMap contributors, © CARTO.
- **Fonts:** Rubik and Londrina Solid (SIL Open Font License), which your browser loads from
  Google Fonts.
- **Hosting:** the online version runs on Streamlit Community Cloud, which keeps its own usage
  statistics.
- **References on cards:** iNaturalist, USDA PLANTS, Go Botany (Native Plant Trust) and
  Wikipedia.
"""
)

st.markdown("### Not used")
st.markdown(
    """
- **ForageMap** (foragemap.app): it has no terms of use, data license, API or download, so
  there's no permission to reuse its spots. You can still browse it yourself.
- **GBIF:** not needed for now; iNaturalist covers sightings.
"""
)

"""Near a place: which species on your list have been recorded nearby, and mapped spots."""

import datetime as dt

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

from forage import fallingfruit, geocode, inat, style, ui
from forage.mode import is_online
from forage.species import DANGERS, DANGEROUS, MONTH_NAMES, catalog, taxa

today = dt.date.today()
month_name = MONTH_NAMES[today.month - 1]
cat = catalog()
records = taxa()
if is_online():
    learned = set()
else:
    from forage.progress import Progress

    learned = Progress().learned_ids()
RADII = [2, 5, 10, 25, 50]
SPOT_LIMIT = 400
ZOOM = {2: 13, 5: 12, 10: 11, 25: 9.5, 50: 8.5}

st.title("Near a place")
ui.safety_banner()
st.markdown(
    "See which species from your list have **research-grade sightings on iNaturalist** near a "
    "place, which dangerous lookalikes are recorded there too, and **Falling Fruit's mapped "
    "spots**."
)

if not records:
    st.error("Run `uv run python scripts/verify_species.py` first, so the app knows the iNaturalist IDs.")
    st.stop()

with style.card("search"), st.form("place-search", border=False):
    text = st.text_input(
        "Town, park or trail, or coordinates",
        placeholder="e.g. a town or state park, or 42.65, -73.75",
    )
    radius = st.select_slider("Search within", options=RADII, value=10, format_func=lambda r: f"{r} km")
    go = st.form_submit_button("Search", type="primary", icon=":material/search:")
where = (
    "Coordinates go only to this app (hosted on Streamlit Community Cloud) and, as a rounded "
    "point, to iNaturalist."
    if is_online()
    else "Coordinates never leave your computer except as a rounded point sent to iNaturalist."
)
st.caption(
    "Type a town, park or trail, not a home address. Place names are looked up with "
    f"OpenStreetMap's Nominatim, one search per click, following its "
    f"[usage policy]({geocode.POLICY_URL}). {where}"
)

if go:
    query = text.strip()
    st.session_state.pop("places", None)
    st.session_state["radius"] = radius
    coords = geocode.parse_coordinates(query)
    if not query:
        st.warning("Type a place first.")
    elif coords:
        st.session_state["places"] = [
            {"name": f"{coords[0]:.4f}, {coords[1]:.4f}", "lat": coords[0], "lng": coords[1], "source": "coordinates"}
        ]
    elif not geocode.enabled():
        st.info("Place-name search is turned off right now. Paste coordinates instead, like "
                "42.65, -73.75.")
    elif geocode.looks_like_street_address(query):
        st.warning(
            "That looks like a street address. To keep personal details private (and follow "
            "OpenStreetMap's rules), search a town, park or trail instead, or paste coordinates."
        )
    else:
        try:
            with st.spinner("Looking up the place on OpenStreetMap…"):
                found = geocode.search(query)
        except requests.RequestException as err:
            st.error(f"The place search didn't work right now ({err.__class__.__name__}). "
                     "Try again in a minute, or paste coordinates.")
            found = []
        if found:
            st.session_state["places"] = [p.__dict__ for p in found]
        elif not st.session_state.get("places"):
            st.info("No place found with that name. Try adding the state, or paste coordinates.")

places = st.session_state.get("places")
if not places:
    st.stop()

radius = st.session_state.get("radius", 10)
if len(places) > 1:
    pick = st.radio("Which place did you mean?", range(len(places)), format_func=lambda k: places[k]["name"])
else:
    pick = 0
place = places[pick]
lat, lng = place["lat"], place["lng"]
if place["source"] == "OpenStreetMap":
    st.caption(f"{place['name']} · Place search {geocode.ATTRIBUTION} · "
               f"[copyright]({geocode.COPYRIGHT_URL})")

# --- iNaturalist sightings ---------------------------------------------------------------
id_by_species = {sid: r["taxon_id"] for sid, r in records.items()}
try:
    with st.spinner("Counting research-grade sightings on iNaturalist…"):
        all_time = inat.nearby_counts(lat, lng, radius, list(id_by_species.values()))
        this_month = inat.nearby_counts(lat, lng, radius, list(id_by_species.values()), month=today.month)
except requests.RequestException as err:
    st.error(f"iNaturalist didn't answer right now ({err.__class__.__name__}). Try again in a minute.")
    st.stop()


def count(sid: str, table: dict[int, int]) -> int:
    return table.get(id_by_species.get(sid, -1), 0)


def sightings(n: int) -> str:
    return f"{n:,} sighting{'' if n == 1 else 's'}"


found = [s for s in cat.edibles if count(s.id, all_time) > 0]
found.sort(key=lambda s: (count(s.id, this_month) == 0, -count(s.id, all_time)))
seen_now = [s for s in found if count(s.id, this_month) > 0]
danger_here = sorted(
    (s for s in cat.lookalike_only if s.danger in DANGEROUS and count(s.id, all_time) > 0),
    key=lambda s: (ui.DANGER_ORDER[s.danger], -count(s.id, all_time)),
)

m1, m2, m3 = st.columns(3)
m1.metric("Edibles recorded", f"{len(found)} of {len(cat.edibles)}")
m2.metric(f"Seen in {month_name}", len(seen_now), help=f"Recorded in {month_name} in any year.")
m3.metric("Dangerous lookalikes", len(danger_here), help="Recorded in the same area.")
st.caption(
    f"Within {radius} km. A sighting means someone recorded the species there and the iNaturalist "
    "community agreed on the ID. It doesn't mean it's there now, that picking is allowed, or that "
    "what you find is safe. iNaturalist hides exact locations of sensitive species."
)

# --- map -----------------------------------------------------------------------------------
spots = fallingfruit.spots_near(lat, lng, radius, limit=SPOT_LIMIT) if fallingfruit.available() else []
layers = [
    pdk.Layer(
        "ScatterplotLayer",
        data=[{"lat": lat, "lng": lng}],
        get_position="[lng, lat]",
        get_radius=radius * 1000,
        stroked=True,
        filled=False,
        get_line_color=[164, 83, 12],
        line_width_min_pixels=2,
    )
]
if spots:
    layers.append(
        pdk.Layer(
            "ScatterplotLayer",
            data=[
                {
                    "lat": sp["lat"],
                    "lng": sp["lng"],
                    "label": f"{cat.get(sp['species_id']).name}: {sp['en_name'] or sp['scientific_name']}",
                    "access": sp["access"] or "",
                }
                for sp in spots
            ],
            get_position="[lng, lat]",
            get_radius=20,
            radius_min_pixels=4,
            get_fill_color=[63, 107, 58, 210],
            pickable=True,
        )
    )
st.pydeck_chart(
    pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(latitude=lat, longitude=lng, zoom=ZOOM[radius]),
        # Scrolling the page shouldn't zoom the map; use the + and - buttons or drag instead.
        views=[pdk.View(type="MapView", controller={"scrollZoom": False, "dragPan": True})],
        tooltip={"text": "{label}\n{access}"} if spots else None,
        map_style="dark" if style.is_dark() else "light",
    ),
    height=380,
)
st.caption("The circle shows your search area; green dots are Falling Fruit spots. Use the + and − "
           "buttons to zoom. "
           "Map © OpenStreetMap contributors, © CARTO.")

# --- edibles recorded nearby ---------------------------------------------------------------
st.markdown(f"### Edible species recorded within {radius} km")
if not found:
    st.info("None of the species on your list have research-grade sightings here yet. "
            "Try a bigger radius.")
for s in found:
    with style.card(f"found_{s.id}"):
        left, right = st.columns([2, 1])
        with left:
            st.markdown(f"**{s.name}** *({s.scientific})*  \n{ui.badges(s, s.id in learned)}")
            n_all, n_month = count(s.id, all_time), count(s.id, this_month)
            seen = f"seen in {month_name}: **{n_month}**" if n_month else f"none recorded in {month_name}"
            st.markdown(f"{sightings(n_all)} (research grade) · {seen}")
            risky = [
                (la, other)
                for la, other in cat.lookalikes_of(s)
                if other.danger_level in DANGEROUS and count(other.id, all_time) > 0
            ]
            for la, other in risky:
                st.markdown(
                    f":red[**Warning: {other.name}** ({DANGERS[other.danger].lower()}) is recorded here "
                    f"too: {sightings(count(other.id, all_time))}.] Warning sign: {la.sign}."
                )
        with right:
            st.link_button("Sightings map", inat.explore_url(id_by_species[s.id], lat, lng, radius),
                           icon=":material/open_in_new:", width="stretch")
            st.page_link("views/library.py", label="Study card", icon=":material/menu_book:",
                         query_params={"species": s.id}, width="stretch")

# --- dangerous lookalikes ---------------------------------------------------------------------
st.markdown(f"### Dangerous lookalikes recorded within {radius} km")
if not danger_here:
    st.caption("None of the dangerous lookalikes on your list have research-grade sightings here. "
               "That doesn't mean they aren't there.")
for s in danger_here:
    st.markdown(
        f"- {ui.danger_badge(s.danger)} **{s.name}** *({s.scientific})*: "
        f"{sightings(count(s.id, all_time))}. Mistaken for "
        + ", ".join(e.name for e in cat.mimics(s))
        + f". [Sightings map]({inat.explore_url(id_by_species[s.id], lat, lng, radius)})"
    )

# --- Falling Fruit -------------------------------------------------------------------------
st.markdown(f"### Mapped spots within {radius} km (Falling Fruit)")
if not fallingfruit.available():
    st.info("The Falling Fruit table isn't built yet. See the README for the one-time import.")
elif not spots:
    st.caption("No Falling Fruit spots for your list's species in this area.")
else:
    shown = (
        f"The nearest {len(spots):,} spots (there may be more)"
        if len(spots) >= SPOT_LIMIT
        else f"{len(spots):,} spot{'s' if len(spots) != 1 else ''}, nearest first"
    )
    st.caption(
        f"{shown}. Many are on private property: ask first. Falling Fruit doesn't guarantee its "
        "data, and a mapped tree may be gone or mislabeled."
    )
    table = pd.DataFrame(
        [
            {
                "Species": cat.get(sp["species_id"]).name,
                "Falling Fruit type": sp["en_name"] or sp["scientific_name"],
                "Distance (km)": round(sp["distance_km"], 2),
                "Access": sp["access"],
                "Notes": sp["description"],
                "Added by": sp["author"] or ("imported dataset" if sp["import_link"] else ""),
                "Source": sp["import_link"] or "",
                "Link": sp["url"],
            }
            for sp in spots[:300]
        ]
    )
    st.dataframe(
        table,
        hide_index=True,
        column_config={
            "Link": st.column_config.LinkColumn("Spot", display_text="open"),
            "Source": st.column_config.LinkColumn("Source", display_text="dataset"),
        },
    )
    st.caption(
        f"Spots © Falling Fruit and its contributors, [CC BY-NC-SA 4.0]({fallingfruit.LICENSE_URL}) "
        "unless a source says otherwise; imported datasets keep their own licenses "
        f"([data page]({fallingfruit.DATA_PAGE}))."
    )

st.divider()
st.caption(
    "Sightings: [iNaturalist](https://www.inaturalist.org) research-grade observations. "
    f"Place search: {geocode.ATTRIBUTION}. Spots: Falling Fruit (CC BY-NC-SA)."
)

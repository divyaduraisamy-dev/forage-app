"""Library: every edible and every dangerous lookalike, one card at a time."""

import datetime as dt

import pandas as pd
import streamlit as st

from forage import srs, style, ui
from forage.mode import is_online
from forage.species import DANGEROUS, DANGERS, RISKS, catalog, months_label

today = dt.date.today()
cat = catalog()
if is_online():
    cards = {}
else:
    from forage.progress import Progress

    cards = {c["species_id"]: c for c in Progress().cards()}

st.title("Library")
ui.safety_banner()

requested = st.query_params.get("species")
lookalike_requested = requested in cat.by_id and cat.get(requested).role == "lookalike"
edibles_tab, lookalikes_tab = st.tabs(
    ["Edible species", "Dangerous lookalikes"],
    default="Dangerous lookalikes" if lookalike_requested else "Edible species",
)

with edibles_tab:
    # One filter per row, so they fit at every text size
    search = st.text_input("Search", placeholder="Name or scientific name")
    kind = st.segmented_control("Kind", ["All", "Plants", "Mushrooms"], default="All")
    risks = st.pills("Risk", list(RISKS), format_func=lambda r: RISKS[r][0], selection_mode="multi")
    t1, t2 = st.columns(2)
    season_only = t1.toggle("In season now")
    learned_only = t2.toggle("Only ones I've learned", disabled=not cards and is_online(),
                             help="Needs saved progress, so it works in the app on your computer.")

    shown = []
    for s in cat.edibles:
        text = f"{s.name} {s.scientific} {s.also_called}".lower()
        if search and search.lower() not in text:
            continue
        if kind == "Plants" and s.kind != "plant" or kind == "Mushrooms" and s.kind != "mushroom":
            continue
        if risks and s.risk not in risks:
            continue
        if season_only and today.month not in s.months:
            continue
        if learned_only and s.id not in cards:
            continue
        shown.append(s)

    if not shown:
        st.info("Nothing matches those filters.")
    else:
        ids = [s.id for s in shown]
        start = ids.index(requested) if requested in ids else 0
        chosen = st.selectbox(
            f"Open a card ({len(shown)} shown)",
            ids,
            index=start,
            format_func=lambda sid: f"{cat.get(sid).name} · {RISKS[cat.get(sid).risk][0]}"
            + (" · learned" if sid in cards else ""),
        )
        with style.card("species"):
            ui.species_card(cat.get(chosen), learned=chosen in cards)

        st.markdown("#### All edible species")
        rows = []
        for s in shown:
            card = cards.get(s.id)
            rows.append(
                {
                    "Name": s.name,
                    "Scientific name": s.scientific,
                    "Kind": s.kind.title(),
                    "Risk": RISKS[s.risk][0],
                    "Season": months_label(s.months),
                    "Learned": "Yes" if card else "",
                    "Review": srs.describe_box(card["box"]) if card else "",
                    "Next review": card["due"] if card else "",
                }
            )
        st.dataframe(pd.DataFrame(rows), hide_index=True)

with lookalikes_tab:
    st.markdown(
        "Learn these as carefully as the edibles: each one has been mistaken for something on "
        "your list."
    )
    levels = st.pills(
        "Show",
        list(DANGERS),
        format_func=lambda d: DANGERS[d],
        selection_mode="multi",
        default=["deadly", "toxic", "irritant", "avoid"],
    )
    pool = sorted(
        (s for s in cat.lookalike_only if not levels or s.danger in levels),
        key=lambda s: (ui.DANGER_ORDER[s.danger], s.name),
    )
    if not pool:
        st.info("Nothing matches that filter.")
    else:
        ids = [s.id for s in pool]
        start = ids.index(requested) if requested in ids else 0
        chosen = st.selectbox(
            f"Open a lookalike ({len(pool)} shown)",
            ids,
            index=start,
            format_func=lambda sid: f"{cat.get(sid).name} · {DANGERS[cat.get(sid).danger]}",
        )
        with style.card("lookalike", danger=cat.get(chosen).danger in DANGEROUS):
            ui.lookalike_card(cat.get(chosen))
        st.markdown("#### All lookalikes")
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Name": s.name,
                        "Scientific name": s.scientific,
                        "Danger": DANGERS[s.danger],
                        "Mistaken for": ", ".join(e.name for e in cat.mimics(s)),
                    }
                    for s in pool
                ]
            ),
            hide_index=True,
        )

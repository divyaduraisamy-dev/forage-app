"""Practice: quiz yourself on any species. Nothing is saved, here or online."""

import random

import streamlit as st

from forage import quiz_ui, style, ui
from forage.species import RISKS, catalog

KEY = "quiz_practice"
cat = catalog()

st.title("Practice")
ui.safety_banner()

if quiz_ui.active(KEY):
    quiz_ui.run(KEY, done_label="Practice again")
    st.stop()

st.markdown(
    "Quiz yourself on any species: photos, dangerous lookalikes, warning signs and seasons. "
    "Practice doesn't save anything, so it never changes your daily review schedule."
)
with style.card("practice"):
    # One choice per row, so they fit at every text size
    kind = st.segmented_control("Kind", ["All", "Plants", "Mushrooms"], default="All")
    count = st.segmented_control("Questions", [5, 10, 20], default=10)
    risks = st.pills("Risk", list(RISKS), format_func=lambda r: RISKS[r][0], selection_mode="multi")
    pool = [
        s
        for s in cat.edibles
        if (kind in (None, "All") or (kind == "Plants") == (s.kind == "plant"))
        and (not risks or s.risk in risks)
    ]
    st.caption(f"{len(pool)} species match.")
    if st.button("Start practice", type="primary", disabled=not pool):
        picks = random.sample(pool, k=min(count or 10, len(pool)))
        quiz_ui.start(KEY, "practice", [s.id for s in picks])

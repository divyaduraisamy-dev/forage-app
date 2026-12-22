"""Forage: a private app for learning to identify foraged plants and mushrooms.

Run it with:  uv run streamlit run app.py
"""

import streamlit as st

from forage.progress import Progress
from forage.species import catalog, taxa

st.set_page_config(page_title="Forage · learn wild foods safely", page_icon=":material/eco:", layout="wide")

pages = st.navigation(
    [
        st.Page("views/today.py", title="Today", icon=":material/eco:", default=True),
        st.Page("views/library.py", title="Library", icon=":material/menu_book:"),
        st.Page("views/nearby.py", title="Near a place", icon=":material/map:"),
        st.Page("views/progress.py", title="Progress", icon=":material/insights:"),
        st.Page("views/about.py", title="Safety & sources", icon=":material/health_and_safety:"),
    ]
)

progress = Progress()
with st.sidebar:
    st.markdown("### Forage")
    st.caption("Learn wild foods, and their dangerous lookalikes, a few at a time.")
    current = progress.daily_goal()
    goal = st.number_input(
        "New species a day",
        min_value=1,
        max_value=6,
        value=current,
        help="How many new plants or mushrooms each day's lesson teaches.",
    )
    if goal != current:
        progress.set_daily_goal(int(goal))
    learned = len(progress.learned_ids() & {s.id for s in catalog().edibles})
    st.progress(learned / len(catalog().edibles), text=f"{learned} of {len(catalog().edibles)} learned")
    st.caption(
        "Learning tool only: never eat anything because of this app. "
        "Poison Help (US): 1-800-222-1222."
    )

if not taxa():
    st.error(
        "The species list hasn't been checked against iNaturalist yet, so photos and the nearby "
        "search are off. In the project folder, run:  \n`uv run python scripts/verify_species.py`",
        icon=":material/error:",
    )

pages.run()

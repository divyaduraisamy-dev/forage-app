"""Forage: learn to identify wild plants and mushrooms, and their dangerous lookalikes.

On your computer:  uv run streamlit run app.py --server.port 8565 --server.address localhost
Online (Streamlit Community Cloud) the same code runs without saved progress; see forage/mode.py.
"""

import streamlit as st

from forage import style
from forage.mode import is_online
from forage.species import catalog, taxa

st.set_page_config(page_title="Forage · learn wild foods safely", page_icon=":material/eco:", layout="wide")
# The Recipe Finder's look, with its Text size switch and light / dark button on every page.
style.settings_bar()

online = is_online()
library = st.Page("views/library.py", title="Library", icon=":material/menu_book:", default=online)
nearby = st.Page("views/nearby.py", title="Near a place", icon=":material/map:")
practice = st.Page("views/practice.py", title="Practice", icon=":material/quiz:")
about = st.Page("views/about.py", title="Safety & sources", icon=":material/health_and_safety:")
if online:
    pages = st.navigation([library, nearby, practice, about])
else:
    today = st.Page("views/today.py", title="Today", icon=":material/eco:", default=True)
    progress_page = st.Page("views/progress.py", title="Progress", icon=":material/insights:")
    pages = st.navigation([today, library, nearby, practice, progress_page, about])

with st.sidebar:
    st.markdown("### Forage")
    st.caption("Learn wild foods, and their dangerous lookalikes, a few at a time.")
    if online:
        st.caption(
            "This online version is for exploring and practice; it doesn't save anything. "
            "Daily lessons with saved progress run in the app on your own computer."
        )
    else:
        from forage.progress import Progress

        progress = Progress()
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
        edibles = {s.id for s in catalog().edibles}
        learned = len(progress.learned_ids() & edibles)
        st.progress(learned / len(edibles), text=f"{learned} of {len(edibles)} learned")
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

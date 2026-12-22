"""Progress: what you've learned, how well it's sticking, and what's coming up."""

import datetime as dt

import pandas as pd
import streamlit as st

from forage import srs
from forage.progress import Progress
from forage.quiz import QTYPE_LABELS
from forage.species import RISKS, catalog

today = dt.date.today()
cat = catalog()
prog = Progress()
cards = [c for c in prog.cards() if c["species_id"] in cat.by_id]

st.title("Progress")

if not cards:
    st.info("Nothing learned yet. Start with today's lesson.", icon=":material/eco:")
    st.page_link("views/today.py", label="Go to Today", icon=":material/eco:")
    st.stop()

right, total = prog.accuracy(today)
mastered = sum(1 for c in cards if c["box"] >= srs.MASTERED_BOX)
due = sum(1 for c in cards if dt.date.fromisoformat(c["due"]) <= today)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Learned", f"{len(cards)} of {len(cat.edibles)}")
c2.metric("Mastered", mastered, help=f"In box {srs.MASTERED_BOX} or higher: reviewed every 30+ days.")
c3.metric("Due today", due)
streak = prog.streak(today)
c4.metric("Streak", f"{streak} day{'' if streak == 1 else 's'}")
c5.metric("Accuracy", f"{round(100 * right / total)}%" if total else "–",
          help=f"Last 30 days: {right} of {total} answers right")

st.progress(len(cards) / len(cat.edibles), text="Species learned")

by_type = prog.accuracy_by_type()
if by_type:
    st.markdown("#### By question type")
    cols = st.columns(len(by_type))
    for col, (qtype, (r, n)) in zip(cols, sorted(by_type.items())):
        col.metric(QTYPE_LABELS.get(qtype, qtype), f"{round(100 * r / n)}%", help=f"{r} of {n} right")

st.markdown("#### Your species")
st.caption("Review gaps grow 1 → 3 → 7 → 14 → 30 → 60 days as you keep getting a species right; "
           "a miss brings it back tomorrow.")
rows = []
for c in sorted(cards, key=lambda c: (c["due"], c["box"])):
    s = cat.get(c["species_id"])
    due_on = dt.date.fromisoformat(c["due"])
    rows.append(
        {
            "Species": s.name,
            "Risk": RISKS[s.risk][0],
            "Box": srs.describe_box(c["box"]),
            "Next review": "today" if due_on <= today else due_on.isoformat(),
            "Right": c["right_count"],
            "Missed": c["wrong_count"],
            "Learned on": c["learned_on"],
        }
    )
st.dataframe(pd.DataFrame(rows), hide_index=True)
st.caption("Your progress is saved on this computer only, in data/progress.db.")

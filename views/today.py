"""Today: review what's due, learn a few new species, then quiz on them."""

import datetime as dt
import random

import streamlit as st

from forage import quiz_ui, style, ui
from forage.progress import Progress
from forage.species import catalog

QUIZ = "quiz_today"
today = dt.date.today()
cat = catalog()
prog = Progress()
edible_ids = {s.id for s in cat.edibles}

learned = prog.learned_ids() & edible_ids
learned_today = [sid for sid in prog.learned_on(today) if sid in edible_ids]
goal = prog.daily_goal()
extra = st.session_state.get("extra_new", 0)
reviews_due = [sid for sid in prog.due(today, new=False) if sid in edible_ids]
new_due = [sid for sid in prog.due(today, new=True) if sid in edible_ids]
not_learned = [s for s in cat.edibles if s.id not in learned]
to_learn = not_learned[: max(goal + extra - len(learned_today), 0)]


def record(species_id: str, qtype: str, correct: bool) -> dict:
    return prog.record(species_id, qtype, correct, today)


def start_quiz(mode: str, ids: list[str]) -> None:
    quiz_ui.start(QUIZ, mode, ids)


# The steps left today, numbered "Step 1 of 3" as in the Recipe Finder when there's more than one.
steps = (["review"] if reviews_due else []) + (["learn"] if to_learn else []) + (
    ["quiz"] if to_learn or new_due else []
)


def step(name: str) -> None:
    if len(steps) > 1:
        ui.step_label(steps.index(name) + 1, len(steps))


# --- page ---------------------------------------------------------------------------
st.title("Today")
ui.safety_banner()

if quiz_ui.active(QUIZ):
    quiz_ui.run(QUIZ, record=record, learned=learned, done_label="Back to today")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
streak = prog.streak(today)
c1.metric("Streak", f"{streak} day{'' if streak == 1 else 's'}")
c2.metric("Reviews due", len(reviews_due))
c3.metric("New today", f"{len(learned_today)} of {goal + extra}")
c4.metric("Learned so far", f"{len(learned)} of {len(cat.edibles)}")

if reviews_due:
    with style.card("review"):
        step("review")
        st.markdown("### Review")
        st.markdown(
            f"{len(reviews_due)} species {'is' if len(reviews_due) == 1 else 'are'} due for review: "
            + ", ".join(cat.get(sid).name for sid in reviews_due[:8])
            + ("…" if len(reviews_due) > 8 else "")
        )
        if st.button(f"Start review ({len(reviews_due)})", type="primary"):
            start_quiz("review", reviews_due)

if to_learn:
    s = to_learn[0]
    step("learn")
    st.markdown(f"### Learn: new species {len(learned_today) + 1} of {goal + extra}")
    with style.card("learn"):
        ui.species_card(s)
    if st.button(f"I've studied {s.name}. Next →", type="primary"):
        prog.learn(s.id, today)
        st.rerun()
elif new_due:
    with style.card("quiz"):
        step("quiz")
        st.markdown("### Quiz on today's new species")
        st.markdown(", ".join(cat.get(sid).name for sid in new_due))
        if st.button(f"Start the quiz ({len(new_due)})", type="primary"):
            start_quiz("new", new_due)
elif not reviews_due:
    if not not_learned:
        st.success("You've learned every species in the list. Keep reviewing to keep them fresh.",
                   icon=":material/celebration:")
    else:
        st.success("You've done today's goal. Nice work!", icon=":material/celebration:")
    left, right = st.columns(2)
    with left:
        if learned and st.button("Practice 5 species", help="Practice doesn't change your schedule, "
                                 "except that a miss brings a species back tomorrow."):
            start_quiz("practice", random.sample(sorted(learned), k=min(5, len(learned))))
    with right:
        if not_learned and st.button("Learn one more today"):
            st.session_state["extra_new"] = extra + 1
            st.rerun()

"""Today: review what's due, learn a few new species, then quiz on them."""

import datetime as dt
import random

import streamlit as st

from forage import srs, ui
from forage.progress import Progress
from forage.quiz import QTYPE_LABELS, Question, make_question
from forage.species import catalog

QUIZ = "quiz"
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


def start_quiz(mode: str, ids: list[str]) -> None:
    st.session_state[QUIZ] = {"mode": mode, "queue": ids, "i": 0, "q": None, "picked": None,
                              "result": None, "score": 0}
    st.rerun()


def run_quiz() -> None:
    state = st.session_state[QUIZ]
    queue, i = state["queue"], state["i"]
    title = {"review": "Review", "new": "Quiz on today's new species", "practice": "Practice"}
    st.subheader(title[state["mode"]])

    if i >= len(queue):
        st.success(f"Done: {state['score']} of {len(queue)} right.", icon=":material/celebration:")
        if state["score"] < len(queue):
            st.caption("Missed ones come back tomorrow, so you'll see them again soon.")
        if st.button("Back to today", type="primary"):
            del st.session_state[QUIZ]
            st.rerun()
        return

    target = cat.get(queue[i])
    if state["q"] is None:
        with st.spinner("Picking a question and fetching photos from iNaturalist…"):
            question = make_question(target, cat, ui.species_photos, random.Random(), learned)
        state["q"] = question.to_dict()
    q = Question.from_dict(state["q"])
    answered = state["picked"] is not None
    st.progress(i / len(queue), text=f"Question {i + 1} of {len(queue)} · {QTYPE_LABELS[q.qtype]}")

    if q.photo:
        pic_col, q_col = st.columns([4, 5])
        with pic_col:
            ui.photo(q.photo, reveal=answered, height=360)
    else:
        q_col = st.container()

    with q_col:
        st.markdown(f"### {q.prompt}")
        labels = [o.label for o in q.options]
        with st.form(f"quiz-{state['mode']}-{i}", border=False):
            choice = st.radio(
                "Your answer",
                options=list(range(len(labels))),
                format_func=lambda k: labels[k],
                index=state["picked"],
                disabled=answered,
                label_visibility="collapsed",
            )
            submitted = st.form_submit_button("Check answer", type="primary", disabled=answered)
        if submitted and not answered:
            if choice is None:
                st.warning("Pick an answer first.")
            else:
                correct = q.options[choice].correct
                result = prog.record(q.species_id, q.qtype, correct, today)
                state["picked"] = choice
                state["result"] = {
                    "correct": correct,
                    "scheduled": result["scheduled"],
                    "box": result["box"],
                    "due": result["due"].isoformat() if result["due"] else None,
                }
                state["score"] += int(correct)
                st.rerun()

        if answered:
            picked = q.options[state["picked"]]
            if picked.correct:
                st.success("Right!", icon=":material/check_circle:")
            else:
                right = next(o for o in q.options if o.correct)
                st.error(f"Not quite. The answer is **{right.label}**.", icon=":material/cancel:")
                if q.warning:
                    st.warning(q.warning, icon=":material/warning:")
            st.markdown(q.explanation)
            result = state["result"]
            if result and result["due"]:
                due = dt.date.fromisoformat(result["due"])
                when = "tomorrow" if due == today + dt.timedelta(days=1) else f"{due:%a %b %-d}"
                note = (
                    f"{cat.get(q.species_id).name}: {srs.describe_box(result['box'])}, next review {when}."
                    if result["scheduled"]
                    else "Practice answer: your review schedule didn't change."
                )
                st.caption(note)
            last = i + 1 == len(queue)
            if st.button("Finish" if last else "Next question", type="primary"):
                state.update(i=i + 1, q=None, picked=None, result=None)
                st.rerun()


# --- page ---------------------------------------------------------------------------
st.title("Today")
ui.safety_banner()

if QUIZ in st.session_state:
    run_quiz()
    st.stop()

c1, c2, c3, c4 = st.columns(4)
streak = prog.streak(today)
c1.metric("Streak", f"{streak} day{'' if streak == 1 else 's'}")
c2.metric("Reviews due", len(reviews_due))
c3.metric("New today", f"{len(learned_today)} of {goal + extra}")
c4.metric("Learned so far", f"{len(learned)} of {len(cat.edibles)}")

if reviews_due:
    with st.container(border=True):
        st.markdown("### Step 1 · Review")
        st.markdown(
            f"{len(reviews_due)} species {'is' if len(reviews_due) == 1 else 'are'} due for review: "
            + ", ".join(cat.get(sid).name for sid in reviews_due[:8])
            + ("…" if len(reviews_due) > 8 else "")
        )
        if st.button(f"Start review ({len(reviews_due)})", type="primary"):
            start_quiz("review", reviews_due)

if to_learn:
    s = to_learn[0]
    st.markdown(f"### {'Step 2 · ' if reviews_due else ''}Learn: new species {len(learned_today) + 1} of {goal + extra}")
    with st.container(border=True):
        ui.species_card(s)
    if st.button(f"I've studied {s.name}. Next →", type="primary"):
        prog.learn(s.id, today)
        st.rerun()
elif new_due:
    with st.container(border=True):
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

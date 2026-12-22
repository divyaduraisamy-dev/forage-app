"""The quiz screen, shared by Today (which saves your answers) and Practice (which doesn't)."""

from __future__ import annotations

import datetime as dt
import random
from collections.abc import Callable

import streamlit as st

from forage import srs, ui
from forage.quiz import QTYPE_LABELS, Question, make_question
from forage.species import catalog

TITLES = {"review": "Review", "new": "Quiz on today's new species", "practice": "Practice"}

# record(species_id, qtype, correct) -> {"scheduled": bool, "box": int, "due": date} or None
Recorder = Callable[[str, str, bool], dict | None]


def start(key: str, mode: str, ids: list[str]) -> None:
    st.session_state[key] = {"mode": mode, "queue": list(ids), "i": 0, "q": None, "picked": None,
                             "result": None, "score": 0}
    st.rerun()


def active(key: str) -> bool:
    return key in st.session_state


def run(key: str, *, record: Recorder | None = None, learned: set[str] | None = None,
        done_label: str = "Done") -> None:
    """Show the current question. With record=None, nothing is saved."""
    cat = catalog()
    today = dt.date.today()
    state = st.session_state[key]
    queue, i = state["queue"], state["i"]
    st.subheader(TITLES[state["mode"]])

    if i >= len(queue):
        st.success(f"Done: {state['score']} of {len(queue)} right.", icon=":material/celebration:")
        if record and state["score"] < len(queue):
            st.caption("Missed ones come back tomorrow, so you'll see them again soon.")
        if st.button(done_label, type="primary"):
            del st.session_state[key]
            st.rerun()
        return

    target = cat.get(queue[i])
    if state["q"] is None:
        with st.spinner("Picking a question and fetching photos from iNaturalist…"):
            question = make_question(target, cat, ui.species_photos, random.Random(), learned or set())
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
        with st.form(f"{key}-{state['mode']}-{i}", border=False):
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
                result = record(q.species_id, q.qtype, correct) if record else None
                state["picked"] = choice
                state["result"] = (
                    {
                        "scheduled": result["scheduled"],
                        "box": result["box"],
                        "due": result["due"].isoformat() if result["due"] else None,
                    }
                    if result
                    else None
                )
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
                st.caption(
                    f"{cat.get(q.species_id).name}: {srs.describe_box(result['box'])}, next review {when}."
                    if result["scheduled"]
                    else "Practice answer: your review schedule didn't change."
                )
            last = i + 1 == len(queue)
            if st.button("Finish" if last else "Next question", type="primary"):
                state.update(i=i + 1, q=None, picked=None, result=None)
                st.rerun()

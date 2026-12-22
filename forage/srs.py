"""Spaced review with Leitner boxes.

Every plant or mushroom you learn sits in a box. A right answer on a review day moves
it up one box, so the next review waits longer. A wrong answer, any day, sends it back
to box 1, so you see it again tomorrow. Box 0 means "learned today, not quizzed yet".
"""

from __future__ import annotations

import datetime as dt

INTERVALS = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30, 6: 60}  # box -> days until the next review
TOP_BOX = 6
MASTERED_BOX = 5


def next_review(box: int, correct: bool, today: dt.date) -> tuple[int, dt.date]:
    """New box and next review date after an answer that counts for scheduling."""
    new_box = min(box + 1, TOP_BOX) if correct else 1
    return new_box, today + dt.timedelta(days=INTERVALS[new_box])


def describe_box(box: int) -> str:
    if box == 0:
        return "Just learned"
    days = INTERVALS[box]
    return f"Box {box} · every {days} day{'s' if days != 1 else ''}"

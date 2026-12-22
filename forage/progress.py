"""Your progress, saved on this computer in data/progress.db (kept out of git)."""

from __future__ import annotations

import datetime as dt
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from forage import srs
from forage.settings import PROGRESS_DB

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    species_id     TEXT PRIMARY KEY,
    box            INTEGER NOT NULL DEFAULT 0,
    due            TEXT NOT NULL,
    learned_on     TEXT NOT NULL,
    last_scheduled TEXT,
    right_count    INTEGER NOT NULL DEFAULT 0,
    wrong_count    INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS answers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    answered_at TEXT NOT NULL,
    day         TEXT NOT NULL,
    species_id  TEXT NOT NULL,
    qtype       TEXT NOT NULL,
    correct     INTEGER NOT NULL,
    scheduled   INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

DEFAULT_DAILY_GOAL = 3


class Progress:
    def __init__(self, path: Path = PROGRESS_DB):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as con:
            con.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open the database for one unit of work: commit on success, always close."""
        con = sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            with con:
                yield con
        finally:
            con.close()

    # --- settings -----------------------------------------------------------------
    def daily_goal(self) -> int:
        with self._connect() as con:
            row = con.execute("SELECT value FROM settings WHERE key = 'daily_goal'").fetchone()
        return int(row["value"]) if row else DEFAULT_DAILY_GOAL

    def set_daily_goal(self, goal: int) -> None:
        with self._connect() as con:
            con.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('daily_goal', ?)", (str(goal),)
            )

    # --- learning -----------------------------------------------------------------
    def learn(self, species_id: str, today: dt.date) -> None:
        """Mark a species as studied today. Its first quiz is due today."""
        with self._connect() as con:
            con.execute(
                "INSERT OR IGNORE INTO cards (species_id, box, due, learned_on) VALUES (?, 0, ?, ?)",
                (species_id, today.isoformat(), today.isoformat()),
            )

    def learned_ids(self) -> set[str]:
        with self._connect() as con:
            return {r["species_id"] for r in con.execute("SELECT species_id FROM cards")}

    def learned_on(self, day: dt.date) -> list[str]:
        with self._connect() as con:
            rows = con.execute(
                "SELECT species_id FROM cards WHERE learned_on = ? ORDER BY rowid", (day.isoformat(),)
            )
            return [r["species_id"] for r in rows]

    def due(self, today: dt.date, *, new: bool | None = None) -> list[str]:
        """Species due for a quiz today. new=True: only today's new ones; False: only reviews."""
        query = "SELECT species_id, box FROM cards WHERE due <= ?"
        if new is True:
            query += " AND box = 0"
        elif new is False:
            query += " AND box > 0"
        query += " ORDER BY due, box, rowid"
        with self._connect() as con:
            return [r["species_id"] for r in con.execute(query, (today.isoformat(),))]

    def card(self, species_id: str) -> dict | None:
        with self._connect() as con:
            row = con.execute("SELECT * FROM cards WHERE species_id = ?", (species_id,)).fetchone()
        return dict(row) if row else None

    def cards(self) -> list[dict]:
        with self._connect() as con:
            return [dict(r) for r in con.execute("SELECT * FROM cards ORDER BY due, box")]

    # --- answers ------------------------------------------------------------------
    def record(self, species_id: str, qtype: str, correct: bool, today: dt.date) -> dict:
        """Save an answer and update the card's box when the answer counts.

        A wrong answer always sends the card back to box 1 (once per day). A right answer
        moves it up only when the card was due and hasn't already moved today; otherwise
        it's practice and only gets logged.
        """
        now = dt.datetime.now().isoformat(timespec="seconds")
        with self._connect() as con:
            row = con.execute("SELECT * FROM cards WHERE species_id = ?", (species_id,)).fetchone()
            scheduled = False
            result = {"scheduled": False, "box": None, "due": None}
            if row is not None:
                card = dict(row)
                already_today = card["last_scheduled"] == today.isoformat()
                is_due = dt.date.fromisoformat(card["due"]) <= today
                if not already_today and (not correct or is_due):
                    box, due = srs.next_review(card["box"], correct, today)
                    con.execute(
                        "UPDATE cards SET box = ?, due = ?, last_scheduled = ? WHERE species_id = ?",
                        (box, due.isoformat(), today.isoformat(), species_id),
                    )
                    scheduled = True
                    result = {"scheduled": True, "box": box, "due": due}
                else:
                    result = {
                        "scheduled": False,
                        "box": card["box"],
                        "due": dt.date.fromisoformat(card["due"]),
                    }
                column = "right_count" if correct else "wrong_count"
                con.execute(
                    f"UPDATE cards SET {column} = {column} + 1 WHERE species_id = ?", (species_id,)
                )
            con.execute(
                "INSERT INTO answers (answered_at, day, species_id, qtype, correct, scheduled) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (now, today.isoformat(), species_id, qtype, int(correct), int(scheduled)),
            )
        return result

    # --- summaries ----------------------------------------------------------------
    def active_days(self) -> set[dt.date]:
        with self._connect() as con:
            days = {r["day"] for r in con.execute("SELECT DISTINCT day FROM answers")}
            days |= {r["learned_on"] for r in con.execute("SELECT DISTINCT learned_on FROM cards")}
        return {dt.date.fromisoformat(d) for d in days}

    def streak(self, today: dt.date) -> int:
        """Days in a row with some learning, counting back from today (or yesterday)."""
        days = self.active_days()
        day = today if today in days else today - dt.timedelta(days=1)
        count = 0
        while day in days:
            count += 1
            day -= dt.timedelta(days=1)
        return count

    def accuracy(self, today: dt.date, days: int = 30) -> tuple[int, int]:
        """(right, total) answers over the last `days` days."""
        since = (today - dt.timedelta(days=days - 1)).isoformat()
        with self._connect() as con:
            row = con.execute(
                "SELECT COALESCE(SUM(correct), 0) AS right, COUNT(*) AS total "
                "FROM answers WHERE day >= ?",
                (since,),
            ).fetchone()
        return int(row["right"]), int(row["total"])

    def accuracy_by_type(self) -> dict[str, tuple[int, int]]:
        with self._connect() as con:
            rows = con.execute(
                "SELECT qtype, SUM(correct) AS right, COUNT(*) AS total FROM answers GROUP BY qtype"
            )
            return {r["qtype"]: (int(r["right"]), int(r["total"])) for r in rows}

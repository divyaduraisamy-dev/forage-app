"""Mapped spots from Falling Fruit, read from the local table built by
scripts/import_fallingfruit.py (one-time download, CC BY-NC-SA unless a source says otherwise).
"""

from __future__ import annotations

import math
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from forage.settings import SPOTS_DB

LICENSE_URL = "https://creativecommons.org/licenses/by-nc-sa/4.0/"
DATA_PAGE = "https://fallingfruit.org/about/data"


def available() -> bool:
    return SPOTS_DB.exists()


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    con = sqlite3.connect(f"file:{SPOTS_DB}?mode=ro", uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        yield con
    finally:
        con.close()


def meta() -> dict[str, str]:
    if not available():
        return {}
    with _connect() as con:
        return {r["key"]: r["value"] for r in con.execute("SELECT key, value FROM meta")}


def distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometres."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def spots_near(lat: float, lng: float, radius_km: float, limit: int = 400) -> list[dict]:
    """Spots within radius_km, nearest first."""
    if not available():
        return []
    dlat = radius_km / 111.0
    dlng = radius_km / max(111.0 * math.cos(math.radians(lat)), 1e-6)
    with _connect() as con:
        rows = con.execute(
            """
            SELECT s.*, t.en_name, t.scientific_name
            FROM spots s JOIN types t ON t.id = s.type_id
            WHERE s.lat BETWEEN ? AND ? AND s.lng BETWEEN ? AND ?
            """,
            (lat - dlat, lat + dlat, lng - dlng, lng + dlng),
        ).fetchall()
    spots = []
    for row in rows:
        d = distance_km(lat, lng, row["lat"], row["lng"])
        if d <= radius_km:
            spot = dict(row)
            spot["distance_km"] = d
            spot["url"] = f"https://fallingfruit.org/locations/{row['id']}"
            spots.append(spot)
    spots.sort(key=lambda s: s["distance_km"])
    return spots[:limit]

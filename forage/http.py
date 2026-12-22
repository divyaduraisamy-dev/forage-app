"""A small, polite web client: it names the app, waits between requests, and caches answers.

Every outside service gets its own minimum gap between requests (iNaturalist: 1 s,
Nominatim: 1.1 s), shared by everything in the app process. Answers are cached in
data/cache.db so the same question isn't asked twice.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from urllib.parse import urlencode

import requests

from forage.settings import CACHE_DB, USER_AGENT

DAY = 24 * 60 * 60


class Cache:
    """A tiny key-value store with expiry, kept in SQLite."""

    def __init__(self, path=CACHE_DB):
        self.path = path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(self.path, timeout=10)
        try:
            with con:
                con.execute(
                    "CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT, expires REAL)"
                )
                yield con
        finally:
            con.close()

    def get(self, key: str):
        with self._connect() as con:
            row = con.execute("SELECT value, expires FROM cache WHERE key = ?", (key,)).fetchone()
        if row is None or row[1] < time.time():
            return None
        return json.loads(row[0])

    def set(self, key: str, value, ttl_seconds: float) -> None:
        with self._connect() as con:
            con.execute("DELETE FROM cache WHERE expires < ?", (time.time(),))
            con.execute(
                "INSERT OR REPLACE INTO cache (key, value, expires) VALUES (?, ?, ?)",
                (key, json.dumps(value), time.time() + ttl_seconds),
            )


class PoliteClient:
    """GETs JSON from one service, never faster than `min_seconds` apart."""

    def __init__(self, min_seconds: float, cache: Cache | None = None):
        self.min_seconds = min_seconds
        self.cache = cache or Cache()
        self._lock = threading.Lock()
        self._last = 0.0
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})

    def get_json(self, url: str, params: dict, ttl_seconds: float, *, use_cache: bool = True):
        key = url + "?" + urlencode(sorted((k, str(v)) for k, v in params.items()))
        if use_cache:
            hit = self.cache.get(key)
            if hit is not None:
                return hit
        with self._lock:
            wait = self.min_seconds - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            try:
                response = self._session.get(url, params=params, timeout=25)
            finally:
                self._last = time.monotonic()
        response.raise_for_status()
        data = response.json()
        if use_cache:
            self.cache.set(key, data, ttl_seconds)
        return data

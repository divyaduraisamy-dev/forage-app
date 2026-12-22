"""Paths and the outside-service settings from settings.toml."""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SPECIES_FILE = DATA / "species.toml"
TAXA_FILE = DATA / "taxa.json"
USDA_FILE = DATA / "usda.json"
PROGRESS_DB = DATA / "progress.db"
CACHE_DB = DATA / "cache.db"
FALLING_FRUIT_DIR = DATA / "fallingfruit"
SPOTS_DB = FALLING_FRUIT_DIR / "spots.db"

with open(ROOT / "settings.toml", "rb") as _f:
    SETTINGS = tomllib.load(_f)

USER_AGENT: str = SETTINGS["app"]["user_agent"]
GEOCODER_URL: str = SETTINGS["geocoder"]["url"]
GEOCODER_MIN_SECONDS: float = float(SETTINGS["geocoder"]["min_seconds_between_requests"])
INAT_API: str = SETTINGS["inaturalist"]["api"].rstrip("/")
INAT_MIN_SECONDS: float = float(SETTINGS["inaturalist"]["min_seconds_between_requests"])

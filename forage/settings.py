"""Paths and the outside-service settings from settings.toml."""

from __future__ import annotations

import os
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

# Environment variables (or root-level keys in Streamlit's Secrets box) override settings.toml,
# so a service can be switched or turned off without a code change.
USER_AGENT: str = os.environ.get("FORAGE_USER_AGENT", SETTINGS["app"]["user_agent"])
GEOCODER_URL: str = os.environ.get("FORAGE_GEOCODER_URL", SETTINGS["geocoder"]["url"])
GEOCODER_MIN_SECONDS: float = float(SETTINGS["geocoder"]["min_seconds_between_requests"])
INAT_API: str = SETTINGS["inaturalist"]["api"].rstrip("/")
INAT_MIN_SECONDS: float = float(SETTINGS["inaturalist"]["min_seconds_between_requests"])

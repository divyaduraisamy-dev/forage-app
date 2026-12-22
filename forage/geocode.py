"""Turn a typed place into a map point.

Coordinates ("42.65, -73.75") are used directly and never leave the computer.
Place names go to OpenStreetMap's Nominatim, following its usage policy
(https://operations.osmfoundation.org/policies/nominatim/): one search per button
press (no search-as-you-type), at most one request a second, the app named in each
request, results cached so a search is never repeated, OpenStreetMap credited, and
no personal data such as a home address. The service address lives in settings.toml
so it can be switched without changing code.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from forage.http import DAY, PoliteClient
from forage.settings import GEOCODER_MIN_SECONDS, GEOCODER_URL

ATTRIBUTION = "© OpenStreetMap contributors (ODbL), via Nominatim"
COPYRIGHT_URL = "https://www.openstreetmap.org/copyright"
POLICY_URL = "https://operations.osmfoundation.org/policies/nominatim/"

_COORDS = re.compile(r"^\s*(-?\d{1,2}(?:\.\d+)?)\s*[,\s]\s*(-?\d{1,3}(?:\.\d+)?)\s*$")
_HOUSE_NUMBER = re.compile(r"^\s*\d+[a-zA-Z]?(?:-\d+)?\s+[a-zA-Z]")
_client = PoliteClient(GEOCODER_MIN_SECONDS)


@dataclass(frozen=True)
class Place:
    name: str
    lat: float
    lng: float
    source: str  # "coordinates" or "OpenStreetMap"


def parse_coordinates(text: str) -> tuple[float, float] | None:
    match = _COORDS.match(text or "")
    if not match:
        return None
    lat, lng = float(match.group(1)), float(match.group(2))
    if -90 <= lat <= 90 and -180 <= lng <= 180:
        return lat, lng
    return None


def looks_like_street_address(text: str) -> bool:
    """A house number followed by a street name, like '123 Main St'."""
    return bool(_HOUSE_NUMBER.match(text or ""))


def enabled() -> bool:
    """False when the place-name service has been switched off (FORAGE_GEOCODER_URL = "")."""
    return bool(GEOCODER_URL.strip())


def normalize(text: str) -> str:
    return " ".join((text or "").split()).strip()


def search(text: str) -> list[Place]:
    """Look up a town, park or trail. Cached for 90 days."""
    query = normalize(text)
    data = _client.get_json(
        GEOCODER_URL,
        {"q": query.lower(), "format": "jsonv2", "limit": 5},
        ttl_seconds=90 * DAY,
    )
    return [
        Place(name=r.get("display_name", query), lat=float(r["lat"]), lng=float(r["lon"]), source="OpenStreetMap")
        for r in data
        if "lat" in r and "lon" in r
    ]

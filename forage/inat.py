"""iNaturalist: openly licensed photos, and research-grade sightings near a place.

Follows the API's terms (https://api.inaturalist.org/v1/docs/): it's for application
development, not scraping; we stay well under 60 requests a minute by waiting 1 s
between requests and caching answers (photos for 30 days, sightings for a day).
Only photos with an open license are used, always with the photographer's credit.
"""

from __future__ import annotations

from collections import defaultdict

from forage.http import DAY, Cache, PoliteClient
from forage.settings import INAT_API, INAT_MIN_SECONDS

OPEN_LICENSES = ("cc0", "cc-by", "cc-by-nc", "cc-by-sa", "cc-by-nd", "cc-by-nc-sa", "cc-by-nc-nd")
OPEN_PHOTO_HOST = "inaturalist-open-data"

_client = PoliteClient(INAT_MIN_SECONDS)
_cache = Cache()  # keeps only what the app uses (photo lists, totals), not iNaturalist's full answers


def photos(taxon_id: int, limit: int = 12) -> list[dict]:
    """Openly licensed photos from research-grade observations, most-favorited first."""
    key = f"inat:photos:{taxon_id}:{limit}"
    hit = _cache.get(key)
    if hit is not None:
        return hit
    data = _client.get_json(
        f"{INAT_API}/observations",
        {
            "taxon_id": taxon_id,
            "quality_grade": "research",
            "photos": "true",
            "photo_license": ",".join(OPEN_LICENSES),
            "order_by": "votes",
            "per_page": 30,
        },
        ttl_seconds=0,
        use_cache=False,
    )
    found = []
    for obs in data.get("results", []):
        for photo in (obs.get("photos") or [])[:1]:
            url = photo.get("url") or ""
            if photo.get("license_code") not in OPEN_LICENSES or OPEN_PHOTO_HOST not in url:
                continue
            found.append(
                {
                    "url": url.replace("/square.", "/medium."),
                    "large_url": url.replace("/square.", "/large."),
                    "attribution": photo.get("attribution") or "",
                    "license_code": photo["license_code"],
                    "observation_url": f"https://www.inaturalist.org/observations/{obs['id']}",
                }
            )
    _cache.set(key, found[:limit], 30 * DAY)
    return found[:limit]


def nearby_counts(
    lat: float, lng: float, radius_km: float, taxon_ids: list[int], month: int | None = None
) -> dict[int, int]:
    """Research-grade sightings within radius_km, totalled for each of our taxon ids.

    iNaturalist counts each species separately, so sightings of, say, Morchella
    americana are added to our genus-level "Morchella" through the taxon's ancestors.
    """
    ours = set(taxon_ids)
    params = {
        "lat": round(lat, 3),
        "lng": round(lng, 3),
        "radius": radius_km,
        "taxon_id": ",".join(str(t) for t in sorted(ours)),
        "quality_grade": "research",
        "per_page": 500,
    }
    if month:
        params["month"] = month
    key = "inat:counts:" + ":".join(str(params.get(k, "")) for k in ("lat", "lng", "radius", "month", "taxon_id"))
    hit = _cache.get(key)
    if hit is not None:
        return {int(k): v for k, v in hit.items()}
    totals: dict[int, int] = defaultdict(int)
    page = 1
    while True:
        data = _client.get_json(
            f"{INAT_API}/observations/species_counts", {**params, "page": page}, ttl_seconds=0, use_cache=False
        )
        for result in data.get("results", []):
            taxon = result["taxon"]
            lineage = set(taxon.get("ancestor_ids") or []) | {taxon["id"]}
            for taxon_id in lineage & ours:
                totals[taxon_id] += result["count"]
        if page * params["per_page"] >= data.get("total_results", 0) or page >= 3:
            break
        page += 1
    _cache.set(key, {str(k): v for k, v in totals.items()}, DAY)
    return dict(totals)


def explore_url(taxon_id: int, lat: float, lng: float, radius_km: float) -> str:
    return (
        "https://www.inaturalist.org/observations?"
        f"taxon_id={taxon_id}&lat={lat:.3f}&lng={lng:.3f}&radius={radius_km:g}"
        "&quality_grade=research&subview=map"
    )

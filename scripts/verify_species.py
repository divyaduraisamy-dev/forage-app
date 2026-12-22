"""Check every species against iNaturalist by scientific name, and save the verified IDs.

Run from the project folder after any change to data/species.toml:

    uv run python scripts/verify_species.py

For each entry it checks that iNaturalist has an active taxon with exactly this
scientific name and rank, in the right kingdom (plants: Plantae, mushrooms: Fungi).
It also looks for a Go Botany page (Native Plant Trust) for each plant species.

Results go to data/taxa.json. If any name doesn't match, the script stops and writes
nothing, so a wrong ID can never slip into the app. (Taxon IDs remembered from
memory have been wrong before: one "ramps" ID was really Jack-in-the-pulpit.)
"""

from __future__ import annotations

import datetime as dt
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import requests  # noqa: E402

from forage.http import DAY, PoliteClient  # noqa: E402
from forage.settings import INAT_API, INAT_MIN_SECONDS, TAXA_FILE, USER_AGENT  # noqa: E402
from forage.species import load_catalog, validate  # noqa: E402

KINGDOM = {"plant": "Plantae", "mushroom": "Fungi"}
GOBOTANY = "https://gobotany.nativeplanttrust.org/species/{genus}/{epithet}/"


def gobotany_url(session: requests.Session, scientific: str) -> str | None:
    genus, epithet = scientific.lower().split()
    url = GOBOTANY.format(genus=genus, epithet=epithet)
    time.sleep(1.0)  # be gentle with a small nonprofit's server
    try:
        response = session.get(url, timeout=20, allow_redirects=True)
    except requests.RequestException:
        return None
    return url if response.status_code == 200 else None


def main() -> int:
    catalog = load_catalog()
    problems = validate(catalog)
    if problems:
        print("The species list has problems:")
        for p in problems:
            print("  -", p)
        return 1

    client = PoliteClient(INAT_MIN_SECONDS)
    web = requests.Session()
    web.headers.update({"User-Agent": USER_AGENT})

    results: dict[str, dict] = {}
    errors: list[str] = []
    species = list(catalog.by_id.values())
    for i, s in enumerate(species, 1):
        data = client.get_json(
            f"{INAT_API}/taxa",
            {"q": s.scientific, "rank": s.rank, "is_active": "true", "per_page": 30},
            ttl_seconds=DAY,
            use_cache=False,
        )
        # Same name, same rank, right kingdom. (Names repeat across kingdoms:
        # Morus is both mulberries and a genus of seabirds.)
        exact = [
            t
            for t in data["results"]
            if t["name"].lower() == s.scientific.lower()
            and t["rank"] == s.rank
            and t.get("iconic_taxon_name") == KINGDOM[s.kind]
        ]
        if len(exact) != 1:
            others = ", ".join(
                f"{t['name']} ({t['rank']}, matched {t.get('matched_term')!r})"
                for t in data["results"][:5]
            )
            errors.append(
                f"{s.id}: iNaturalist has {len(exact)} exact matches for "
                f"{s.scientific} ({s.rank}). Top results: {others or 'none'}"
            )
            print(f"[{i}/{len(species)}] {s.id}: NO EXACT MATCH")
            continue
        t = exact[0]
        if t.get("iconic_taxon_name") != KINGDOM[s.kind]:
            errors.append(
                f"{s.id}: {s.scientific} is in {t.get('iconic_taxon_name')}, "
                f"expected {KINGDOM[s.kind]}"
            )
            continue
        photo = t.get("default_photo") or {}
        record = {
            "taxon_id": t["id"],
            "name": t["name"],
            "rank": t["rank"],
            "common_name": t.get("preferred_common_name") or "",
            "iconic": t.get("iconic_taxon_name"),
            "inat_url": f"https://www.inaturalist.org/taxa/{t['id']}",
            "wikipedia_url": t.get("wikipedia_url") or None,
            "gobotany_url": None,
            "observations": t.get("observations_count", 0),
            "default_photo": (
                {
                    "url": photo.get("medium_url") or photo.get("url"),
                    "attribution": photo.get("attribution"),
                    "license_code": photo.get("license_code"),
                }
                if photo.get("license_code")
                else None
            ),
        }
        if s.kind == "plant" and s.rank == "species":
            record["gobotany_url"] = gobotany_url(web, s.scientific)
        results[s.id] = record
        print(
            f"[{i}/{len(species)}] {s.id}: {t['name']} = taxon {t['id']} "
            f"({record['common_name']}){'  + Go Botany' if record['gobotany_url'] else ''}"
        )

    if errors:
        print("\nNot saved. Fix these names in data/species.toml, then run again:")
        for e in errors:
            print("  -", e)
        return 1

    ids = [r["taxon_id"] for r in results.values()]
    if len(set(ids)) != len(ids):
        print("Not saved: two entries point to the same iNaturalist taxon.")
        return 1

    TAXA_FILE.write_text(
        json.dumps(
            {
                "checked_on": dt.date.today().isoformat(),
                "source": "iNaturalist API v1 taxa search by exact scientific name; "
                "Go Botany pages checked for each plant species",
                "taxa": results,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    found = sum(1 for r in results.values() if r["gobotany_url"])
    print(f"\nSaved {len(results)} verified taxa to {TAXA_FILE.relative_to(ROOT)} "
          f"({found} with a Go Botany page).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

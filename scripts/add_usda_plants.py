"""Match the app's plants to the USDA PLANTS checklist and save their USDA names and links.

Uses the Complete PLANTS Checklist (plantlst.txt) from https://plants.usda.gov/downloads.
USDA PLANTS data is U.S. government work; USDA asks to be cited as:
  Natural Resources Conservation Service. PLANTS Database. United States Department of
  Agriculture. Accessed <date>, from https://plants.usda.gov.

Run from the project folder, pointing at wherever the checklist file lives:

    uv run python -I scripts/add_usda_plants.py ~/Downloads/plantlst.txt

It writes data/usda.json (small; only the app's plants) and prints what it matched.
Mushrooms aren't in PLANTS, so they're skipped. A plant matches by its accepted USDA name,
or through a USDA synonym (USDA sometimes uses a different name than iNaturalist).
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from forage.species import load_catalog  # noqa: E402

OUT = ROOT / "data" / "usda.json"
PROFILE = "https://plants.usda.gov/plant-profile/{symbol}"
# Plants USDA files under a name that neither matches nor is a species-level synonym of ours.
USDA_NAMES = {
    "Solanum emulans": "Solanum ptychanthum",  # a newer name than USDA's
    "Ampelopsis glandulosa": "Ampelopsis brevipedunculata",  # USDA keeps porcelain berry separate
}

_NAME = re.compile(
    r"^(?P<genus>[A-Z][a-z\-]+)"
    r"(?:\s+(?P<species>×?[a-z][a-z\-]+))?"
    r"(?:.*?\s(?P<rank>ssp\.|var\.|subsp\.)\s+(?P<infra>[a-z][a-z\-]+))?"
)


def bare(name_with_author: str) -> tuple[str, str]:
    """('Sambucus nigra', 'ssp. canadensis') from 'Sambucus nigra L. ssp. canadensis (L.) R. Bolli'."""
    m = _NAME.match(name_with_author.strip())
    if not m:
        return "", ""
    base = m["genus"] + (f" {m['species']}" if m["species"] else "")
    infra = f"{m['rank']} {m['infra']}" if m["rank"] else ""
    return base, infra


def main(checklist: Path) -> int:
    accepted: dict[str, dict] = {}  # symbol -> row
    by_name: dict[str, str] = {}  # bare accepted name (no infraspecific part) -> symbol
    synonyms: dict[str, str] = {}  # bare synonym name -> accepted symbol
    with open(checklist, encoding="utf-8", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            symbol, syn = row["Symbol"], row["Synonym Symbol"]
            base, infra = bare(row["Scientific Name with Author"])
            if not base:
                continue
            if not syn:
                accepted[symbol] = row
                if not infra:
                    by_name.setdefault(base, symbol)
            elif not infra:
                synonyms.setdefault(base, symbol)

    catalog = load_catalog()
    results, missing = {}, []
    for s in catalog.by_id.values():
        if s.kind != "plant":
            continue
        name = USDA_NAMES.get(s.scientific, s.scientific)
        if name in by_name:
            symbol, how = by_name[name], "accepted"
        elif name in synonyms:
            symbol, how = synonyms[name], "synonym"
        else:
            missing.append(s.id)
            continue
        row = accepted[symbol]
        usda_base, usda_infra = bare(row["Scientific Name with Author"])
        results[s.id] = {
            "symbol": symbol,
            "usda_name": f"{usda_base} {usda_infra}".strip(),
            "usda_name_with_author": row["Scientific Name with Author"],
            "usda_common_name": row["Common Name"],
            "family": row["Family"],
            "matched": how,
            "url": PROFILE.format(symbol=symbol),
        }
        flag = "" if how == "accepted" and usda_base == s.scientific else "   <- USDA name differs"
        print(f"{s.id:<26} {symbol:<8} {results[s.id]['usda_name']:<38} ({how}){flag}")

    if missing:
        print("\nNot found in the checklist:", ", ".join(missing))
    accessed = dt.date.fromtimestamp(checklist.stat().st_mtime).isoformat()
    OUT.write_text(
        json.dumps(
            {
                "source": "USDA, NRCS. PLANTS Database. Complete PLANTS Checklist.",
                "citation": "Natural Resources Conservation Service. PLANTS Database. United States "
                f"Department of Agriculture. Accessed {accessed}, from https://plants.usda.gov.",
                "accessed": accessed,
                "plants": results,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"\nSaved {len(results)} plants to {OUT.relative_to(ROOT)}.")
    return 1 if missing else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(Path(sys.argv[1]).expanduser()))

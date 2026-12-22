"""Build the local Falling Fruit spots table from the one-time download.

The download (from https://fallingfruit.org/about/data, licensed CC BY-NC-SA unless a
source says otherwise) lives in data/fallingfruit/raw/:
    locations.csv.bz2   every mapped spot
    types.csv.bz2       what each spot is (scientific and common names)

This keeps only spots whose type matches an edible in the app (by scientific name,
from data/taxa.json), skips hidden spots, and keeps each spot's author and source
link so the credit travels with it. Street addresses are not kept.

It uses only Python's standard library and treats the download as plain data.
Run from the project folder (-I keeps Python from importing anything near the data):

    uv run python -I scripts/import_fallingfruit.py data/fallingfruit/raw data/taxa.json data/fallingfruit/spots.db
"""

from __future__ import annotations

import bz2
import csv
import datetime as dt
import json
import sqlite3
import sys
import tomllib
from pathlib import Path

csv.field_size_limit(10_000_000)


def normalize(name: str) -> str:
    return " ".join(name.replace("×", "").lower().split())


# Garden forms that share a wild plant's scientific name but aren't what the lesson teaches.
EXCLUDE = {"daucus carota subsp. sativus"}


def match_type(row: dict, edibles: dict[str, dict]) -> tuple[str, str] | None:
    """Return (our species id, how it matched) for a Falling Fruit type row, or None."""
    if normalize(row["scientific_name"] or "") in EXCLUDE:
        return None
    names = [normalize(row["scientific_name"] or "")]
    names += [normalize(n) for n in (row["scientific_synonyms"] or "").split(",") if n.strip()]
    names = [n for n in names if n]
    for species_id, taxon in edibles.items():
        ours = normalize(taxon["name"])
        for i, n in enumerate(names):
            how = "name" if i == 0 else "synonym"
            if taxon["rank"] == "genus":
                if n == ours or n.startswith(ours + " "):
                    return species_id, f"genus {how}"
            else:
                # Exact species, or a subspecies/variety of it ("Vitis riparia var. x").
                if n == ours or n.startswith(ours + " "):
                    return species_id, f"species {how}"
    return None


def main(raw_dir: Path, taxa_file: Path, out_db: Path) -> int:
    taxa = json.loads(taxa_file.read_text(encoding="utf-8"))["taxa"]
    species_meta = {}
    edibles = {}
    # Only edibles (the ones with lessons) get spots; lookalike-only entries are skipped.
    with open(taxa_file.parent / "species.toml", "rb") as f:
        for s in tomllib.load(f)["species"]:
            species_meta[s["id"]] = s
    for species_id, taxon in taxa.items():
        if species_meta.get(species_id, {}).get("role") == "edible":
            edibles[species_id] = taxon

    types: dict[int, tuple[str, str, str, str]] = {}
    with bz2.open(raw_dir / "types.csv.bz2", "rt", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if (row.get("pending") or "").lower() == "true":
                continue
            hit = match_type(row, edibles)
            if hit:
                types[int(row["id"])] = (
                    hit[0],
                    hit[1],
                    row["scientific_name"] or "",
                    row["en_name"] or "",
                )

    if out_db.exists():
        out_db.unlink()
    out_db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(out_db)
    con.executescript(
        """
        CREATE TABLE types (
            id INTEGER PRIMARY KEY, species_id TEXT, match TEXT,
            scientific_name TEXT, en_name TEXT
        );
        CREATE TABLE spots (
            id INTEGER, type_id INTEGER, species_id TEXT,
            lat REAL, lng REAL, unverified INTEGER,
            description TEXT, season_start TEXT, season_stop TEXT,
            author TEXT, access TEXT, import_link TEXT, updated_at TEXT,
            PRIMARY KEY (id, type_id)
        );
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
        """
    )
    con.executemany("INSERT INTO types VALUES (?, ?, ?, ?, ?)", [(k, *v) for k, v in types.items()])

    kept = scanned = 0
    batch = []
    with bz2.open(raw_dir / "locations.csv.bz2", "rt", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            scanned += 1
            if (row.get("hidden") or "").lower() == "true":
                continue
            try:
                lat, lng = float(row["lat"]), float(row["lng"])
            except (TypeError, ValueError):
                continue
            if not (-90 <= lat <= 90 and -180 <= lng <= 180):
                continue
            for type_id in (row.get("type_ids") or "").split(","):
                type_id = type_id.strip()
                if not type_id.isdigit() or int(type_id) not in types:
                    continue
                batch.append(
                    (
                        int(row["id"]),
                        int(type_id),
                        types[int(type_id)][0],
                        lat,
                        lng,
                        1 if (row.get("unverified") or "").lower() == "true" else 0,
                        (row.get("description") or "")[:400],
                        row.get("season_start") or "",
                        row.get("season_stop") or "",
                        (row.get("author") or "")[:120],
                        row.get("access") or "",
                        row.get("import_link") or "",
                        row.get("updated_at") or "",
                    )
                )
                kept += 1
            if len(batch) >= 20_000:
                con.executemany("INSERT OR IGNORE INTO spots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", batch)
                batch.clear()
    if batch:
        con.executemany("INSERT OR IGNORE INTO spots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", batch)
    con.executescript("CREATE INDEX spots_lat_lng ON spots (lat, lng);")

    downloaded = (raw_dir / "DOWNLOADED.txt").read_text().strip() if (raw_dir / "DOWNLOADED.txt").exists() else ""
    meta = {
        "source": "Falling Fruit (https://fallingfruit.org/about/data)",
        "license": "CC BY-NC-SA 4.0 unless a source says otherwise; imported datasets keep their own licenses",
        "downloaded": downloaded,
        "imported_on": dt.date.today().isoformat(),
        "locations_scanned": str(scanned),
        "spots_kept": str(kept),
        "types_matched": str(len(types)),
    }
    con.executemany("INSERT INTO meta VALUES (?, ?)", meta.items())
    con.commit()

    by_species = con.execute(
        "SELECT species_id, COUNT(*) FROM spots GROUP BY species_id ORDER BY 2 DESC"
    ).fetchall()
    con.close()

    print(f"Scanned {scanned:,} locations; kept {kept:,} spots of {len(types)} matching types.")
    print("Matched types:")
    for type_id, (species_id, how, sci, en) in sorted(types.items(), key=lambda kv: kv[1][0]):
        print(f"  {species_id:<22} <- type {type_id}: {en or '?'} ({sci}) [{how}]")
    print("Spots per species:")
    for species_id, n in by_species:
        print(f"  {species_id:<22} {n:,}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))

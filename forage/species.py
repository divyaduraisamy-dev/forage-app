"""Load the species list (data/species.toml) and the verified iNaturalist IDs (data/taxa.json)."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from forage.settings import SPECIES_FILE, TAXA_FILE, USDA_FILE

RISKS = {
    "beginner": (
        "Beginner-friendly",
        "Distinctive, and its risky lookalikes are easy to rule out with one careful check.",
    ),
    "take-care": (
        "Take care",
        "Has a dangerous lookalike that needs a careful check, or needs special preparation.",
    ),
    "experts-only": (
        "Experts only",
        "Deadly lookalikes or strong toxins. Learn to recognize it, but don't harvest it "
        "without an expert beside you.",
    ),
}

DANGERS = {
    "deadly": "Deadly",
    "toxic": "Poisonous",
    "irritant": "Skin hazard",
    "avoid": "Not edible",
    "harmless": "Harmless",
}
DANGEROUS = {"deadly", "toxic", "irritant"}
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


@dataclass(frozen=True)
class Lookalike:
    id: str
    sign: str
    tell_apart: str


@dataclass(frozen=True)
class Species:
    id: str
    name: str
    scientific: str
    rank: str
    kind: str
    role: str
    features: tuple[str, ...]
    habitat: str
    also_called: str = ""
    # Edibles
    risk: str = ""
    season: str = ""
    months: tuple[int, ...] = ()
    parts: str = ""
    safety: tuple[str, ...] = ()
    harvest: str = ""
    lookalikes: tuple[Lookalike, ...] = ()
    # Lookalikes
    danger: str = ""
    harm: str = ""

    @property
    def is_edible(self) -> bool:
        return self.role == "edible"

    @property
    def danger_level(self) -> str:
        """How dangerous this species is when someone mistakes it for another (edibles: harmless)."""
        return self.danger if self.role == "lookalike" else "harmless"

    @property
    def label(self) -> str:
        return f"{self.name} ({self.scientific})"


@dataclass(frozen=True)
class Catalog:
    by_id: dict[str, Species]
    edibles: tuple[Species, ...]  # lesson order

    def get(self, species_id: str) -> Species:
        return self.by_id[species_id]

    def lookalikes_of(self, species: Species) -> list[tuple[Lookalike, Species]]:
        return [(la, self.by_id[la.id]) for la in species.lookalikes]

    def mimics(self, species: Species) -> list[Species]:
        """Edibles that list this species as a lookalike."""
        return [e for e in self.edibles if any(la.id == species.id for la in e.lookalikes)]

    @property
    def lookalike_only(self) -> list[Species]:
        return [s for s in self.by_id.values() if s.role == "lookalike"]


def months_label(months: tuple[int, ...] | list[int]) -> str:
    """Turn [3, 4, 5, 9, 10] into 'Mar–May, Sep–Oct' (wrapping around the new year)."""
    if not months:
        return ""
    present = sorted(set(months))
    if len(present) == 12:
        return "All year"
    # Find runs of consecutive months on a circle.
    runs: list[list[int]] = []
    for m in present:
        if runs and m == runs[-1][-1] + 1:
            runs[-1].append(m)
        else:
            runs.append([m])
    if len(runs) > 1 and runs[0][0] == 1 and runs[-1][-1] == 12:
        runs[0] = runs.pop() + runs[0]
    runs.sort(key=lambda run: run[0])
    parts = []
    for run in runs:
        start, end = MONTH_NAMES[run[0] - 1], MONTH_NAMES[run[-1] - 1]
        parts.append(start if start == end else f"{start}–{end}")
    return ", ".join(parts)


def _build(raw: dict) -> Species:
    lookalikes = tuple(
        Lookalike(id=la["id"], sign=la["sign"], tell_apart=la["tell_apart"])
        for la in raw.get("lookalikes", [])
    )
    return Species(
        id=raw["id"],
        name=raw["name"],
        scientific=raw["scientific"],
        rank=raw["rank"],
        kind=raw["kind"],
        role=raw["role"],
        features=tuple(raw.get("features", [])),
        habitat=raw.get("habitat", ""),
        also_called=raw.get("also_called", ""),
        risk=raw.get("risk", ""),
        season=raw.get("season", ""),
        months=tuple(raw.get("months", [])),
        parts=raw.get("parts", ""),
        safety=tuple(raw.get("safety", [])),
        harvest=raw.get("harvest", ""),
        lookalikes=lookalikes,
        danger=raw.get("danger", ""),
        harm=raw.get("harm", ""),
    )


def validate(catalog: Catalog) -> list[str]:
    """Return a list of problems with the species list (empty when all is well)."""
    problems: list[str] = []
    for s in catalog.by_id.values():
        where = f"{s.id}:"
        if s.rank not in {"species", "genus"}:
            problems.append(f"{where} rank must be 'species' or 'genus'")
        if s.kind not in {"plant", "mushroom"}:
            problems.append(f"{where} kind must be 'plant' or 'mushroom'")
        if len(s.features) < 3:
            problems.append(f"{where} needs at least 3 features")
        if s.rank == "species" and len(s.scientific.split()) != 2:
            problems.append(f"{where} a species name should have two words")
        if s.rank == "genus" and len(s.scientific.split()) != 1:
            problems.append(f"{where} a genus name should be one word")
        if s.role == "edible":
            if s.risk not in RISKS:
                problems.append(f"{where} unknown risk {s.risk!r}")
            if not s.months or any(m < 1 or m > 12 for m in s.months):
                problems.append(f"{where} months must be numbers 1-12")
            for field_name in ("season", "parts", "habitat", "harvest"):
                if not getattr(s, field_name):
                    problems.append(f"{where} missing {field_name}")
            if not s.safety:
                problems.append(f"{where} needs at least one safety note")
            if s.kind == "mushroom" and s.risk != "experts-only":
                problems.append(f"{where} every mushroom must be experts-only")
            seen = set()
            for la in s.lookalikes:
                if la.id == s.id:
                    problems.append(f"{where} lists itself as a lookalike")
                elif la.id not in catalog.by_id:
                    problems.append(f"{where} unknown lookalike {la.id!r}")
                elif catalog.by_id[la.id].danger_level == "deadly" and s.risk == "beginner":
                    problems.append(f"{where} has a deadly lookalike, so it can't be 'beginner'")
                if la.id in seen:
                    problems.append(f"{where} lists {la.id!r} twice")
                seen.add(la.id)
                if not la.sign or not la.tell_apart:
                    problems.append(f"{where} lookalike {la.id!r} needs a sign and tell_apart")
        elif s.role == "lookalike":
            if s.danger not in DANGERS:
                problems.append(f"{where} unknown danger {s.danger!r}")
            if not s.harm:
                problems.append(f"{where} missing harm")
            if not catalog.mimics(s):
                problems.append(f"{where} isn't listed as a lookalike of any edible")
        else:
            problems.append(f"{where} role must be 'edible' or 'lookalike'")
    return problems


def load_catalog(path: Path = SPECIES_FILE) -> Catalog:
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    entries = [_build(r) for r in raw["species"]]
    by_id: dict[str, Species] = {}
    for s in entries:
        if s.id in by_id:
            raise ValueError(f"Duplicate species id: {s.id}")
        by_id[s.id] = s
    edibles = tuple(s for s in entries if s.role == "edible")
    return Catalog(by_id=by_id, edibles=edibles)


@lru_cache(maxsize=1)
def catalog() -> Catalog:
    """The species list, loaded once per app process."""
    return load_catalog()


def load_taxa(path: Path = TAXA_FILE) -> dict[str, dict]:
    """Verified iNaturalist records by species id (empty if the check script hasn't run)."""
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)["taxa"]


@lru_cache(maxsize=1)
def taxa() -> dict[str, dict]:
    return load_taxa()


@lru_cache(maxsize=1)
def usda() -> dict:
    """USDA PLANTS names and links for the app's plants (from scripts/add_usda_plants.py)."""
    if not USDA_FILE.exists():
        return {"plants": {}, "citation": ""}
    with open(USDA_FILE, encoding="utf-8") as f:
        return json.load(f)


def taxa_checked_on(path: Path = TAXA_FILE) -> str:
    """The date scripts/verify_species.py last checked the names ('' if never)."""
    if not path.exists():
        return ""
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("checked_on", "")

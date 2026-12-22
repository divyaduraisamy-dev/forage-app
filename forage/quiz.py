"""Quiz questions.

Each question reviews one edible. The question types, from most to least weight:

  danger_photo  a photo of one of its dangerous lookalikes: can you name it?
  photo_name    a photo of the edible: pick its name (its lookalikes are the wrong answers)
  warning_sign  which clue means you might have the lookalike instead?
  season        when is it in season?
  feature       which description fits it? (always available, as a fallback)
"""

from __future__ import annotations

import random
import re
from dataclasses import asdict, dataclass
from typing import Callable

from forage.species import DANGEROUS, DANGERS, Catalog, Species, months_label

PhotoFn = Callable[[str], list[dict]]  # species id -> photos (may be empty)

QTYPE_LABELS = {
    "danger_photo": "Spot the dangerous lookalike",
    "photo_name": "Name it from a photo",
    "warning_sign": "Warning signs",
    "season": "Seasons",
    "feature": "Key features",
}
WEIGHTS = {"danger_photo": 4, "photo_name": 4, "warning_sign": 2, "season": 1, "feature": 1}


@dataclass
class Option:
    label: str
    correct: bool
    species_id: str | None = None


@dataclass
class Question:
    qtype: str
    species_id: str  # the edible this question reviews
    prompt: str
    options: list[Option]
    explanation: str
    photo: dict | None = None  # url, attribution, observation_url, species_id
    warning: str = ""  # extra warning if the learner picks a dangerous wrong answer

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Question":
        return Question(**{**d, "options": [Option(**o) for o in d["options"]]})


def _lower_first(text: str) -> str:
    """'Smooth, U-shaped…' -> 'smooth, U-shaped…' (only the first letter changes)."""
    return text[:1].lower() + text[1:]


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 3}


def _similar(a: str, b: str) -> bool:
    """True when two descriptions share two or more meaningful words."""
    return len(_words(a) & _words(b)) >= 2


def _fill(
    catalog: Catalog, target: Species, k: int, exclude: set[str], rng: random.Random, prefer: set[str]
) -> list[Species]:
    """Pick k other edibles of the same kind, preferring ones already learned."""
    pool = [s for s in catalog.edibles if s.kind == target.kind and s.id not in exclude]
    rng.shuffle(pool)
    pool.sort(key=lambda s: s.id not in prefer)
    return pool[:k]


def _shuffled(options: list[Option], rng: random.Random) -> list[Option]:
    rng.shuffle(options)
    return options


def photo_name(target, catalog, photos, rng, learned) -> Question | None:
    pics = photos(target.id)
    if not pics:
        return None
    pairs = catalog.lookalikes_of(target)
    rng.shuffle(pairs)
    pairs.sort(key=lambda p: p[1].danger_level not in DANGEROUS)  # dangerous ones first
    distractors = [sp for _, sp in pairs[:2]]
    distractors += _fill(
        catalog, target, 3 - len(distractors), {target.id, *(d.id for d in distractors)}, rng, learned
    )
    options = [Option(target.name, True, target.id)] + [Option(d.name, False, d.id) for d in distractors]
    explanation = f"It's **{target.name}**. Look for: " + " · ".join(target.features[:3]) + "."
    warning = ""
    if pairs:
        la, sp = pairs[0]
        explanation += f"\n\nDon't confuse it with **{sp.name}**: {_lower_first(la.sign)}."
        if sp.danger_level in DANGEROUS:
            warning = f"{sp.name} is {DANGERS[sp.danger].lower()}. {sp.harm}"
    return Question(
        qtype="photo_name",
        species_id=target.id,
        prompt="What is this?",
        options=_shuffled(options, rng),
        explanation=explanation,
        photo={**rng.choice(pics), "species_id": target.id},
        warning=warning,
    )


def danger_photo(target, catalog, photos, rng, learned) -> Question | None:
    pairs = [(la, sp) for la, sp in catalog.lookalikes_of(target) if sp.danger_level in DANGEROUS]
    rng.shuffle(pairs)
    for la, sp in pairs:
        pics = photos(sp.id)
        if pics:
            break
    else:
        return None
    others = [s for _, s in catalog.lookalikes_of(target) if s.id != sp.id]
    distractors = [target] + others[:2]
    if len(distractors) < 3:
        extra = [
            s
            for s in catalog.lookalike_only
            if s.kind == target.kind and s.danger_level in DANGEROUS
            and s.id not in {sp.id, *(d.id for d in distractors)}
        ]
        rng.shuffle(extra)
        distractors += extra[: 3 - len(distractors)]
    options = [Option(sp.name, True, sp.id)] + [Option(d.name, False, d.id) for d in distractors]
    return Question(
        qtype="danger_photo",
        species_id=target.id,
        prompt=f"You're out looking for **{target.name}** and find this. What is it?",
        options=_shuffled(options, rng),
        explanation=(
            f"It's **{sp.name}** ({DANGERS[sp.danger].lower()}). {sp.harm}\n\n"
            f"**Telling it from {target.name}:** {la.tell_apart}"
        ),
        photo={**rng.choice(pics), "species_id": sp.id},
        warning=(
            f"Mistaking {sp.name} for {target.name} is exactly the error that poisons people. "
            f"Check: {_lower_first(la.sign)}."
        ),
    )


def warning_sign(target, catalog, photos, rng, learned) -> Question | None:
    pairs = catalog.lookalikes_of(target)
    if not pairs:
        return None
    rng.shuffle(pairs)
    pairs.sort(key=lambda p: p[1].danger_level not in DANGEROUS)
    la, sp = pairs[0]
    lookalike_word = sp.name.lower().split()[-1]
    true_features = [
        f for f in target.features if lookalike_word not in f.lower() and not _similar(f, la.sign)
    ]
    if len(true_features) < 2:
        return None
    wrong = rng.sample(true_features, k=min(3, len(true_features)))
    options = [Option(la.sign, True, sp.id)] + [Option(f, False, target.id) for f in wrong]
    return Question(
        qtype="warning_sign",
        species_id=target.id,
        prompt=(
            f"You think you've found **{target.name}**. Which of these is a sign it could be "
            f"**{sp.name}** instead?"
        ),
        options=_shuffled(options, rng),
        explanation=f"{la.tell_apart}\n\nThe other answers describe {target.name} itself.",
    )


def season(target, catalog, photos, rng, learned) -> Question | None:
    label = months_label(target.months)
    mine = set(target.months)
    labels = []
    for s in catalog.edibles:
        other = months_label(s.months)
        if s.id == target.id or other == label:
            continue
        theirs = set(s.months)
        if len(mine & theirs) / len(mine | theirs) <= 0.34:
            labels.append(other)
    labels = list(dict.fromkeys(labels))
    if len(labels) < 2:
        return None
    rng.shuffle(labels)
    options = [Option(label, True, target.id)] + [Option(lb, False) for lb in labels[:3]]
    return Question(
        qtype="season",
        species_id=target.id,
        prompt=f"When is **{target.name}** usually in season in the Northeast?",
        options=_shuffled(options, rng),
        explanation=f"{target.season}.",
    )


def feature(target, catalog, photos, rng, learned) -> Question | None:
    right = rng.choice(target.features)
    candidates = [
        (f, s)
        for s in catalog.edibles
        if s.kind == target.kind and s.id != target.id
        for f in s.features
        if not any(_similar(f, mine) for mine in target.features)
    ]
    rng.shuffle(candidates)
    seen_species: set[str] = set()
    wrong = []
    for f, s in candidates:
        if s.id not in seen_species:
            wrong.append((f, s))
            seen_species.add(s.id)
        if len(wrong) == 3:
            break
    options = [Option(right, True, target.id)] + [Option(f, False, s.id) for f, s in wrong]
    return Question(
        qtype="feature",
        species_id=target.id,
        prompt=f"Which of these describes **{target.name}**?",
        options=_shuffled(options, rng),
        explanation=f"{target.name}: " + " · ".join(target.features) + ".",
    )


BUILDERS = {
    "danger_photo": danger_photo,
    "photo_name": photo_name,
    "warning_sign": warning_sign,
    "season": season,
    "feature": feature,
}


def _weighted_order(rng: random.Random) -> list[str]:
    items = list(WEIGHTS.items())
    order = []
    while items:
        total = sum(w for _, w in items)
        pick = rng.uniform(0, total)
        running = 0.0
        for i, (name, weight) in enumerate(items):
            running += weight
            if pick <= running:
                order.append(name)
                items.pop(i)
                break
    return order


def make_question(
    target: Species,
    catalog: Catalog,
    photos: PhotoFn,
    rng: random.Random | None = None,
    learned: set[str] | None = None,
) -> Question:
    """Build one question for `target`, trying question types in weighted random order."""
    rng = rng or random.Random()
    learned = learned or set()
    for qtype in _weighted_order(rng):
        question = BUILDERS[qtype](target, catalog, photos, rng, learned)
        if question is not None:
            return question
    raise RuntimeError(f"Couldn't build any question for {target.id}")  # feature() always works

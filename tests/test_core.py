"""Checks for the parts that must not quietly break: content, scheduling, quizzes, lookups."""

import datetime as dt
import random

import pytest

from forage import fallingfruit, geocode, inat, quiz, srs
from forage.progress import Progress
from forage.species import DANGEROUS, load_catalog, load_taxa, months_label, validate

TODAY = dt.date(2026, 12, 22)


@pytest.fixture(scope="module")
def cat():
    return load_catalog()


# --- content -------------------------------------------------------------------------
def test_species_list_is_valid(cat):
    assert validate(cat) == []


def test_every_species_is_verified_against_inaturalist(cat):
    verified = load_taxa()
    assert set(verified) == set(cat.by_id), "run scripts/verify_species.py"
    for sid, record in verified.items():
        assert record["name"].lower() == cat.get(sid).scientific.lower()
        assert record["iconic"] == ("Fungi" if cat.get(sid).kind == "mushroom" else "Plantae")


def test_every_plant_has_a_usda_record(cat):
    from forage.species import usda

    plants = usda()["plants"]
    for s in cat.by_id.values():
        if s.kind == "plant":
            assert s.id in plants, f"{s.id}: run scripts/add_usda_plants.py"
            assert plants[s.id]["url"].startswith("https://plants.usda.gov/plant-profile/")
        else:
            assert s.id not in plants


def test_mushrooms_and_deadly_lookalikes_are_never_beginner(cat):
    for s in cat.edibles:
        if s.kind == "mushroom":
            assert s.risk == "experts-only"
        if any(other.danger_level == "deadly" for _, other in cat.lookalikes_of(s)):
            assert s.risk != "beginner", s.id


def test_months_label():
    assert months_label([3, 4, 5, 9, 10, 11]) == "Mar–May, Sep–Nov"
    assert months_label([10, 11, 12, 1, 2, 3]) == "Oct–Mar"
    assert months_label([6, 8, 9, 10, 11, 12, 1, 2]) == "Jun, Aug–Feb"
    assert months_label(list(range(1, 13))) == "All year"


# --- spaced review ---------------------------------------------------------------------
def test_leitner_boxes():
    assert srs.next_review(0, True, TODAY) == (1, TODAY + dt.timedelta(days=1))
    assert srs.next_review(3, True, TODAY) == (4, TODAY + dt.timedelta(days=14))
    assert srs.next_review(6, True, TODAY) == (6, TODAY + dt.timedelta(days=60))
    assert srs.next_review(5, False, TODAY) == (1, TODAY + dt.timedelta(days=1))


def test_progress_schedule(tmp_path):
    p = Progress(tmp_path / "progress.db")
    p.learn("dandelion", TODAY)
    assert p.due(TODAY, new=True) == ["dandelion"]

    first = p.record("dandelion", "photo_name", True, TODAY)
    assert first["scheduled"] and first["box"] == 1
    assert p.due(TODAY) == []

    # A second right answer the same day is practice: the box doesn't move.
    again = p.record("dandelion", "season", True, TODAY)
    assert not again["scheduled"] and again["box"] == 1

    tomorrow = TODAY + dt.timedelta(days=1)
    assert p.due(tomorrow, new=False) == ["dandelion"]
    assert p.record("dandelion", "feature", True, tomorrow)["box"] == 2

    # Right answers before the due date don't move it; a miss sends it back to box 1.
    early = tomorrow + dt.timedelta(days=1)
    assert not p.record("dandelion", "feature", True, early)["scheduled"]
    miss = p.record("dandelion", "danger_photo", False, early)
    assert miss["scheduled"] and miss["box"] == 1

    assert p.streak(early) == 3
    assert p.accuracy(early) == (4, 5)
    p.set_daily_goal(4)
    assert p.daily_goal() == 4


# --- quizzes --------------------------------------------------------------------------
def fake_photos(species_id):
    return [{"url": f"https://example.test/{species_id}.jpg", "attribution": "(c) someone",
             "license_code": "cc-by", "observation_url": "https://example.test/obs"}]


def no_photos(species_id):
    return []


@pytest.mark.parametrize("builder", list(quiz.BUILDERS))
def test_every_question_type_has_one_right_answer(cat, builder):
    rng = random.Random(7)
    built = 0
    for s in cat.edibles:
        q = quiz.BUILDERS[builder](s, cat, fake_photos, rng, set())
        if q is None:
            continue
        built += 1
        assert sum(o.correct for o in q.options) == 1, (builder, s.id)
        labels = [o.label for o in q.options]
        assert len(labels) == len(set(labels)) >= 3, (builder, s.id, labels)
    assert built > 0


def test_danger_photo_shows_a_dangerous_lookalike(cat):
    q = quiz.danger_photo(cat.get("wild-carrot"), cat, fake_photos, random.Random(1), set())
    assert q.photo["species_id"] in {"poison-hemlock", "water-hemlock"}
    right = next(o for o in q.options if o.correct)
    assert cat.get(right.species_id).danger_level in DANGEROUS
    assert any(o.species_id == "wild-carrot" and not o.correct for o in q.options)


def test_questions_work_offline(cat):
    rng = random.Random(3)
    for s in cat.edibles:
        q = quiz.make_question(s, cat, no_photos, rng)
        assert q.photo is None
        assert quiz.Question.from_dict(q.to_dict()) == q


# --- place search and sightings ---------------------------------------------------------
def test_coordinates_and_addresses():
    assert geocode.parse_coordinates("42.65, -73.75") == (42.65, -73.75)
    assert geocode.parse_coordinates("42.65 -73.75") == (42.65, -73.75)
    assert geocode.parse_coordinates("142.0, 10") is None
    assert geocode.parse_coordinates("Ithaca, NY") is None
    assert geocode.looks_like_street_address("123 Main St, Springfield")
    assert geocode.looks_like_street_address("12B Elm Road")
    assert not geocode.looks_like_street_address("Letchworth State Park")
    assert not geocode.looks_like_street_address("Ithaca, NY")


def test_nearby_counts_roll_species_up_to_genus(monkeypatch, tmp_path):
    from forage.http import Cache

    monkeypatch.setattr(inat, "_cache", Cache(tmp_path / "cache.db"))
    morchella, carrot = 56830, 76610
    response = {
        "total_results": 3,
        "results": [
            {"count": 51, "taxon": {"id": 133686, "ancestor_ids": [48460, 56830, 133686]}},
            {"count": 43, "taxon": {"id": 462132, "ancestor_ids": [48460, 56830, 462132]}},
            {"count": 7, "taxon": {"id": carrot, "ancestor_ids": [48460, carrot]}},
        ],
    }
    seen = {}

    def fake_get_json(url, params, ttl_seconds, use_cache=True):
        seen.update(params)
        return response

    monkeypatch.setattr(inat._client, "get_json", fake_get_json)
    counts = inat.nearby_counts(40.71284, -74.00601, 10, [morchella, carrot], month=12)
    assert counts == {morchella: 94, carrot: 7}
    assert seen["lat"] == 40.713 and seen["month"] == 12 and seen["quality_grade"] == "research"

    # The second time comes from the cache, without asking iNaturalist again.
    seen.clear()
    assert inat.nearby_counts(40.71284, -74.00601, 10, [morchella, carrot], month=12) == counts
    assert seen == {}


def test_distance_km():
    # Albany to Syracuse is about 200 km in a straight line.
    assert 195 < fallingfruit.distance_km(42.6526, -73.7562, 43.0481, -76.1474) < 205


# --- local vs online --------------------------------------------------------------------
def test_local_or_online(monkeypatch):
    from forage import mode

    assert mode.is_local_url("http://localhost:8565/")
    assert mode.is_local_url("http://127.0.0.1:8565/library")
    assert mode.is_local_url("http://forage.localhost:8565")
    assert mode.is_local_url(None)  # no browser: scripts and tests count as local
    assert not mode.is_local_url("https://forage-app.streamlit.app/")
    assert not mode.is_local_url("https://localhost.example.com/")

    monkeypatch.setenv("FORAGE_MODE", "online")
    assert mode.is_online()
    monkeypatch.setenv("FORAGE_MODE", "local")
    assert not mode.is_online()


def test_place_search_can_be_switched_off(monkeypatch):
    monkeypatch.setattr(geocode, "GEOCODER_URL", "")
    assert not geocode.enabled()
    monkeypatch.setattr(geocode, "GEOCODER_URL", "https://nominatim.openstreetmap.org/search")
    assert geocode.enabled()

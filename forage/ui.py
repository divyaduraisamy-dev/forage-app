"""Shared pieces of the app's pages: safety notes, badges, photos and species cards."""

from __future__ import annotations

import datetime as dt
import html
import sys

import streamlit as st

from forage import inat, style
from forage.species import DANGERS, DANGEROUS, RISKS, Species, catalog, months_label, taxa, usda

POISON_HELP = "1-800-222-1222"
RISK_COLORS = {"beginner": "green", "take-care": "orange", "experts-only": "red"}
RISK_ICONS = {
    "beginner": ":material/check_circle:",
    "take-care": ":material/warning:",
    "experts-only": ":material/dangerous:",
}
DANGER_COLORS = {"deadly": "red", "toxic": "red", "irritant": "orange", "avoid": "gray", "harmless": "green"}
DANGER_ORDER = {"deadly": 0, "toxic": 1, "irritant": 2, "avoid": 3, "harmless": 4}

MUSHROOM_RULES = [
    "Never eat a wild mushroom unless an expert has identified that exact mushroom in person. "
    "Photos, apps and this card are not enough.",
    "Check everything: cap, underside (gills, pores or ridges), stem, the very base (dig it up), "
    "smell, spore print, and what it grows on.",
    "Cook wild mushrooms thoroughly. The first time, eat only a little: some people react even to "
    "good edibles.",
    "Keep one uncooked mushroom in the fridge in case anyone gets sick. It helps doctors and poison "
    "centers.",
    "A local mushroom club is the best way to learn: the North American Mycological Association "
    "lists clubs at namyco.org.",
]


# --- small pieces -------------------------------------------------------------------
def safety_banner() -> None:
    st.warning(
        "**Learning tool only.** Never eat a wild plant or mushroom because of this app. "
        "Confirm every find in person with a local expert. When in doubt, throw it out.  \n"
        f"Poison emergency (US): call **Poison Help {POISON_HELP}**, or **911** if someone has "
        "trouble breathing, has a seizure or collapses.",
        icon=":material/health_and_safety:",
    )


def step_label(n: int, total: int) -> None:
    """'STEP 1 OF 3' above a step's heading, as in the Recipe Finder."""
    st.markdown(f"<p class='step-label'>Step {n} of {total}</p>", unsafe_allow_html=True)


def risk_badge(risk: str) -> str:
    label = RISKS[risk][0]
    return f":{RISK_COLORS[risk]}-badge[{RISK_ICONS[risk]} {label}]"


def danger_badge(danger: str) -> str:
    icon = ":material/skull:" if danger == "deadly" else ""
    return f":{DANGER_COLORS[danger]}-badge[{icon} {DANGERS[danger]}]".replace("[ ", "[")


def in_season(s: Species, today: dt.date | None = None) -> bool:
    today = today or dt.date.today()
    return today.month in s.months


def badges(s: Species, learned: bool = False) -> str:
    parts = [risk_badge(s.risk) if s.is_edible else danger_badge(s.danger)]
    parts.append(":violet-badge[:material/nest_eco_leaf: Mushroom]" if s.kind == "mushroom" else "")
    if s.is_edible and in_season(s):
        parts.append(":green-badge[:material/calendar_month: In season now]")
    if learned:
        parts.append(":blue-badge[:material/school: Learned]")
    return " ".join(p for p in parts if p)


# --- photos -----------------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner=False)
def _photos_for_taxon(taxon_id: int) -> list[dict]:
    return inat.photos(taxon_id)  # raises when offline, so failures aren't cached


def species_photos(species_id: str) -> list[dict]:
    """Openly licensed iNaturalist photos for a species ([] if unavailable)."""
    record = taxa().get(species_id)
    if not record:
        return []
    try:
        return _photos_for_taxon(record["taxon_id"])
    except Exception as err:  # noqa: BLE001 (offline or API trouble: show the card without photos)
        print(f"[forage] photos unavailable for {species_id}: {err!r}", file=sys.stderr)
        return []


def photo(p: dict, *, reveal: bool = True, label: str = "", height: int = 220) -> None:
    """A photo, cropped to an even height, with its credit and license.

    reveal=False is for quiz photos: no link or label that would give the answer away.
    """
    credit = html.escape(p.get("attribution") or "Photographer on iNaturalist")
    if reveal:
        source = f' · <a href="{html.escape(p["observation_url"])}" target="_blank">iNaturalist</a>'
    else:
        source = " · iNaturalist"
    title = (
        f'<div style="font-weight:600;font-size:0.9rem;margin-bottom:4px">{html.escape(label)}</div>'
        if label and reveal
        else ""
    )
    alt = html.escape(label) if label and reveal else "Photo for this question"
    st.markdown(
        f'<figure style="margin:0 0 0.6rem 0">{title}'
        f'<img src="{html.escape(p["url"])}" alt="{alt}" loading="lazy" '
        f'style="width:100%;height:{height}px;object-fit:cover;border-radius:10px;display:block">'
        f'<figcaption style="font-size:0.72rem;opacity:0.75;margin-top:4px;line-height:1.3">'
        f"Photo {credit}{source}</figcaption></figure>",
        unsafe_allow_html=True,
    )


def photo_row(species_id: str, count: int = 3) -> None:
    pics = species_photos(species_id)[:count]
    if not pics:
        st.caption(":material/cloud_off: Photos aren't available right now (no connection?).")
        return
    for col, p in zip(st.columns(count), pics):
        with col:
            photo(p, height=200)


# --- cards ------------------------------------------------------------------------
def references(s: Species) -> None:
    record = taxa().get(s.id) or {}
    links = []
    if record.get("inat_url"):
        links.append(f"[iNaturalist]({record['inat_url']})")
    if record.get("gobotany_url"):
        links.append(f"[Go Botany (Native Plant Trust)]({record['gobotany_url']})")
    plant = usda()["plants"].get(s.id)
    if plant:
        links.append(f"[USDA PLANTS, with a state map]({plant['url']})")
    if record.get("wikipedia_url"):
        links.append(f"[Wikipedia]({record['wikipedia_url']})")
    if s.kind == "mushroom":
        links.append("[Find a mushroom club (NAMA)](https://namyco.org/)")
    if links:
        st.markdown("**Check it yourself:** " + " · ".join(links))


def usda_name_note(s: Species) -> str:
    """'USDA PLANTS lists it as Sambucus nigra ssp. canadensis.' when the names differ."""
    plant = usda()["plants"].get(s.id)
    if not plant or plant["usda_name"] == s.scientific:
        return ""
    words = plant["usda_name"].split()
    styled = " ".join(w if w in {"ssp.", "var.", "subsp."} else f"*{w}*" for w in words)
    return f"USDA PLANTS and some guides call it {styled}."


def mushroom_rules() -> None:
    st.error(
        "**Mushroom rules: read every time**\n\n" + "\n".join(f"- {r}" for r in MUSHROOM_RULES),
        icon=":material/dangerous:",
    )


def lookalike_panel(s: Species) -> None:
    """The edible's lookalikes, dangerous ones first, each with photos side by side."""
    cat = catalog()
    pairs = sorted(cat.lookalikes_of(s), key=lambda p: DANGER_ORDER[p[1].danger_level])
    dangerous = [p for p in pairs if p[1].danger_level in DANGEROUS]
    title = (
        f"Dangerous lookalikes ({len(dangerous)})"
        if dangerous
        else "Lookalikes (none dangerous)"
    )
    with style.card(f"lookalikes_{s.id}", danger=bool(dangerous)):
        st.markdown(f"#### {title}")
        if not pairs:
            st.info(
                "No well-known lookalike in this region. Still confirm the ID in person with a "
                "local expert before eating anything.",
                icon=":material/info:",
            )
            return
        mine = species_photos(s.id)
        for la, other in pairs:
            level = other.danger_level
            st.markdown(
                f"**{other.name}** *({other.scientific})* {danger_badge(level)}"
                + (" · also edible" if other.is_edible else "")
            )
            left, right, text = st.columns([2, 2, 4])
            theirs = species_photos(other.id)
            with left:
                if theirs:
                    photo(theirs[0], label=other.name, height=170)
            with right:
                if mine:
                    photo(mine[min(1, len(mine) - 1)], label=s.name, height=170)
            with text:
                if other.role == "lookalike":
                    st.markdown(f"**What it does:** {other.harm}")
                st.markdown(f"**Warning sign:** {la.sign}.")
                st.markdown(f"**How to tell them apart:** {la.tell_apart}")
            st.divider()


def species_card(s: Species, *, learned: bool = False) -> None:
    """Everything to learn about one edible."""
    st.markdown(f"## {s.name}")
    sub = f"*{s.scientific}*" + (" (genus)" if s.rank == "genus" else "")
    if s.also_called:
        sub += f" · also called {s.also_called}"
    st.markdown(sub)
    if note := usda_name_note(s):
        st.caption(note)
    st.markdown(badges(s, learned))
    st.caption(f"{RISKS[s.risk][0]}: {RISKS[s.risk][1]}")
    if s.kind == "mushroom":
        mushroom_rules()
    photo_row(s.id)

    left, right = st.columns([3, 2])
    with left:
        st.markdown("#### How to recognize it")
        st.markdown("\n".join(f"- {f}" for f in s.features))
    with right:
        st.markdown("#### When and where")
        st.markdown(
            f"**Season:** {s.season} ({months_label(s.months)})  \n"
            f"**Eaten:** {s.parts}  \n"
            f"**Grows in:** {s.habitat}"
        )

    lookalike_panel(s)

    st.markdown("#### Before you eat")
    st.markdown("\n".join(f"- {note}" for note in s.safety))
    st.markdown(
        "- Confirm the ID in person with a local expert. Never rely on this app alone.\n"
        "- Ask permission on private land, follow park rules, and avoid roadsides, sprayed lawns "
        "and polluted water."
    )
    st.markdown(f"#### Harvest kindly\n{s.harvest}")
    references(s)


def lookalike_card(s: Species) -> None:
    """One dangerous (or harmless) lookalike, with what it's mistaken for."""
    cat = catalog()
    st.markdown(f"## {s.name}")
    st.markdown(f"*{s.scientific}*" + (f" · also called {s.also_called}" if s.also_called else ""))
    if note := usda_name_note(s):
        st.caption(note)
    st.markdown(badges(s))
    if s.kind == "mushroom":
        mushroom_rules()
    st.markdown(f"**What it does:** {s.harm}")
    photo_row(s.id)
    left, right = st.columns([3, 2])
    with left:
        st.markdown("#### How to recognize it")
        st.markdown("\n".join(f"- {f}" for f in s.features))
    with right:
        st.markdown("#### Where it grows")
        st.markdown(s.habitat)
    st.markdown("#### Mistaken for")
    for edible in cat.mimics(s):
        la = next(la for la in edible.lookalikes if la.id == s.id)
        st.markdown(f"- **{edible.name}**: {la.tell_apart}")
    references(s)

"""The app's look, matching the MACSC Recipe Finder: cream and black, big text, light or dark.

Light is Streamlit's own theme (.streamlit/config.toml); dark is painted over it here. The Text
size switch and the light / dark button sit at the top of every page (settings_bar). As in the
Recipe Finder, the choice lasts while the browser tab is open.
"""

from __future__ import annotations

import streamlit as st

# The Recipe Finder's colours. ok / caution / danger are its keep / cut / toss shades: they
# outline alerts and danger cards, always next to words, never as the only sign.
PALETTES = {
    "light": {
        "bg": "#F2EAD3", "fg": "#000000", "soft": "#E6DBBC",
        "line": "rgba(0, 0, 0, 0.45)", "muted": "rgba(0, 0, 0, 0.72)",
        "ok": "#1b6a33", "caution": "#8a4f00", "danger": "#b0241a",
    },
    "dark": {
        "bg": "#000000", "fg": "#F2EAD3", "soft": "#1A1A1A",
        "line": "rgba(242, 234, 211, 0.5)", "muted": "rgba(242, 234, 211, 0.8)",
        "ok": "#8fd8a3", "caution": "#f3c46b", "danger": "#ff9a90",
    },
}
TEXT_SIZES = {"normal": 18, "large": 21, "xlarge": 25}  # px for 1rem
SIZE_LABELS = {"normal": "A", "large": "A+", "xlarge": "A++"}


def color_mode() -> str:
    return st.session_state.get("color_mode", "light")


def is_dark() -> bool:
    return color_mode() == "dark"


def flip_colors() -> None:
    st.session_state.color_mode = "light" if is_dark() else "dark"


def card(name: str, *, danger: bool = False):
    """A box with the Recipe Finder's rounded outline (red when it's about danger).

    `name` has to be unique on the page.
    """
    return st.container(border=True, key=f"{'dangercard' if danger else 'card'}_{name}")


def settings_bar() -> None:
    """The page's styling, then the Text size switch and the light / dark button."""
    st.session_state.setdefault("text_size", "large")
    st.session_state.setdefault("color_mode", "light")
    st.html(page_css(st.session_state.color_mode, st.session_state.text_size))
    bar = st.container(horizontal=True, wrap=True, gap="medium", vertical_alignment="bottom", key="settings")
    bar.segmented_control("Text size", list(TEXT_SIZES), key="text_size", required=True,
                          format_func=SIZE_LABELS.get, width="content")
    invert = bar.container(gap="xsmall", width="content", key="invert_box")
    invert.markdown("<p class='invert-label'>Adjust website color</p>", unsafe_allow_html=True)
    invert.button("Adjust website color", key="invert", on_click=flip_colors)


def page_css(mode: str, size: str) -> str:
    """The styling for a colour mode ("light" or "dark") and a text size."""
    colors = PALETTES[mode]
    variables = "".join(f"--{name}: {value};" for name, value in colors.items())
    return f"""<style>
    :root {{ {variables} }}
    html {{ font-size: {TEXT_SIZES[size]}px !important; }}

    /* Colours (light is Streamlit's own theme; dark is painted over it) */
    .stApp, [data-testid="stHeader"], [data-testid="stBottomBlockContainer"] {{
        background: var(--bg) !important; color: var(--fg) !important;
    }}
    .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6, .stApp p, .stApp li,
    .stApp label, .stApp span, [data-testid="stMarkdownContainer"] {{ color: var(--fg); }}

    /* Big, readable text */
    .stApp p, .stApp li, .stApp label, .stApp input {{ font-size: 1rem; line-height: 1.55; }}
    .stApp h1 {{ font-size: 2.3rem; line-height: 1.15; padding-bottom: 0.2rem; }}
    .stApp h2 {{ font-size: 1.75rem; }}
    .stApp h3 {{ font-size: 1.35rem; }}
    .stApp h4 {{ font-size: 1.2rem; }}
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{
        color: var(--muted) !important; font-size: 0.9rem;
    }}
    [data-testid="stWidgetLabel"] p {{ font-size: 1.15rem !important; font-weight: 600; }}
    .step-label {{ font-size: 0.95rem; font-weight: 600; letter-spacing: 0.06em;
                   text-transform: uppercase; color: var(--muted) !important; margin: 0.4rem 0 -0.6rem; }}
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
        font-family: "Londrina Solid", sans-serif; color: var(--fg) !important;
    }}
    [data-testid="stMetricValue"] p {{ font-size: inherit !important; line-height: 1.15; }}
    [data-testid="stMetricLabel"] p {{ font-size: 1rem; }}
    /* Numbers and their labels wrap in narrow columns instead of being cut off */
    [data-testid="stMetricValue"] > div, [data-testid="stMetricLabel"] * {{
        white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
    }}
    [data-testid="stMarkdownContainer"] a, [data-testid="stCaptionContainer"] a {{
        color: var(--fg) !important; text-decoration: underline; text-underline-offset: 0.18em;
    }}

    /* Buttons: big pills, outlined; the main action is filled */
    .stButton > button, .stFormSubmitButton > button, [data-testid^="stBaseLinkButton"],
    [data-testid="stPageLink-NavLink"] {{
        min-height: 3rem; padding: 0.55rem 1.4rem; border-radius: 999px;
        border: 2px solid var(--fg); background: transparent; color: var(--fg);
    }}
    [data-testid="stPageLink-NavLink"] {{ justify-content: center; }}
    /* Long labels wrap instead of being cut off, at every text size */
    .stButton > button, .stFormSubmitButton > button, [data-testid^="stBaseLinkButton"] {{ height: auto; }}
    .stButton > button p, .stFormSubmitButton > button p, [data-testid^="stBaseLinkButton"] p,
    .stButton > button div, .stFormSubmitButton > button div, [data-testid^="stBaseLinkButton"] div {{
        white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
    }}
    .stButton > button p, .stFormSubmitButton > button p, [data-testid^="stBaseLinkButton"] p,
    [data-testid="stPageLink-NavLink"] p {{ font-size: 1.05rem; font-weight: 600; }}
    .stButton > button:not([data-testid^="stBaseButton-primary"]):hover,
    .stFormSubmitButton > button:not([data-testid^="stBaseButton-primary"]):hover,
    [data-testid="stBaseLinkButton-secondary"]:hover, [data-testid="stPageLink-NavLink"]:hover {{
        background: var(--soft) !important; color: var(--fg); border-color: var(--fg);
    }}
    .stApp [data-testid^="stBaseButton-primary"] {{ background: var(--fg) !important; color: var(--bg); }}
    .stApp [data-testid^="stBaseButton-primary"] * {{ color: var(--bg) !important; }}
    .stApp [data-testid^="stBaseButton-primary"]:hover {{ opacity: 0.85; }}
    .stApp button:disabled {{ opacity: 0.45; }}

    /* Tap-to-choose chips (pills and segmented controls) */
    [data-variant="pills"], [data-variant="segmented_control"] {{
        min-height: 2.9rem; padding: 0.45rem 1.05rem; border: 2px solid var(--line) !important;
        background: transparent !important; color: var(--fg) !important;
    }}
    [data-variant="pills"] p, [data-variant="segmented_control"] p {{
        font-size: 1.05rem; color: inherit !important;
    }}
    [data-variant="pills"][aria-pressed="true"], [data-variant="segmented_control"][aria-checked="true"] {{
        background: var(--fg) !important; color: var(--bg) !important; border-color: var(--fg) !important;
    }}
    [data-variant="pills"][aria-pressed="true"] *, [data-variant="segmented_control"][aria-checked="true"] * {{
        color: var(--bg) !important;
    }}
    [data-variant="pills"][aria-pressed="true"] p::before,
    [data-variant="segmented_control"][aria-checked="true"] p::before {{ content: "✓ "; }}
    [data-variant="pills"]:hover, [data-variant="segmented_control"]:hover {{ border-color: var(--fg) !important; }}

    /* Text boxes and lists */
    [data-baseweb="input"], [data-baseweb="base-input"], .stApp input, .stApp textarea,
    [data-testid="stSelectbox"] [role="group"] {{
        background: var(--soft) !important; color: var(--fg) !important; border-color: var(--line) !important;
    }}
    [data-baseweb="input"], [data-testid="stSelectbox"] [role="group"] {{ min-height: 3rem; }}
    .stApp input::placeholder {{ color: var(--muted) !important; }}
    [data-testid="stNumberInputContainer"] {{ background: var(--soft) !important; }}
    [data-testid^="stNumberInputStep"] {{ color: var(--fg) !important; }}
    [data-testid^="stNumberInputStep"]:hover {{ background: var(--fg) !important; color: var(--bg) !important; }}
    [data-testid="stRadio"] label p {{ font-size: 1.1rem; }}

    /* Cards: the Recipe Finder's rounded outline; a red one when it's about danger */
    [class*="st-key-card_"], [class*="st-key-dangercard_"] {{
        border: 2px solid var(--line) !important; border-radius: 14px !important;
    }}
    [class*="st-key-dangercard_"] {{ border-color: var(--danger) !important; }}

    /* Messages keep their meaning in a coloured outline: red danger, amber caution, green right */
    [data-testid="stAlertContainer"] {{
        background: var(--soft) !important; border: 2px solid var(--line); border-radius: 14px;
    }}
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {{ border-color: var(--caution); }}
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) {{ border-color: var(--danger); }}
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {{ border-color: var(--ok); }}
    [data-testid="stAlertContainer"] p, [data-testid="stAlertContainer"] li {{ font-size: 1.05rem; }}
    [data-testid="stAlertContainer"] p, [data-testid="stAlertContainer"] li, [data-testid="stAlertContainer"] strong,
    [data-testid^="stAlertContent"] {{ color: var(--fg) !important; }}
    [data-testid="stAlertContentWarning"] [data-testid="stAlertDynamicIcon"] {{ color: var(--caution) !important; }}
    [data-testid="stAlertContentError"] [data-testid="stAlertDynamicIcon"] {{ color: var(--danger) !important; }}
    [data-testid="stAlertContentSuccess"] [data-testid="stAlertDynamicIcon"] {{ color: var(--ok) !important; }}
    [data-testid="stAlertContentInfo"] [data-testid="stAlertDynamicIcon"] {{ color: var(--fg) !important; }}

    /* Risk and danger badges: outlined pills in their safety colour, like the Recipe Finder's
       keep / toss labels (on a cream chip in dark mode, so the colour stays readable) */
    .stApp .stMarkdownBadge {{
        background: {"var(--fg)" if mode == "dark" else "transparent"} !important;
        border: 2px solid currentColor; border-radius: 999px; font-weight: 700; padding: 0.05em 0.6em;
    }}
    .stApp .stMarkdownBadge span {{ color: inherit !important; }}

    /* Tabs, progress bars, dividers */
    [data-testid="stTab"] p {{ font-size: 1.1rem; }}
    [data-testid="stTab"][aria-selected="true"] p {{ font-weight: 700; }}
    [data-testid="stProgressBarTrack"] {{ background: var(--soft) !important; }}
    [data-testid="stProgressBarTrack"] > div {{ background: var(--fg) !important; }}
    hr {{ border-color: var(--line) !important; }}

    /* The side menu: the same pages as before, in the soft cream (or dark grey) */
    [data-testid="stSidebar"] {{ background: var(--soft) !important; }}
    [data-testid="stSidebar"] [data-baseweb="input"], [data-testid="stSidebar"] [data-baseweb="base-input"],
    [data-testid="stSidebar"] input, [data-testid="stSidebar"] [data-testid="stProgressBarTrack"],
    [data-testid="stSidebar"] [data-testid="stNumberInputContainer"] {{
        background: var(--bg) !important;
    }}
    [data-testid="stSidebarNavLink"][aria-current="page"], [data-testid="stSidebarNavLink"]:hover {{
        background: var(--bg) !important;
    }}
    /* Page names wrap instead of being cut off at the bigger text sizes */
    [data-testid="stSidebarNavLink"] {{ height: auto; }}
    [data-testid="stSidebarNavLink"] span, [data-testid="stSidebarNavLink"] .stMarkdownEllipsis {{
        white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
    }}
    [data-testid="stSidebarNavLink"] [data-testid="stIconMaterial"],
    [data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"],
    [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {{ color: var(--fg) !important; }}

    /* Clear keyboard focus */
    .stApp button:focus-visible, .stApp input:focus-visible, .stApp a:focus-visible {{
        outline: 3px solid var(--fg) !important; outline-offset: 3px;
    }}

    /* Start just below the header bar (3.75rem), so the settings strip isn't hidden under it */
    [data-testid="stMainBlockContainer"] {{ padding-top: 4.25rem !important; }}

    /* The settings strip stays the same small size whatever the text size */
    .st-key-settings {{ gap: 0.5rem 1.2rem !important; }}
    .st-key-settings [data-testid="stWidgetLabel"] p {{ font-size: 15px !important; }}
    .st-key-settings [data-variant="segmented_control"] {{ min-height: 44px; padding: 4px 14px; }}
    .st-key-settings [data-variant="segmented_control"] p {{ font-size: 17px !important; }}
    /* Colour switch: one button showing a half-filled circle, like the Recipe Finder */
    .st-key-invert_box .invert-label {{ font-size: 15px !important; font-weight: 600; margin: 0 0 0.25rem; }}
    .st-key-invert button {{
        width: 44px; height: 44px; min-height: 44px; padding: 0; border-radius: 50%;
        background: transparent !important; border: none !important;
        display: flex; align-items: center; justify-content: center;
    }}
    .st-key-invert button > div, .st-key-invert button p {{
        position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0);
    }}
    .st-key-invert button::before {{
        content: ""; display: block; flex: 0 0 30px; width: 30px; height: 30px; box-sizing: border-box;
        border-radius: 50%; border: 2px solid var(--fg);
        background: linear-gradient(90deg, var(--fg) 50%, transparent 50%);
    }}
    .st-key-invert button:hover {{ background: var(--soft) !important; }}
{_DARK_EXTRAS if mode == "dark" else ""}
</style>"""


# Text and parts that Streamlit colours itself from its (light) theme, repainted for dark mode.
_DARK_EXTRAS = """
    .stApp div, .stApp small, .stApp strong, .stApp em, .stApp code { color: var(--fg); }
    .stApp code { background: var(--soft) !important; }
    .stApp .stMarkdownColoredText { color: var(--danger) !important; }
    .stApp .stMarkdownColoredText * { color: inherit !important; }
    .stApp svg { color: var(--fg); }
    [data-testid="stDataFrame"] { filter: invert(1) hue-rotate(180deg); }
    /* On / off switches: a visible track, and a cream one with a dark knob when on */
    label:has(> span > input[role="switch"]) > div:first-of-type { background: var(--line) !important; }
    label:has(> span > input[role="switch"]:checked) > div:first-of-type { background: var(--fg) !important; }
    label:has(> span > input[role="switch"]:checked) > div:first-of-type > div { background: var(--bg) !important; }
    /* Answer choices: a cream ring, filled cream with a dark dot when picked */
    [data-testid="stRadioOption"] > div > div:first-child {
        background: var(--bg) !important; box-shadow: inset 0 0 0 2px var(--fg);
    }
    [data-testid="stRadioOption"][data-selected="true"] > div > div:first-child { background: var(--fg) !important; }
    [data-testid="stRadioOption"][data-selected="true"] > div > div:first-child > div { background: var(--bg) !important; }
    /* Sliders: a light bar and knob (the bar's fill moves with the knob, so it's inverted, not recoloured) */
    [data-testid="stSlider"] [role="group"] > div > div:first-child { filter: invert(1) hue-rotate(180deg); }
    [data-testid="stSlider"] [role="group"] > div > div[data-rac] { background: var(--fg) !important; }
    /* Drop-down lists */
    [role="listbox"] { background: var(--soft) !important; }
    [role="option"], [role="option"] * { color: var(--fg) !important; }
"""

"""The look: both colour modes, every text size, and the Streamlit theme in step with them."""

import tomllib
from pathlib import Path

from forage import style

CONFIG = Path(__file__).resolve().parents[1] / ".streamlit" / "config.toml"


def test_both_palettes_define_the_same_colours():
    assert style.PALETTES["light"].keys() == style.PALETTES["dark"].keys()
    assert style.SIZE_LABELS.keys() == style.TEXT_SIZES.keys()


def test_page_css_for_every_mode_and_text_size():
    for mode, colors in style.PALETTES.items():
        for size, px in style.TEXT_SIZES.items():
            css = style.page_css(mode, size)
            assert f"html {{ font-size: {px}px !important; }}" in css
            for name, value in colors.items():
                assert f"--{name}: {value};" in css
    # Tables and other parts Streamlit draws itself are repainted only in dark mode
    assert "invert(1)" in style.page_css("dark", "large")
    assert "invert(1)" not in style.page_css("light", "large")


def test_light_palette_matches_the_streamlit_theme():
    theme = tomllib.loads(CONFIG.read_text())["theme"]
    light = {name: value.lower() for name, value in style.PALETTES["light"].items()}
    assert theme["backgroundColor"].lower() == light["bg"]
    assert theme["secondaryBackgroundColor"].lower() == light["soft"]
    assert theme["textColor"].lower() == theme["primaryColor"].lower() == light["fg"]
    # Badges and red warning text use the same safety colours as the alert outlines
    assert theme["redTextColor"].lower() == light["danger"]
    assert theme["orangeTextColor"].lower() == light["caution"]
    assert theme["greenTextColor"].lower() == light["ok"]

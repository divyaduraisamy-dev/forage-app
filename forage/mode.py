"""Is the app running on your computer (with saved progress) or online (without)?

On your computer the browser opens it at localhost, so the app shows daily lessons and
saved progress. Anywhere else (Streamlit Community Cloud) it runs as the online version:
library, nearby search and practice, and it saves nothing, because Community Cloud wipes
an app's files whenever it sleeps or restarts.

Set FORAGE_MODE=local or FORAGE_MODE=online to force one or the other.
"""

from __future__ import annotations

import os
from urllib.parse import urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def is_local_url(url: str | None) -> bool:
    """True for http://localhost:8565 and friends (and when there's no browser at all)."""
    if not url:
        return True
    host = (urlparse(url).hostname or "").lower()
    return host in LOCAL_HOSTS or host.endswith(".localhost")


def is_online() -> bool:
    forced = os.environ.get("FORAGE_MODE", "").strip().lower()
    if forced in {"local", "online"}:
        return forced == "online"
    import streamlit as st

    try:
        url = st.context.url
    except Exception:  # noqa: BLE001 (outside a Streamlit session)
        url = None
    return not is_local_url(url)

"""Build simulation links that point ONLY at this training environment."""
from __future__ import annotations

from flask import current_app, url_for


def simulation_link(token: str, external: bool = True) -> str:
    """Absolute URL to the educational landing page for an enrollment token.

    The host is always this CyberPhish Lab deployment (PUBLIC_BASE_URL); there
    is no way to target an arbitrary external destination.
    """
    base = current_app.config.get("PUBLIC_BASE_URL", "").rstrip("/")
    path = url_for("simulation.landing", token=token)
    if base:
        return f"{base}{path}"
    return url_for("simulation.landing", token=token, _external=external)

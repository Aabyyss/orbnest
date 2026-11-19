"""
Brand assets
Central helpers so the logo is loaded once and rendered consistently in the
sidebar, the sign-in screen and anywhere else that needs it.
"""

import base64
from functools import lru_cache
from pathlib import Path

LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"


@lru_cache(maxsize=1)
def logo_data_uri() -> str:
    """Base64 data URI for the logo, or an empty string when the file is missing."""
    try:
        return base64.b64encode(LOGO_PATH.read_bytes()).decode()
    except OSError:
        return ""


def logo_img_tag(size: int = 44, radius: int = 14, shadow: str = "0 8px 22px rgba(180, 150, 230, 0.35)") -> str:
    """Inline <img> for the logo, crisp at any CSS size and safe to embed."""
    uri = logo_data_uri()
    if not uri:
        return (
            f'<div style="width: {size}px; height: {size}px; border-radius: {radius}px; '
            "background: linear-gradient(135deg, #c4b5fd, #fbcfe8 55%, #fef08a); "
            "display: flex; align-items: center; justify-content: center; "
            f'font-size: {int(size * 0.5)}px; color: #fff;">🪐</div>'
        )
    return (
        f'<img src="data:image/png;base64,{uri}" alt="Orbnest logo" '
        f'style="width: {size}px; height: {size}px; border-radius: {radius}px; object-fit: cover; '
        f'box-shadow: {shadow};" />'
    )

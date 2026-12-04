"""Neutral appearance contract and colour validation.

The engine only knows *how an icon looks*: a background colour, a symbol
colour, whether the optional extension layer is visible and the name of a
registered animation. It deliberately knows nothing about why a host chooses
a particular appearance.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from .errors import InvalidAppearanceError

#: Reserved animation name: static, fully opaque background, no timer.
ANIMATION_NONE = "none"

_HEX_COLOR = re.compile(r"#[0-9A-Fa-f]{6}")


@dataclass(frozen=True)
class IconAppearance:
    """Desired look of the icon (public contract, field names are binding)."""

    background_color: str
    symbol_color: str
    symbol_ext: bool = False
    animation: str = "none"


def normalize_hex_color(value: object, *, field: str = "color") -> str:
    """Validate an RGB hex colour and return its canonical form.

    Accepted is exactly ``#RRGGBB`` (``#`` followed by six hexadecimal digits,
    case-insensitive). The canonical form is upper case, e.g. ``"#103c85"`` ->
    ``"#103C85"``. Everything else - short forms (``#RGB``), alpha forms
    (``#AARRGGBB``), colour names, missing ``#``, surrounding whitespace or
    non-string values - raises :class:`InvalidAppearanceError`. There are no
    silent replacement colours.
    """
    if not isinstance(value, str) or _HEX_COLOR.fullmatch(value) is None:
        raise InvalidAppearanceError(
            f"{field}: ungültige Farbe {value!r} - erwartet wird '#RRGGBB' "
            "(sechs Hexadezimalziffern, z. B. '#103C85')"
        )
    return value.upper()


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    """Convert a validated ``#RRGGBB`` colour to an ``(r, g, b)`` tuple."""
    canonical = normalize_hex_color(value)
    return int(canonical[1:3], 16), int(canonical[3:5], 16), int(canonical[5:7], 16)


def normalize_appearance_colors(appearance: object) -> IconAppearance:
    """Validate type, colours and ``symbol_ext`` of an appearance.

    Returns a copy with canonical colours. The ``animation`` field is only
    type-checked here; whether the name is registered is checked by the
    controller against its :class:`~dynamic_icon_engine.AnimationRegistry`.
    """
    if not isinstance(appearance, IconAppearance):
        raise InvalidAppearanceError(
            f"IconAppearance erwartet, erhalten: {type(appearance).__name__}"
        )
    background = normalize_hex_color(appearance.background_color, field="background_color")
    symbol = normalize_hex_color(appearance.symbol_color, field="symbol_color")
    if not isinstance(appearance.symbol_ext, bool):
        raise InvalidAppearanceError(
            f"symbol_ext muss bool sein, erhalten: {appearance.symbol_ext!r}"
        )
    if not isinstance(appearance.animation, str) or not appearance.animation:
        raise InvalidAppearanceError(
            f"animation muss ein nicht-leerer Name sein, erhalten: {appearance.animation!r}"
        )
    return replace(appearance, background_color=background, symbol_color=symbol)

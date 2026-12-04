"""The single neutral animation mechanism: background opacity over time.

An animation only varies the opacity of the background fill. Symbol,
extension and fixed outlines retain their opacity. All values are computed from
monotonic elapsed time (never from counted timer ticks), therefore the pure
functions in this module fully describe what the controller shows.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, NamedTuple

from .appearance import ANIMATION_NONE
from .errors import InvalidAnimationError

TRANSITION_SMOOTH = "smooth"
TRANSITION_STEP = "step"
TRANSITIONS = (TRANSITION_SMOOTH, TRANSITION_STEP)

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}")


@dataclass(frozen=True)
class AnimationDefinition:
    """Immutable description of a background opacity animation.

    ``period_ms`` includes ``hold_max_ms``. ``repetitions=None`` means endless.
    The constructor validates all values (see :func:`validate_animation_definition`).
    """

    min_opacity: float = 0.5
    max_opacity: float = 1.0
    period_ms: int = 1000
    transition: str = "smooth"
    repetitions: int | None = None
    hold_max_ms: int = 0

    def __post_init__(self) -> None:
        validate_animation_definition(self)


def _is_real(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_animation_definition(definition: object) -> AnimationDefinition:
    """Check every rule of the animation contract; raise :class:`InvalidAnimationError`.

    Rules: finite ``0 <= min_opacity <= max_opacity <= 1``; integer
    ``period_ms > 0``; integer ``0 <= hold_max_ms < period_ms``; ``transition``
    is ``"smooth"`` or ``"step"``; ``repetitions`` is ``None`` or an integer >= 1.
    """
    if not isinstance(definition, AnimationDefinition):
        raise InvalidAnimationError(
            f"AnimationDefinition erwartet, erhalten: {type(definition).__name__}"
        )
    d = definition
    for field in ("min_opacity", "max_opacity"):
        value = getattr(d, field)
        if not _is_real(value) or not math.isfinite(value):
            raise InvalidAnimationError(f"{field} muss eine endliche Zahl sein, erhalten: {value!r}")
    if not 0.0 <= d.min_opacity <= d.max_opacity <= 1.0:
        raise InvalidAnimationError(
            "Es muss gelten 0 <= min_opacity <= max_opacity <= 1, erhalten: "
            f"min_opacity={d.min_opacity!r}, max_opacity={d.max_opacity!r}"
        )
    if not _is_int(d.period_ms) or d.period_ms <= 0:
        raise InvalidAnimationError(f"period_ms muss eine positive Ganzzahl sein, erhalten: {d.period_ms!r}")
    if not _is_int(d.hold_max_ms) or not 0 <= d.hold_max_ms < d.period_ms:
        raise InvalidAnimationError(
            "hold_max_ms muss eine Ganzzahl mit 0 <= hold_max_ms < period_ms sein, erhalten: "
            f"hold_max_ms={d.hold_max_ms!r}, period_ms={d.period_ms!r}"
        )
    if d.transition not in TRANSITIONS:
        raise InvalidAnimationError(
            f"transition muss 'smooth' oder 'step' sein, erhalten: {d.transition!r}"
        )
    if d.repetitions is not None and (not _is_int(d.repetitions) or d.repetitions < 1):
        raise InvalidAnimationError(
            f"repetitions muss None (endlos) oder eine Ganzzahl >= 1 sein, erhalten: {d.repetitions!r}"
        )
    return d


class AnimationSample(NamedTuple):
    """Background opacity at one point in time."""

    opacity: float
    finished: bool


def total_duration_ms(definition: AnimationDefinition) -> int | None:
    """Total run time of a finite animation, ``None`` for endless animations."""
    if definition.repetitions is None:
        return None
    return definition.repetitions * definition.period_ms


def _opacity_in_cycle(d: AnimationDefinition, t: float) -> float:
    """Opacity at position ``0 <= t < period_ms`` inside one cycle."""
    if t < d.hold_max_ms:
        return float(d.max_opacity)
    rest = d.period_ms - d.hold_max_ms
    u = t - d.hold_max_ms
    if d.transition == TRANSITION_STEP:
        return float(d.max_opacity) if u < rest / 2.0 else float(d.min_opacity)
    # Smooth: cosine fall over the first half of the rest, cosine rise over the
    # second half. 0.5*(1-cos(2*pi*u/rest)) runs 0 -> 1 -> 0; no hold at the bottom.
    depth = 0.5 * (1.0 - math.cos(2.0 * math.pi * u / rest))
    value = d.max_opacity - (d.max_opacity - d.min_opacity) * depth
    return min(float(d.max_opacity), max(float(d.min_opacity), value))


def sample_animation(definition: AnimationDefinition, elapsed_ms: float) -> AnimationSample:
    """Background opacity after ``elapsed_ms`` of monotonic time.

    Each cycle starts at ``max_opacity``. After a finite animation has run for
    exactly ``repetitions * period_ms`` the result is ``(1.0, True)``: a fully
    opaque background, independent of ``max_opacity``.
    """
    elapsed = max(0.0, float(elapsed_ms))
    total = total_duration_ms(definition)
    if total is not None and elapsed >= total:
        return AnimationSample(1.0, True)
    t = math.fmod(elapsed, definition.period_ms)
    return AnimationSample(_opacity_in_cycle(definition, t), False)


def next_update_delay_ms(
    definition: AnimationDefinition, elapsed_ms: float, frame_interval_ms: int
) -> float | None:
    """Delay until the visible opacity can change next (``None`` when finished).

    Smooth animations are sampled every ``frame_interval_ms`` except during the
    upper hold, step animations are re-evaluated exactly at their edges. The delay never
    overshoots the end of a finite animation.
    """
    elapsed = max(0.0, float(elapsed_ms))
    total = total_duration_ms(definition)
    if total is not None and elapsed >= total:
        return None
    d = definition
    t = math.fmod(elapsed, d.period_ms)
    if t < d.hold_max_ms:
        delay = d.hold_max_ms - t
    elif d.transition == TRANSITION_STEP:
        edge = d.hold_max_ms + (d.period_ms - d.hold_max_ms) / 2.0
        delay = edge - t if t < edge else d.period_ms - t
    else:
        delay = float(frame_interval_ms)
    if total is not None:
        delay = min(delay, total - elapsed)
    return max(delay, 1.0)


#: Generic demo/test presets (start values for visual checks only; the engine
#: does not know what a host uses them for).
GENERIC_PRESETS: Mapping[str, AnimationDefinition] = MappingProxyType(
    {
        "pulse_slow": AnimationDefinition(
            min_opacity=0.20, max_opacity=1.0, period_ms=2800,
            transition=TRANSITION_SMOOTH, repetitions=None, hold_max_ms=240,
        ),
        "blink_fast": AnimationDefinition(
            min_opacity=0.40, max_opacity=1.0, period_ms=600,
            transition=TRANSITION_STEP, repetitions=None, hold_max_ms=0,
        ),
        "blink_triple": AnimationDefinition(
            min_opacity=0.25, max_opacity=1.0, period_ms=400,
            transition=TRANSITION_STEP, repetitions=3, hold_max_ms=0,
        ),
    }
)


class AnimationRegistry:
    """Neutral name -> :class:`AnimationDefinition` registry.

    ``"none"`` is reserved and always available (static, fully opaque background,
    no timer); it can neither be registered nor removed. Names consist of 1-64
    characters ``A-Z a-z 0-9 _ . -`` and start with a letter or digit.
    """

    def __init__(self, definitions: Mapping[str, AnimationDefinition] | None = None, *,
                 include_generic_presets: bool = True) -> None:
        self._definitions: dict[str, AnimationDefinition] = {}
        if include_generic_presets:
            for name, definition in GENERIC_PRESETS.items():
                self.register(name, definition)
        for name, definition in (definitions or {}).items():
            self.register(name, definition, replace=True)

    @staticmethod
    def _check_name(name: object) -> str:
        if not isinstance(name, str) or _NAME.fullmatch(name) is None:
            raise InvalidAnimationError(
                f"Ungültiger Animationsname {name!r} (erlaubt: 1-64 Zeichen A-Z a-z 0-9 _ . -)"
            )
        if name == ANIMATION_NONE:
            raise InvalidAnimationError("Der Name 'none' ist reserviert")
        return name

    def register(self, name: str, definition: AnimationDefinition, *, replace: bool = False) -> None:
        """Validate and register ``definition`` under ``name``.

        Raises :class:`InvalidAnimationError` for invalid names/definitions or
        when ``name`` exists and ``replace`` is false. A replaced definition is
        used for animations started afterwards (new appearance or replay).
        """
        self._check_name(name)
        validate_animation_definition(definition)
        if name in self._definitions and not replace:
            raise InvalidAnimationError(f"Animation {name!r} ist bereits registriert")
        self._definitions[name] = definition

    def unregister(self, name: str) -> None:
        """Remove ``name``; raises :class:`InvalidAnimationError` if unknown or reserved."""
        self._check_name(name)
        if name not in self._definitions:
            raise InvalidAnimationError(f"Animation {name!r} ist nicht registriert")
        del self._definitions[name]

    def get(self, name: str) -> AnimationDefinition | None:
        """Definition for ``name``; ``None`` for ``"none"``; error if unknown."""
        if name == ANIMATION_NONE:
            return None
        try:
            return self._definitions[name]
        except (KeyError, TypeError):
            raise InvalidAnimationError(f"Animation {name!r} ist nicht registriert") from None

    def __contains__(self, name: object) -> bool:
        if not isinstance(name, str):
            return False
        return name == ANIMATION_NONE or name in self._definitions

    def names(self) -> tuple[str, ...]:
        """``"none"`` followed by all registered names in registration order."""
        return (ANIMATION_NONE, *self._definitions)

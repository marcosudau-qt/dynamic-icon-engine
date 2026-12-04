"""Exception hierarchy of the dynamic icon engine.

:class:`DynamicIconEngineError` is the base class of the engine-specific
*domain* errors below. Validation errors of this hierarchy additionally derive
from :class:`ValueError`.

Not every deliberate error derives from this hierarchy: programming and
environment errors (wrong argument types, invalid constructor values, missing
``QGuiApplication``, use outside the GUI thread) are raised as the built-in
:class:`ValueError`, :class:`TypeError` or :class:`RuntimeError`. The exact
list is documented in ``docs/reference/errors.md``; hosts should treat those as
programming errors and catch :class:`DynamicIconEngineError` for runtime input.
"""

from __future__ import annotations


class DynamicIconEngineError(Exception):
    """Base class of all engine specific errors."""


class InvalidAppearanceError(DynamicIconEngineError, ValueError):
    """An :class:`~dynamic_icon_engine.IconAppearance` (or one of its fields) is invalid.

    The controller keeps its last valid state when this error is raised.
    """


class InvalidAnimationError(DynamicIconEngineError, ValueError):
    """An :class:`~dynamic_icon_engine.AnimationDefinition` or animation name is invalid."""


class GraphicSetError(DynamicIconEngineError):
    """A graphic set could not be loaded (missing file, broken manifest, unusable image)."""

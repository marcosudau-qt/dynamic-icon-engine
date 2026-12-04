"""Dynamic Icon Engine - neutral, reusable PySide6 component for dynamic icons.

Public API (see README.md):

* :class:`IconAppearance` - desired look (background colour, symbol colour,
  optional extension layer, animation name).
* :class:`AnimationDefinition`, :class:`AnimationRegistry`, :data:`GENERIC_PRESETS`,
  :func:`sample_animation` - the single background-opacity animation mechanism.
* :class:`GraphicSet` - exchangeable alpha masks (``symbol``, ``symbol_ext``).
* :class:`IconRenderer` - static rendering to ``QImage``/``QIcon``.
* :class:`IconController` - stateful controller emitting ``iconChanged(QIcon)``.
"""

from ._version import __version__
from .animation import (
    GENERIC_PRESETS, TRANSITION_SMOOTH, TRANSITION_STEP, AnimationDefinition, AnimationRegistry,
    AnimationSample, next_update_delay_ms, sample_animation, total_duration_ms,
    validate_animation_definition,
)
from .appearance import ANIMATION_NONE, IconAppearance, normalize_hex_color
from .controller import IconController
from .errors import DynamicIconEngineError, GraphicSetError, InvalidAnimationError, InvalidAppearanceError
from .graphic_set import (
    LAYER_SYMBOL, LAYER_SYMBOL_EXT, LAYER_SYMBOL_EXT_CLEARANCE, GraphicSet, default_graphic_set_location,
)
from .renderer import DEFAULT_SIZES, CircleProfile, IconRenderer, opacity_to_alpha

__all__ = [
    "__version__",
    "ANIMATION_NONE", "DEFAULT_SIZES", "GENERIC_PRESETS", "LAYER_SYMBOL", "LAYER_SYMBOL_EXT",
    "LAYER_SYMBOL_EXT_CLEARANCE", "TRANSITION_SMOOTH", "TRANSITION_STEP",
    "AnimationDefinition", "AnimationRegistry", "AnimationSample", "CircleProfile", "DynamicIconEngineError",
    "GraphicSet", "GraphicSetError", "IconAppearance", "IconController", "IconRenderer",
    "InvalidAnimationError", "InvalidAppearanceError",
    "default_graphic_set_location", "next_update_delay_ms", "normalize_hex_color",
    "opacity_to_alpha", "sample_animation", "total_duration_ms", "validate_animation_definition",
]

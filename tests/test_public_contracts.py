"""Semantic tests for the previously text-only public API evidence gaps.

DIE-RV03: a name mentioned in a test is not a semantic check. These tests
exercise each of the thirteen inventory entries that were only listed as a
``test_gap`` (constants, value objects, the error base class and three members).
"""

from __future__ import annotations

import re

import pytest
from PySide6.QtCore import QRect

from conftest import make_shape
from dynamic_icon_engine import (
    ANIMATION_NONE, LAYER_SYMBOL, LAYER_SYMBOL_EXT, LAYER_SYMBOL_EXT_CLEARANCE,
    TRANSITION_SMOOTH, TRANSITION_STEP, AnimationDefinition, AnimationRegistry,
    AnimationSample, CircleProfile, DynamicIconEngineError, GraphicSet, GraphicSetError,
    IconAppearance, IconRenderer, InvalidAnimationError, InvalidAppearanceError,
    __version__, default_graphic_set_location, validate_animation_definition,
)
from dynamic_icon_engine import _version


def test_version_is_single_sourced_and_pep440_like():
    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)
    assert __version__ == _version.__version__


def test_animation_none_is_the_reserved_static_name():
    assert ANIMATION_NONE == "none"
    registry = AnimationRegistry()
    assert ANIMATION_NONE in registry
    assert registry.get(ANIMATION_NONE) is None
    assert registry.names()[0] == ANIMATION_NONE
    with pytest.raises(InvalidAnimationError):
        registry.unregister(ANIMATION_NONE)
    with pytest.raises(InvalidAnimationError):
        registry.register(ANIMATION_NONE, AnimationDefinition())


def test_animation_sample_exposes_opacity_and_finished():
    sample = AnimationSample(0.25, False)
    assert isinstance(sample, tuple)
    assert sample.opacity == 0.25 and sample.finished is False
    assert sample == (0.25, False)


@pytest.mark.parametrize("constant, value", [(TRANSITION_SMOOTH, "smooth"), (TRANSITION_STEP, "step")])
def test_transition_constants_are_the_accepted_values(constant, value):
    assert constant == value
    definition = AnimationDefinition(transition=constant)
    assert definition.transition == value
    assert validate_animation_definition(definition) is definition


def test_validate_animation_definition_requires_the_value_object():
    definition = AnimationDefinition(min_opacity=0.2, max_opacity=0.8, period_ms=500)
    assert validate_animation_definition(definition) is definition
    with pytest.raises(InvalidAnimationError, match="AnimationDefinition"):
        validate_animation_definition({"period_ms": 500})
    tampered = AnimationDefinition(period_ms=500)
    object.__setattr__(tampered, "period_ms", 0)
    with pytest.raises(InvalidAnimationError, match="period_ms"):
        validate_animation_definition(tampered)


def test_dynamic_icon_engine_error_is_the_common_domain_base():
    assert issubclass(InvalidAppearanceError, DynamicIconEngineError)
    assert issubclass(InvalidAppearanceError, ValueError)
    assert issubclass(InvalidAnimationError, DynamicIconEngineError)
    assert issubclass(GraphicSetError, DynamicIconEngineError)
    with pytest.raises(DynamicIconEngineError):
        raise GraphicSetError("test")


def test_layer_constants_match_the_default_manifest_layers():
    assert (LAYER_SYMBOL, LAYER_SYMBOL_EXT, LAYER_SYMBOL_EXT_CLEARANCE) == (
        "symbol", "symbol_ext", "symbol_ext_clearance")
    import json
    from pathlib import Path
    manifest = json.loads(
        (Path(str(default_graphic_set_location())) / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["layers"]) == {LAYER_SYMBOL, LAYER_SYMBOL_EXT, LAYER_SYMBOL_EXT_CLEARANCE}


def test_circle_profile_border_color_is_normalized_and_used():
    assert CircleProfile("#abcdef").border_color == "#ABCDEF"
    with pytest.raises(InvalidAppearanceError):
        CircleProfile("#abc")
    plain = IconRenderer(profile=CircleProfile("#20242A"), sizes=(24,))
    bordered = IconRenderer(profile=CircleProfile("#FFFFFF", 2), sizes=(24,))
    look = IconAppearance("#F4C542", "#FFFFFF")
    left = plain.render_image(look, 24)
    right = bordered.render_image(look, 24)
    assert left != right
    # The outline lies on the outer ring; its pixels differ from the plain disk.
    assert any(left.pixelColor(x, 12) != right.pixelColor(x, 12) for x in range(24))


def test_graphic_set_description_is_exposed():
    shape = make_shape(20, 20, QRect(5, 2, 10, 16))
    gs = GraphicSet(shape, name="named", description="öffentliche Beschreibung")
    assert gs.name == "named"
    assert gs.description == "öffentliche Beschreibung"
    assert GraphicSet.load_default().description


def test_renderer_validate_returns_a_normalized_copy_and_checks_extension():
    renderer = IconRenderer()
    original = IconAppearance("#103c85", "#ffffff", False)
    normalized = renderer.validate(original)
    assert normalized == IconAppearance("#103C85", "#FFFFFF", False)
    assert original.background_color == "#103c85"  # input untouched
    assert normalized is not original
    with pytest.raises(InvalidAppearanceError, match="symbol_ext"):
        IconRenderer(GraphicSet(make_shape(20, 20, QRect(5, 2, 10, 16)))).validate(
            IconAppearance("#103C85", "#FFFFFF", True))
    circle = IconRenderer(profile=CircleProfile("#20242A"), sizes=(16,))
    with pytest.raises(InvalidAppearanceError, match="symbol_ext"):
        circle.validate(IconAppearance("#103C85", "#FFFFFF", True))

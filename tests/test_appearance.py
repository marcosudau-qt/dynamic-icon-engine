from __future__ import annotations

import dataclasses

import pytest

from dynamic_icon_engine import IconAppearance, InvalidAppearanceError, normalize_hex_color
from dynamic_icon_engine.appearance import hex_to_rgb, normalize_appearance_colors


def test_contract_fields_and_defaults_are_exact():
    fields = dataclasses.fields(IconAppearance)
    assert [f.name for f in fields] == ["background_color", "symbol_color", "symbol_ext", "animation"]
    assert fields[0].default is dataclasses.MISSING and fields[1].default is dataclasses.MISSING
    assert fields[2].default is False
    assert fields[3].default == "none"
    a = IconAppearance("#000000", "#FFFFFF")
    with pytest.raises(dataclasses.FrozenInstanceError):
        a.symbol_ext = True  # type: ignore[misc]


@pytest.mark.parametrize("value, expected", [
    ("#103C85", "#103C85"), ("#103c85", "#103C85"), ("#aBcDeF", "#ABCDEF"),
    ("#000000", "#000000"), ("#ffffff", "#FFFFFF"),
])
def test_valid_colors_are_normalized_to_upper_case(value, expected):
    assert normalize_hex_color(value) == expected


@pytest.mark.parametrize("value", [
    "103C85", "#103C8", "#103C855", "#FFF", "#80103C85", " #103C85", "#103C85 ", "#103C85\n",
    "#GGGGGG", "red", "", None, 0x103C85, ("#103C85",), b"#103C85",
])
def test_invalid_colors_raise_without_fallback(value):
    with pytest.raises(InvalidAppearanceError):
        normalize_hex_color(value)


def test_hex_to_rgb():
    assert hex_to_rgb("#103c85") == (0x10, 0x3C, 0x85)


def test_normalize_appearance_checks_all_fields():
    out = normalize_appearance_colors(IconAppearance("#103c85", "#ffffff", True, "pulse_slow"))
    assert out == IconAppearance("#103C85", "#FFFFFF", True, "pulse_slow")
    for bad in (
        IconAppearance("#103C85", "#FFFFFF", 1),  # type: ignore[arg-type]
        IconAppearance("#103C85", "#FFFFFF", False, ""),
        IconAppearance("#103C85", "#FFFFFF", False, None),  # type: ignore[arg-type]
        IconAppearance("blue", "#FFFFFF"),
        IconAppearance("#103C85", "#FFF"),
    ):
        with pytest.raises(InvalidAppearanceError):
            normalize_appearance_colors(bad)
    with pytest.raises(InvalidAppearanceError):
        normalize_appearance_colors({"background_color": "#000000"})  # type: ignore[arg-type]

from __future__ import annotations

import dataclasses
import math

import pytest

from dynamic_icon_engine import (
    GENERIC_PRESETS, AnimationDefinition, AnimationRegistry, InvalidAnimationError,
    next_update_delay_ms, sample_animation, total_duration_ms,
)


def test_contract_fields_and_defaults_are_exact():
    fields = {f.name: f.default for f in dataclasses.fields(AnimationDefinition)}
    assert fields == {"min_opacity": 0.5, "max_opacity": 1.0, "period_ms": 1000, "transition": "smooth",
                      "repetitions": None, "hold_max_ms": 0}
    with pytest.raises(dataclasses.FrozenInstanceError):
        AnimationDefinition().period_ms = 5  # type: ignore[misc]


@pytest.mark.parametrize("kwargs", [
    dict(min_opacity=-0.01), dict(max_opacity=1.01), dict(min_opacity=0.8, max_opacity=0.7),
    dict(min_opacity=math.nan), dict(max_opacity=math.inf), dict(min_opacity="0.5"), dict(min_opacity=True),
    dict(period_ms=0), dict(period_ms=-5), dict(period_ms=100.0), dict(period_ms=True),
    dict(hold_max_ms=-1), dict(hold_max_ms=1000), dict(period_ms=500, hold_max_ms=600), dict(hold_max_ms=1.5),
    dict(transition="linear"), dict(transition="SMOOTH"), dict(transition=None),
    dict(repetitions=0), dict(repetitions=-1), dict(repetitions=1.0), dict(repetitions=True),
])
def test_invalid_definitions_are_rejected(kwargs):
    with pytest.raises(InvalidAnimationError):
        AnimationDefinition(**kwargs)


def test_valid_edge_definitions():
    AnimationDefinition(min_opacity=0, max_opacity=0)
    AnimationDefinition(min_opacity=1, max_opacity=1, period_ms=1, hold_max_ms=0)
    AnimationDefinition(period_ms=1000, hold_max_ms=999, repetitions=1, transition="step")


def test_generic_presets_have_the_specified_values():
    assert GENERIC_PRESETS["pulse_slow"] == AnimationDefinition(0.20, 1.0, 2800, "smooth", None, 240)
    assert GENERIC_PRESETS["blink_fast"] == AnimationDefinition(0.40, 1.0, 600, "step", None, 0)
    assert GENERIC_PRESETS["blink_triple"] == AnimationDefinition(0.25, 1.0, 400, "step", 3, 0)


def test_registry_rules():
    reg = AnimationRegistry()
    assert reg.names() == ("none", "pulse_slow", "blink_fast", "blink_triple")
    assert "none" in reg and reg.get("none") is None
    custom = AnimationDefinition(0.3, 0.9, 1200)
    reg.register("my-anim.v1", custom)
    assert reg.get("my-anim.v1") is custom
    with pytest.raises(InvalidAnimationError):
        reg.register("my-anim.v1", custom)  # duplicate without replace
    reg.register("my-anim.v1", AnimationDefinition(), replace=True)
    for bad in ("none", "", " x", "a b", "x" * 65, None, 5):
        with pytest.raises(InvalidAnimationError):
            reg.register(bad, custom)  # type: ignore[arg-type]
    with pytest.raises(InvalidAnimationError):
        reg.register("ok", object())  # type: ignore[arg-type]
    with pytest.raises(InvalidAnimationError):
        reg.get("unknown")
    with pytest.raises(InvalidAnimationError):
        reg.unregister("none")
    reg.unregister("my-anim.v1")
    assert "my-anim.v1" not in reg
    assert AnimationRegistry(include_generic_presets=False).names() == ("none",)


def test_registry_revalidates_tampered_definitions():
    d = AnimationDefinition()
    object.__setattr__(d, "period_ms", -1)  # bypass frozen + __post_init__
    with pytest.raises(InvalidAnimationError):
        AnimationRegistry().register("tampered", d)


SMOOTH = AnimationDefinition(min_opacity=0.2, max_opacity=1.0, period_ms=2800, transition="smooth", hold_max_ms=240)


def test_smooth_curve_holds_only_at_the_top():
    s = lambda t: sample_animation(SMOOTH, t).opacity  # noqa: E731
    rest = 2800 - 240
    # upper hold: exactly max from 0 up to hold_max_ms
    assert s(0) == 1.0 and s(120) == 1.0 and s(239.999) == 1.0
    # falls with cosine over half of the rest, reaches min exactly in the middle
    assert s(240) == pytest.approx(1.0)
    quarter = 240 + rest / 4
    assert s(quarter) == pytest.approx(0.6)  # half way (cosine midpoint)
    bottom = 240 + rest / 2
    assert s(bottom) == pytest.approx(0.2)
    # no lower hold: immediately before/after the bottom the value is above min
    assert s(bottom - 50) > 0.2 + 1e-4 and s(bottom + 50) > 0.2 + 1e-4
    assert s(bottom - 50) == pytest.approx(s(bottom + 50))
    # rises back to max at the end of the period, next cycle starts at max with hold
    assert s(2800 - 0.001) == pytest.approx(1.0, abs=1e-6)
    assert s(2800) == 1.0 and s(2800 + 200) == 1.0
    # monotonic falling / rising halves
    falling = [s(240 + i * 10) for i in range(int(rest / 2 / 10) + 1)]
    assert all(a >= b for a, b in zip(falling, falling[1:]))
    # exact cosine formula
    u = 700
    expected = 1.0 - 0.8 * 0.5 * (1 - math.cos(2 * math.pi * u / rest))
    assert s(240 + u) == pytest.approx(expected)


def test_alpha_bounds_are_respected():
    for definition in (*GENERIC_PRESETS.values(), SMOOTH, AnimationDefinition(0.37, 0.81, 777, "smooth", None, 77)):
        values = [sample_animation(definition, t).opacity for t in range(0, 3 * definition.period_ms, 7)]
        assert min(values) >= definition.min_opacity - 1e-12
        assert max(values) <= definition.max_opacity + 1e-12


def test_step_curve_edges():
    d = AnimationDefinition(min_opacity=0.4, max_opacity=1.0, period_ms=600, transition="step", hold_max_ms=0)
    s = lambda t: sample_animation(d, t).opacity  # noqa: E731
    assert s(0) == 1.0 and s(299.9) == 1.0 and s(300) == 0.4 and s(599.9) == 0.4 and s(600) == 1.0
    held = AnimationDefinition(min_opacity=0.25, max_opacity=0.9, period_ms=1000, transition="step", hold_max_ms=200)
    h = lambda t: sample_animation(held, t).opacity  # noqa: E731
    # max for hold (200) + half of the rest (400) = 600 ms, then min for 400 ms
    assert h(599.9) == 0.9 and h(600) == 0.25 and h(999.9) == 0.25 and h(1000) == 0.9


def test_finite_animation_ends_fully_opaque_after_exact_cycles():
    d = GENERIC_PRESETS["blink_triple"]
    assert total_duration_ms(d) == 1200
    assert total_duration_ms(GENERIC_PRESETS["blink_fast"]) is None
    assert sample_animation(d, 1199.999) == (0.25, False)
    assert sample_animation(d, 1200) == (1.0, True)
    assert sample_animation(d, 99999) == (1.0, True)
    partial = AnimationDefinition(0.1, 0.6, 500, "smooth", 2)
    assert sample_animation(partial, 999).finished is False
    assert sample_animation(partial, 999).opacity <= 0.6
    assert sample_animation(partial, 1000) == (1.0, True)  # fully opaque, not max_opacity
    # three visible "off" phases for blink_triple
    offs = sum(1 for t in range(0, 1200) if sample_animation(d, t).opacity == 0.25 and
               sample_animation(d, t - 1).opacity == 1.0)
    assert offs == 3


def test_negative_elapsed_is_treated_as_start():
    assert sample_animation(SMOOTH, -50) == (1.0, False)


def test_next_update_delay():
    step = GENERIC_PRESETS["blink_fast"]
    assert next_update_delay_ms(step, 0, 33) == 300
    assert next_update_delay_ms(step, 310, 33) == 290
    assert next_update_delay_ms(SMOOTH, 0, 33) == 240  # sleeps through the upper hold
    assert next_update_delay_ms(SMOOTH, 1000, 33) == 33
    triple = GENERIC_PRESETS["blink_triple"]
    assert next_update_delay_ms(triple, 1100, 33) == 100  # never past the end
    assert next_update_delay_ms(triple, 1200, 33) is None
    short = AnimationDefinition(0.5, 1.0, 100, "smooth", 1)
    assert next_update_delay_ms(short, 90, 33) == 10

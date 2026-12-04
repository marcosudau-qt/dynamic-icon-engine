"""Headless smoke test of the test lab window (no real tray interaction)."""

from __future__ import annotations

from dynamic_icon_engine import IconAppearance
from dynamic_icon_engine.testlab.palette import CANDIDATES, TEST_CASES, contrast_ratio


def test_reference_table_is_complete():
    assert len(TEST_CASES) == 13
    assert {c.background for c in TEST_CASES} | {c.symbol for c in TEST_CASES} <= set(CANDIDATES)
    assert [c.name for c in TEST_CASES if c.symbol_ext] == ["Deaktiviert"]
    assert round(contrast_ratio("#FFFFFF", "#000000"), 1) == 21.0


def test_window_applies_all_cases_and_custom_animation(qapp):
    from dynamic_icon_engine.testlab.window import TestLabWindow

    window = TestLabWindow()
    window.show()
    try:
        for index, case in enumerate(TEST_CASES):
            window.apply_case(index)
            assert window.controller.appearance == case.appearance()
            qapp.processEvents()
        # invalid hex input keeps the last valid state and shows an error
        window.bg_field.set_text("#12")
        window.apply_appearance()
        assert window.controller.appearance == TEST_CASES[-1].appearance()
        assert "Ungültig" in window.status.text()
        window.bg_field.set_text("#103C85")
        # custom definition: registered via public registry and started
        window.min_spin.setValue(0.3)
        window.period_spin.setValue(800)
        window.transition_combo.setCurrentText("step")
        window.reps_spin.setValue(2)
        window.apply_custom_definition()
        assert window.controller.appearance.animation == "custom"
        assert window.controller.is_animating
        assert window.controller.registry.get("custom").repetitions == 2
        # invalid custom definition (min > max) is rejected with a message
        window.min_spin.setValue(0.9)
        window.max_spin.setValue(0.5)
        window.apply_custom_definition()
        assert "ungültig" in window.status.text()
        assert isinstance(window.current_appearance(), IconAppearance)
    finally:
        window.close()
    assert window.controller.is_disposed and not window.controller.is_animating

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon
from PySide6.QtTest import QTest

from conftest import rgba
from dynamic_icon_engine import (
    AnimationDefinition, AnimationRegistry, IconAppearance, IconController, IconRenderer,
    InvalidAnimationError, InvalidAppearanceError,
)

STATIC = IconAppearance("#103C85", "#FFFFFF")
PULSE = IconAppearance("#FFDD32", "#202020", animation="pulse_slow")
BLINK = IconAppearance("#103C85", "#087A38", animation="blink_fast")
TRIPLE = IconAppearance("#087A38", "#FFFFFF", animation="blink_triple")


def corner(icon: QIcon, size: int = 16) -> tuple[int, int, int, int]:
    return rgba(icon.pixmap(QSize(size, size), 1.0).toImage(), 0, 0)


@pytest.fixture(scope="module")
def shared_renderer(qapp):
    return IconRenderer()


@pytest.fixture
def make(qapp, clock, shared_renderer):
    created: list[IconController] = []

    def factory(**kwargs):
        kwargs.setdefault("clock", clock)
        kwargs.setdefault("renderer", shared_renderer)
        c = IconController(**kwargs)
        emitted: list[QIcon] = []
        finished: list[bool] = []
        c.iconChanged.connect(emitted.append)
        c.animationFinished.connect(lambda: finished.append(True))
        c.emitted, c.finished = emitted, finished  # type: ignore[attr-defined]
        created.append(c)
        return c

    yield factory
    for c in created:
        c.dispose()


def test_requires_gui_application_thread(qapp):
    errors = []

    def worker():
        try:
            IconController()
        except RuntimeError as exc:
            errors.append(str(exc))

    t = threading.Thread(target=worker)
    t.start()
    t.join()
    assert errors and "GUI-Thread" in errors[0]


def test_static_appearance_emits_once_without_timer(make):
    c = make()
    assert c.icon().isNull() and c.appearance is None
    assert c.set_appearance(STATIC) is True
    assert len(c.emitted) == 1 and not c.is_animating and not c._timer.isActive()
    assert corner(c.emitted[-1]) == (0x10, 0x3C, 0x85, 255)
    assert c.background_opacity == 1.0
    # identical (also after normalization) -> no new emission
    assert c.set_appearance(IconAppearance("#103c85", "#ffffff")) is False
    assert len(c.emitted) == 1
    assert c.appearance == STATIC


def test_invalid_input_keeps_last_valid_state(make):
    c = make()
    c.set_appearance(BLINK)
    for bad in (IconAppearance("#103C8", "#FFFFFF"), IconAppearance("#103C85", "#FFFFFF", animation="unknown"),
                IconAppearance("#103C85", "#FFFFFF", symbol_ext="yes"), "not an appearance"):  # type: ignore[arg-type]
        with pytest.raises(InvalidAppearanceError):
            c.set_appearance(bad)  # type: ignore[arg-type]
    assert c.appearance == BLINK and c.is_animating and c._timer.isActive()
    assert len(c.emitted) == 1


def test_timer_start_stop_and_step_frames_follow_elapsed_time(make, clock):
    c = make()
    c.set_appearance(BLINK)
    assert c.is_animating and c._timer.isActive()
    assert c._timer.isSingleShot() and c._timer.remainingTime() <= 300
    assert corner(c.emitted[-1])[3] == 255
    clock.advance(300)
    c._on_timeout()
    assert c.background_opacity == 0.4 and corner(c.emitted[-1])[3] == round(0.4 * 255)
    # the timer may fire late/irregularly: the frame depends only on elapsed time
    clock.advance(1234)  # elapsed 1534 -> position 334 in cycle -> min
    c._on_timeout()
    assert c.background_opacity == 0.4
    n = len(c.emitted)
    c._on_timeout()  # same time, same frame -> no duplicate emission
    assert len(c.emitted) == n
    clock.advance(266)  # elapsed 1800 -> cycle start -> max
    c._on_timeout()
    assert c.background_opacity == 1.0
    assert c.stop_animation() is True
    assert not c.is_animating and not c._timer.isActive()
    assert c.stop_animation() is False


def test_finite_animation_ends_fully_opaque_and_stops(make, clock):
    c = make()
    c.set_appearance(TRIPLE)
    alphas = [corner(c.emitted[-1])[3]]
    for _ in range(6):
        clock.advance(200)
        c._on_timeout()
        alphas.append(corner(c.emitted[-1])[3])
    low = round(0.25 * 255)
    assert alphas == [255, low, 255, low, 255, low, 255]
    assert not c.is_animating and not c._timer.isActive()
    assert c.finished == [True]
    assert c.background_opacity == 1.0
    # idempotent update after the end: no restart, no emission
    n = len(c.emitted)
    assert c.set_appearance(TRIPLE) is False
    assert not c.is_animating and len(c.emitted) == n
    # explicit replay restarts
    assert c.replay() is True
    assert c.is_animating and c._timer.isActive()
    clock.advance(200)
    c._on_timeout()
    assert corner(c.emitted[-1])[3] == low
    clock.advance(1000)
    c._on_timeout()
    assert c.finished == [True, True] and not c.is_animating


def test_identical_update_does_not_restart_running_animation(make, clock):
    c = make()
    c.set_appearance(PULSE)
    start = c._start_ms
    clock.advance(500)
    c._on_timeout()
    assert c.set_appearance(IconAppearance("#ffdd32", "#202020", animation="pulse_slow")) is False
    assert c._start_ms == start and c.is_animating


def test_change_during_animation_has_no_stale_frames(make, clock):
    c = make()
    c.set_appearance(BLINK)
    clock.advance(300)
    c._on_timeout()  # dimmed blink frame
    assert corner(c.emitted[-1])[3] < 255
    c.set_appearance(STATIC)
    assert corner(c.emitted[-1]) == (0x10, 0x3C, 0x85, 255)
    assert not c._timer.isActive() and not c.is_animating
    n = len(c.emitted)
    clock.advance(300)
    c._on_timeout()  # a late timeout of the old animation must not emit anything
    assert len(c.emitted) == n
    # switch from one animation directly to another one
    c.set_appearance(BLINK)
    clock.advance(300)
    c._on_timeout()
    c.set_appearance(PULSE)
    assert corner(c.emitted[-1]) == (0xFF, 0xDD, 0x32, 255)  # new state, first frame, full alpha
    assert c.active_definition == c.registry.get("pulse_slow")


def test_replay_semantics(make):
    c = make()
    assert c.replay() is False  # no appearance yet
    c.set_appearance(STATIC)
    assert c.replay() is False  # 'none' cannot be replayed


def test_replay_picks_up_reregistered_definition(make, clock):
    reg = AnimationRegistry()
    reg.register("custom", AnimationDefinition(0.5, 1.0, 1000, "step"))
    c = make(registry=reg)
    c.set_appearance(IconAppearance("#000000", "#FFFFFF", animation="custom"))
    reg.register("custom", AnimationDefinition(0.1, 1.0, 1000, "step"), replace=True)
    clock.advance(500)
    c._on_timeout()
    assert c.background_opacity == 0.5  # running animation keeps its snapshot
    c.replay()
    clock.advance(500)
    c._on_timeout()
    assert c.background_opacity == 0.1
    reg.unregister("custom")
    with pytest.raises(InvalidAnimationError):
        c.replay()


def test_dispose_stops_timer_and_signals(make, clock):
    c = make()
    c.set_appearance(BLINK)
    n = len(c.emitted)
    c.dispose()
    assert c.is_disposed and not c._timer.isActive() and not c.is_animating
    clock.advance(300)
    c._on_timeout()
    assert c.set_appearance(STATIC) is False
    assert c.replay() is False and c.stop_animation() is False
    assert len(c.emitted) == n and c.finished == []
    c.dispose()  # idempotent


def test_real_timer_runs_finishes_and_stops(qapp):
    """Wall-clock run with the real monotonic clock and the real QTimer."""
    c = IconController()
    emitted: list[QIcon] = []
    finished: list[bool] = []
    c.iconChanged.connect(emitted.append)
    c.animationFinished.connect(lambda: finished.append(True))
    c.set_appearance(TRIPLE)
    assert c._timer.isActive()
    QTest.qWait(1600)
    assert finished == [True]
    assert not c._timer.isActive() and not c.is_animating
    alphas = [corner(i)[3] for i in emitted]
    assert alphas[-1] == 255 and alphas.count(round(0.25 * 255)) == 3
    c.dispose()


def test_no_signal_after_dispose_with_real_timer(qapp):
    c = IconController()
    emitted: list[QIcon] = []
    c.set_appearance(BLINK)
    c.iconChanged.connect(emitted.append)
    c.dispose()
    QTest.qWait(700)
    assert emitted == []


def test_one_timer_per_controller(make):
    from PySide6.QtCore import QTimer

    c = make()
    for look in (BLINK, PULSE, TRIPLE, STATIC, BLINK):
        c.set_appearance(look)
    assert len(c.findChildren(QTimer)) == 1


def test_symbol_ext_and_animation_combined(make, clock):
    c = make()
    c.set_appearance(IconAppearance("#C7CCD2", "#CE2028", True, "blink_fast"))
    clock.advance(300)
    c._on_timeout()
    image = c.emitted[-1].pixmap(QSize(32, 32), 1.0).toImage()
    mask = c.renderer.graphic_set.foreground_mask(32, True)
    from dynamic_icon_engine.graphic_set import alpha_values
    full = [i for i, a in enumerate(alpha_values(mask)) if a == 255]
    assert all(rgba(image, i % 32, i // 32) == (0xCE, 0x20, 0x28, 255) for i in full)
    assert rgba(image, 0, 0)[3] == round(0.4 * 255)


def test_frame_interval_validation(qapp):
    with pytest.raises(ValueError):
        IconController(frame_interval_ms=1)


@pytest.mark.parametrize("frame", ["start", "middle", "end"])
@pytest.mark.parametrize("command", ["stop", "dispose", "replay", "static", "animated"])
def test_synchronous_icon_slot_invalidates_old_run(make, clock, frame, command):
    c = make()
    commands = {
        "stop": c.stop_animation,
        "dispose": c.dispose,
        "replay": c.replay,
        "static": lambda: c.set_appearance(STATIC),
        "animated": lambda: c.set_appearance(PULSE),
    }
    calls = []

    def replace_run(_icon):
        if not calls:
            calls.append(command)
            commands[command]()

    if frame == "start":
        c.iconChanged.connect(replace_run)
        c.set_appearance(TRIPLE)
    else:
        c.set_appearance(TRIPLE)
        clock.advance(200)
        if frame == "end":
            c._on_timeout()  # Ensure the fully opaque final frame emits.
            clock.advance(1000)
        c.iconChanged.connect(replace_run)
        c._on_timeout()

    assert calls == [command] and c.finished == []
    running = command in {"replay", "animated"}
    assert c.is_animating == c._timer.isActive() == running
    assert c.background_opacity == (.25 if (frame, command) == ("middle", "dispose") else 1.0)
    if command == "replay":
        assert c._start_ms == clock()
        assert 0 < c._timer.remainingTime() <= 200
        clock.advance(1200)
        c._on_timeout()
        assert c.finished == [True] and not c._timer.isActive()
    elif command == "animated":
        assert c.appearance == PULSE and c._start_ms == clock()
        assert 0 < c._timer.remainingTime() <= 240
    else:
        clock.advance(1200)
        c._on_timeout()
        assert c.finished == []


def test_dispose_rejects_worker_thread_without_mutation(make):
    c = make()
    c.set_appearance(TRIPLE)
    with ThreadPoolExecutor() as executor:
        with pytest.raises(RuntimeError, match="GUI-Thread"):
            executor.submit(c.dispose).result()
    assert not c.is_disposed and c._timer.isActive()

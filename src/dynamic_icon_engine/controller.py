"""Stateful icon controller: appearance in, QIcon out via Qt signal.

Exactly one ``QTimer`` per controller drives the background opacity
animation. Every frame is computed from monotonic elapsed time; the timer only
decides *when* to look again. All methods must be called from the GUI thread.
"""

from __future__ import annotations

import math
import time
from typing import Callable

from PySide6.QtCore import QObject, QThread, QTimer, Qt, Signal
from PySide6.QtGui import QGuiApplication, QIcon

from .animation import (
    TRANSITION_STEP, AnimationDefinition, AnimationRegistry, next_update_delay_ms, sample_animation,
)
from .appearance import IconAppearance
from .errors import InvalidAnimationError, InvalidAppearanceError
from .graphic_set import GraphicSet
from .renderer import IconRenderer, opacity_to_alpha

DEFAULT_FRAME_INTERVAL_MS = 33
MIN_FRAME_INTERVAL_MS = 10


def _monotonic_ms() -> float:
    return time.monotonic_ns() / 1_000_000.0


class IconController(QObject):
    """Holds the current :class:`IconAppearance` and publishes rendered icons.

    Signals:
        ``iconChanged(QIcon)`` - emitted synchronously whenever the visible icon
        changes (new appearance, animation frame, end of a finite animation).
        ``animationFinished()`` - a finite animation completed all repetitions.

    Lifecycle: create after ``QGuiApplication`` exists, in the GUI thread; call
    :meth:`dispose` before dropping it. After ``dispose`` no timer runs and no
    signal is emitted; further calls are ignored and return ``False``. The
    controller never owns or controls the host window or the application.
    """

    iconChanged = Signal(QIcon)
    animationFinished = Signal()

    def __init__(
        self,
        graphic_set: GraphicSet | None = None,
        *,
        renderer: IconRenderer | None = None,
        registry: AnimationRegistry | None = None,
        frame_interval_ms: int = DEFAULT_FRAME_INTERVAL_MS,
        clock: Callable[[], float] | None = None,
        parent: QObject | None = None,
    ) -> None:
        app = QGuiApplication.instance()
        if not isinstance(app, QGuiApplication):
            raise RuntimeError("IconController benötigt eine bestehende QGuiApplication/QApplication")
        if QThread.currentThread() is not app.thread():
            raise RuntimeError("IconController muss im GUI-Thread erzeugt werden")
        super().__init__(parent)
        if renderer is not None and graphic_set is not None and renderer.graphic_set is not graphic_set:
            raise ValueError("graphic_set und renderer.graphic_set widersprechen sich")
        if not isinstance(frame_interval_ms, int) or frame_interval_ms < MIN_FRAME_INTERVAL_MS:
            raise ValueError(f"frame_interval_ms muss eine Ganzzahl >= {MIN_FRAME_INTERVAL_MS} sein")
        self._renderer = renderer if renderer is not None else IconRenderer(graphic_set)
        self._registry = registry if registry is not None else AnimationRegistry()
        self._frame_interval_ms = frame_interval_ms
        self._clock = clock if clock is not None else _monotonic_ms

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._on_timeout)

        self._appearance: IconAppearance | None = None
        self._definition: AnimationDefinition | None = None
        self._start_ms = 0.0
        self._animating = False
        self._generation = 0
        self._opacity = 1.0
        self._shown_key: tuple | None = None
        self._icon = QIcon()
        self._disposed = False

    # -- read-only state --------------------------------------------------
    @property
    def renderer(self) -> IconRenderer:
        return self._renderer

    @property
    def registry(self) -> AnimationRegistry:
        return self._registry

    @property
    def appearance(self) -> IconAppearance | None:
        """Last valid (normalized) appearance, ``None`` before the first one."""
        return self._appearance

    @property
    def background_opacity(self) -> float:
        """Background opacity of the icon currently shown."""
        return self._opacity

    @property
    def is_animating(self) -> bool:
        """``True`` while an animation runs (and the timer is armed)."""
        return self._animating

    @property
    def is_disposed(self) -> bool:
        return self._disposed

    @property
    def active_definition(self) -> AnimationDefinition | None:
        """Definition snapshot used by the current/last animation (``None`` for ``none``)."""
        return self._definition

    def icon(self) -> QIcon:
        """Icon currently shown (null ``QIcon`` before the first appearance)."""
        return QIcon(self._icon)

    # -- commands ---------------------------------------------------------
    def set_appearance(self, appearance: IconAppearance) -> bool:
        """Apply ``appearance``.

        Returns ``True`` if the state changed, ``False`` for an identical
        (normalized) appearance - a running or already finished animation is
        then neither restarted nor re-emitted - and after :meth:`dispose`.
        Raises :class:`InvalidAppearanceError` for invalid input; the last valid
        state stays untouched. A change stops the previous animation at once and
        emits the first frame of the new state synchronously.
        """
        if self._disposed:
            return False
        self._ensure_gui_thread()
        normalized = self._renderer.validate(appearance)
        # Idempotent update first: an unchanged state must not require the
        # animation name to still be registered. The running animation keeps
        # its definition snapshot and is neither restarted nor re-emitted.
        if normalized == self._appearance:
            return False
        if normalized.animation not in self._registry:
            raise InvalidAppearanceError(
                f"animation: {normalized.animation!r} ist nicht registriert "
                f"(verfügbar: {', '.join(self._registry.names())})"
            )
        definition = self._registry.get(normalized.animation)
        self._timer.stop()
        self._appearance = normalized
        self._start(definition)
        return True

    def replay(self) -> bool:
        """Restart the animation of the current appearance from its beginning.

        Intended for deliberately re-triggered finite animations; also picks up
        a definition re-registered under the same name. Returns ``False`` for
        ``none``, without appearance or after dispose.
        """
        if self._disposed or self._appearance is None:
            return False
        self._ensure_gui_thread()
        try:
            definition = self._registry.get(self._appearance.animation)
        except InvalidAnimationError:
            raise InvalidAnimationError(
                f"Animation {self._appearance.animation!r} ist nicht mehr registriert"
            ) from None
        if definition is None:
            return False
        self._timer.stop()
        self._start(definition)
        return True

    def stop_animation(self) -> bool:
        """Stop a running animation and show a fully opaque background.

        The appearance is kept (setting it again is idempotent). Returns
        ``True`` if an animation was running.
        """
        if self._disposed:
            return False
        self._ensure_gui_thread()
        # Also invalidate pending completion during a synchronous final frame.
        self._generation += 1
        if not self._animating:
            return False
        self._timer.stop()
        self._animating = False
        self._show(1.0)
        return True

    def dispose(self) -> None:
        """Stop the timer and silence all signals permanently (idempotent)."""
        if self._disposed:
            return
        self._ensure_gui_thread()
        self._generation += 1
        self._disposed = True
        self._animating = False
        self._timer.stop()
        self.blockSignals(True)
        self._renderer.clear_cache()

    # -- internals ----------------------------------------------------------
    @staticmethod
    def _ensure_gui_thread() -> None:
        app = QGuiApplication.instance()
        if app is None or QThread.currentThread() is not app.thread():
            raise RuntimeError("IconController darf nur im GUI-Thread verwendet werden")

    def _start(self, definition: AnimationDefinition | None) -> None:
        self._generation += 1
        generation = self._generation
        self._definition = definition
        if definition is None:
            self._animating = False
            self._show(1.0)
            return
        self._animating = True
        self._start_ms = float(self._clock())
        self._show(sample_animation(definition, 0.0).opacity)
        if generation == self._generation:
            self._schedule()

    def _schedule(self) -> None:
        assert self._definition is not None
        elapsed_ms = float(self._clock()) - self._start_ms
        delay = next_update_delay_ms(self._definition, elapsed_ms, self._frame_interval_ms)
        self._timer.start(0 if delay is None else int(math.ceil(delay)))

    def _on_timeout(self) -> None:
        if self._disposed or not self._animating or self._definition is None:
            return
        generation = self._generation
        elapsed = float(self._clock()) - self._start_ms
        sample = sample_animation(self._definition, elapsed)
        if sample.finished:
            self._animating = False
            self._timer.stop()
            self._show(1.0)
            if generation == self._generation:
                self.animationFinished.emit()
            return
        self._show(sample.opacity)
        if generation == self._generation:
            self._schedule()

    def _show(self, opacity: float) -> None:
        assert self._appearance is not None
        alpha = opacity_to_alpha(opacity)
        key = (self._appearance, alpha)
        self._opacity = opacity
        if key == self._shown_key:
            return
        definition = self._definition
        cache = alpha == 255 or definition is None or definition.transition == TRANSITION_STEP \
            or alpha in (opacity_to_alpha(definition.min_opacity), opacity_to_alpha(definition.max_opacity))
        self._icon = self._renderer.render_icon(self._appearance, background_opacity=opacity, cache=cache)
        self._shown_key = key
        self.iconChanged.emit(QIcon(self._icon))

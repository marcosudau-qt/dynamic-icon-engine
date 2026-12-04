from __future__ import annotations

import pytest
from PySide6.QtCore import QRect, QSize
from PySide6.QtGui import QImage

from conftest import make_shape, rgba
from dynamic_icon_engine import (
    DEFAULT_SIZES, GraphicSet, IconAppearance, IconRenderer, InvalidAppearanceError, opacity_to_alpha,
)
from dynamic_icon_engine.graphic_set import alpha_values

BLUE_WHITE = IconAppearance("#103C85", "#FFFFFF")
GREY_RED_EXT = IconAppearance("#C7CCD2", "#CE2028", True)


@pytest.fixture(scope="module")
def renderer(qapp):
    return IconRenderer()


def test_icon_contains_all_required_pixmap_sizes(renderer):
    icon = renderer.render_icon(BLUE_WHITE)
    assert DEFAULT_SIZES == (16, 20, 24, 32, 48, 64, 128, 256)
    assert sorted(s.width() for s in icon.availableSizes()) == list(DEFAULT_SIZES)
    for size in DEFAULT_SIZES:
        pixmap = icon.pixmap(QSize(size, size), 1.0)
        assert (pixmap.width(), pixmap.height()) == (size, size)


@pytest.mark.parametrize("size", DEFAULT_SIZES)
def test_static_output_is_full_opaque_square(renderer, size):
    image = renderer.render_image(BLUE_WHITE, size)
    assert (image.width(), image.height()) == (size, size)
    assert set(alpha_values(image)) == {255}  # no rounding, no transparent border
    for x, y in ((0, 0), (size - 1, 0), (0, size - 1), (size - 1, size - 1)):
        assert rgba(image, x, y) == (0x10, 0x3C, 0x85, 255)


def test_sixteen_px_is_exactly_16x16(renderer):
    icon = renderer.render_icon(BLUE_WHITE)
    image = icon.pixmap(QSize(16, 16), 1.0).toImage()
    assert (image.width(), image.height()) == (16, 16)
    assert rgba(image, 0, 0) == (0x10, 0x3C, 0x85, 255)


def test_colors_change_and_are_exact(renderer):
    gs = renderer.graphic_set
    for look in (BLUE_WHITE, IconAppearance("#FFDD32", "#202020"), IconAppearance("#087A38", "#58EE75")):
        image = renderer.render_image(look, 64)
        mask = alpha_values(gs.foreground_mask(64, False))
        bg = tuple(int(look.background_color[i:i + 2], 16) for i in (1, 3, 5))
        fg = tuple(int(look.symbol_color[i:i + 2], 16) for i in (1, 3, 5))
        full = [i for i, a in enumerate(mask) if a == 255]
        empty = [i for i, a in enumerate(mask) if a == 0]
        assert full and empty
        assert all(rgba(image, i % 64, i // 64) == (*fg, 255) for i in full)
        assert all(rgba(image, i % 64, i // 64) == (*bg, 255) for i in empty)


def test_edges_have_no_halo(renderer):
    """Partially covered pixels are a blend of only the two requested colours."""
    look = IconAppearance("#202020", "#FFDD32")
    image = renderer.render_image(look, 24)
    mask = alpha_values(renderer.graphic_set.foreground_mask(24, False))
    bg, fg = (0x20, 0x20, 0x20), (0xFF, 0xDD, 0x32)
    for i, a in enumerate(mask):
        if 0 < a < 255:
            t = a / 255
            expected = [round(f * t + b * (1 - t)) for f, b in zip(fg, bg)]
            got = rgba(image, i % 24, i // 24)
            assert all(abs(g - e) <= 2 for g, e in zip(got[:3], expected)), (got, expected)


def test_extension_layer_is_visible_in_symbol_color(renderer):
    plain = renderer.render_image(IconAppearance("#C7CCD2", "#CE2028"), 32)
    ext = renderer.render_image(GREY_RED_EXT, 32)
    ext_mask = alpha_values(renderer.graphic_set.layer_mask("symbol_ext", 32))
    bar_only = [i for i, a in enumerate(ext_mask) if a == 255
                and rgba(plain, i % 32, i // 32) == (0xC7, 0xCC, 0xD2, 255)]
    assert bar_only, "extension must add pixels outside the symbol"
    assert all(rgba(ext, i % 32, i // 32) == (0xCE, 0x20, 0x28, 255) for i in bar_only)


@pytest.mark.parametrize("opacity", [0.0, 0.2, 0.25, 0.4, 0.5, 0.77, 1.0])
def test_animation_only_changes_background_alpha(renderer, opacity):
    size = 32
    for look in (BLUE_WHITE, GREY_RED_EXT):
        image = renderer.render_image(look, size, background_opacity=opacity)
        mask = alpha_values(renderer.graphic_set.foreground_mask(size, look.symbol_ext))
        alpha = opacity_to_alpha(opacity)
        fg = tuple(int(look.symbol_color[i:i + 2], 16) for i in (1, 3, 5))
        bg = tuple(int(look.background_color[i:i + 2], 16) for i in (1, 3, 5))
        for i, m in enumerate(mask):
            r, g, b, a = rgba(image, i % size, i // size)
            if m == 255:  # fully opaque symbol pixels stay exactly 100 % symbol colour
                assert (r, g, b, a) == (*fg, 255)
            elif m == 0:  # pure background pixels carry exactly the animated alpha
                assert a == alpha
                if alpha >= 40:
                    assert all(abs(c - e) <= 3 for c, e in zip((r, g, b), bg))
            else:  # edge pixels: symbol alpha over animated background (source-over)
                assert a == pytest.approx(m + alpha * (255 - m) / 255, abs=1)


def test_invalid_input_is_rejected(renderer):
    with pytest.raises(InvalidAppearanceError):
        renderer.render_icon(IconAppearance("#12345", "#FFFFFF"))
    with pytest.raises(ValueError):
        renderer.render_image(BLUE_WHITE, 16, background_opacity=1.5)
    with pytest.raises(ValueError):
        renderer.render_image(BLUE_WHITE, 0)
    no_ext = IconRenderer(GraphicSet(make_shape(20, 20, QRect(5, 2, 10, 16))))
    with pytest.raises(InvalidAppearanceError, match="symbol_ext"):
        no_ext.render_icon(GREY_RED_EXT)


def test_cache_is_bounded(qapp):
    r = IconRenderer(max_cached_icons=5)
    for i in range(40):
        r.render_icon(IconAppearance(f"#0000{i:02X}", "#FFFFFF"))
        assert r.cached_icon_count <= 5
    assert r.cached_icon_count == 5
    r.render_icon(IconAppearance("#FF0000", "#FFFFFF"), background_opacity=0.5, cache=False)
    assert r.cached_icon_count == 5
    r.clear_cache()
    assert r.cached_icon_count == 0


def test_cached_icon_is_reused_and_equal(renderer):
    a = renderer.render_icon(BLUE_WHITE).pixmap(QSize(24, 24), 1.0).toImage()
    b = renderer.render_icon(IconAppearance("#103c85", "#ffffff")).pixmap(QSize(24, 24), 1.0).toImage()
    assert a.convertToFormat(QImage.Format.Format_ARGB32) == b.convertToFormat(QImage.Format.Format_ARGB32)


def test_renderer_with_custom_sizes(qapp):
    r = IconRenderer(sizes=(16, 40))
    assert sorted(s.width() for s in r.render_icon(BLUE_WHITE).availableSizes()) == [16, 40]
    with pytest.raises(ValueError):
        IconRenderer(sizes=())


@pytest.mark.parametrize("logical, dpr, physical", [(16, 1.25, 20), (16, 1.5, 24), (16, 2.0, 32), (32, 1.5, 48)])
def test_hidpi_requests_use_native_pixmaps_without_rescaling(renderer, logical, dpr, physical):
    icon = renderer.render_icon(BLUE_WHITE)
    image = icon.pixmap(QSize(logical, logical), dpr).toImage()
    assert (image.width(), image.height()) == (physical, physical)
    expected = renderer.render_image(BLUE_WHITE, physical)
    fmt = QImage.Format.Format_ARGB32
    assert image.convertToFormat(fmt) == expected.convertToFormat(fmt)

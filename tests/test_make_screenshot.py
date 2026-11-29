"""Tests for packaging/make_screenshot.py (used by the release workflow)."""

import importlib.util
from pathlib import Path

import pytest
from PySide6.QtGui import QImage

from syslog_monitor.parser import parse_datagram

ROOT = Path(__file__).resolve().parents[1]
NOW_MS = 1_760_000_000_000


@pytest.fixture(scope="module")
def screenshot():
    spec = importlib.util.spec_from_file_location("make_screenshot", ROOT / "packaging" / "make_screenshot.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_demo_data_is_deterministic_and_realistic(screenshot):
    datagrams = screenshot.demo_datagrams(NOW_MS)
    assert datagrams == screenshot.demo_datagrams(NOW_MS)
    times = [ts for _ip, ts, _payload in datagrams]
    assert times == sorted(times)
    assert NOW_MS - screenshot.SPAN_MS <= times[0] and times[-1] < NOW_MS
    events = [parse_datagram(payload, ip, 514, ts) for ip, ts, payload in datagrams]
    assert not any(event.issues for event in events)
    assert len({event.hostname for event in events}) == len(screenshot.DEVICES)
    severities = {event.severity for event in events}
    assert {2, 3, 4, 5, 6, 7} <= severities
    assert any(screenshot.HIGHLIGHT_TEXT in event.message for event in events[-4:])


def test_demo_fades_between_scenes_and_at_loop_boundary(screenshot, tmp_path):
    from PIL import Image, ImageSequence

    red = Image.new("RGB", (16, 16), (240, 0, 0))
    green = Image.new("RGB", (16, 16), (0, 240, 0))
    blue = Image.new("RGB", (16, 16), (0, 0, 240))
    frames = [(red, 2200, "live"), (green, 850, "live"), (blue, 3600, "search")]
    output = tmp_path / "demo.gif"
    screenshot._save_demo(frames, output)

    with Image.open(output) as gif:
        rendered = [(frame.convert("RGB").getpixel((8, 8)), frame.info["duration"])
                    for frame in ImageSequence.Iterator(gif)]
        assert gif.info["loop"] == 0
    assert rendered[:2] == [((240, 0, 0), 2200), ((0, 240, 0), 850)]
    assert rendered[2][0][1] > rendered[3][0][1] > rendered[4][0][1] > 0
    assert rendered[5][0][2] < rendered[6][0][2] < rendered[7][0][2]
    assert rendered[8] == ((0, 0, 240), 3600)
    assert rendered[9][0][2] > rendered[10][0][2] > rendered[11][0][2] > 0
    assert rendered[-3][0][0] < rendered[-2][0][0] < rendered[-1][0][0]


@pytest.mark.parametrize(("theme", "view"), [
    ("system", "main"), ("light", "main"), ("dark", "main"),
    ("dark", "columns"), ("light", "highlights"), ("light", "settings"), ("dark", "export"),
    ("dark", "history"), ("light", "analysis"), ("dark", "similar"),
])
def test_render_writes_png_of_requested_size(qapp, screenshot, tmp_path, theme, view, monkeypatch):
    demo_datagrams = screenshot.demo_datagrams
    monkeypatch.setattr(screenshot, "demo_datagrams",
                        lambda now_ms: demo_datagrams(now_ms)[-4:])
    height = 860 if view == "settings" else 760
    output = (screenshot.render(tmp_path / "shot.png", 1200, height) if theme == "system"
              else screenshot.render(tmp_path / "shot.png", 1200, height, theme=theme, view=view))
    image = QImage(str(output))
    assert not image.isNull()
    ratio = image.devicePixelRatio()
    # Qt's font-less offscreen plugin may force a larger minimum width.
    assert image.width() / ratio >= 1200 and image.height() / ratio == height


def test_gallery_cli_renders_all_expected_release_assets(screenshot, tmp_path, monkeypatch):
    calls = []

    def render(output, width, height, *, theme, view):
        calls.append((output, theme, view))
        return output

    monkeypatch.setattr(screenshot, "render", render)
    gallery = tmp_path / "screenshots"
    output = tmp_path / "screenshot.png"
    assert screenshot.main(["--output", str(output), "--gallery-dir", str(gallery)]) == 0
    assert calls == [
        (output, "system", "main"),
        (gallery / "screenshot-light.png", "light", "main"),
        (gallery / "screenshot-history.png", "dark", "history"),
        (gallery / "screenshot-analysis.png", "light", "analysis"),
        (gallery / "screenshot-similar.png", "dark", "similar"),
        (gallery / "screenshot-highlights.png", "light", "highlights"),
        (gallery / "screenshot-settings.png", "dark", "settings"),
    ]

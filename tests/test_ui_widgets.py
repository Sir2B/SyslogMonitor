import pytest

from conftest import BASE_MS, make_event

from syslog_monitor.query import TEXT_MODE_SUBSTRING, EventFilter, FilterRule, QueryRunner
from syslog_monitor.ui.filter_bar import FilterBar
from syslog_monitor.ui.formatting import format_bytes, format_count, format_event_details


def test_format_helpers():
    assert format_bytes(512) == "512 B"
    assert format_bytes(5 * 1024**3) == "5.0 GiB"
    assert format_count(1234567) == "1,234,567"


def test_filter_dropdowns_have_equal_height(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    bar.show()
    assert bar.severity_button.height() == bar.facility.height() == bar.rules_match.height()


def test_rule_delete_controls_remain_visible_without_hover(qtbot):
    from PySide6.QtCore import QEvent, QPointF
    from PySide6.QtGui import QEnterEvent
    from PySide6.QtWidgets import QApplication

    from syslog_monitor.ui.highlight_panel import HighlightPanel

    bar = FilterBar()
    highlights = HighlightPanel()
    for panel in (bar, highlights):
        qtbot.addWidget(panel)
        panel.show()
    filter_row = bar.add_rule(FilterRule(value="example"))
    for row in (filter_row, highlights.rule_rows[0]):
        assert row.edit_button.size() == row.remove_button.size()
        assert row.edit_button.size().width() == 20
        assert row.edit_button.size().height() == 20
        QApplication.sendEvent(row, QEvent(QEvent.Leave))
        assert not row.remove_button.isHidden()
        before = row.sizeHint()
        QApplication.sendEvent(row, QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
        assert not row.remove_button.isHidden()
        assert row.sizeHint() == before
        assert row.remove_button.parentWidget() is row.chip
        assert row.editor.layout().indexOf(row.remove_button) == -1
        QApplication.sendEvent(row, QEvent(QEvent.Leave))
        assert not row.remove_button.isHidden()
        assert row.sizeHint() == before
    filter_row.remove_button.click()
    assert bar.rule_rows == []
    highlights.rule_rows[0].remove_button.click()
    assert highlights.rule_rows == []


def test_flow_layout_keeps_items_together_until_they_overflow(qtbot):
    from PySide6.QtWidgets import QPushButton, QWidget

    from syslog_monitor.ui.flow_layout import FlowLayout

    panel = QWidget()
    layout = FlowLayout(panel, horizontal_spacing=0, vertical_spacing=0)
    buttons = [QPushButton(f"Item {i}") for i in range(3)]
    for button in buttons:
        button.setFixedSize(60, 24)
        layout.addWidget(button)
    qtbot.addWidget(panel)
    panel.resize(150, 60)
    panel.show()
    qtbot.waitUntil(lambda: buttons[2].geometry().top() > buttons[0].geometry().top())
    assert buttons[0].geometry().top() == buttons[1].geometry().top()
    assert buttons[2].geometry().top() > buttons[1].geometry().top()


def test_event_details_contains_everything():
    ev = make_event(0, severity=None, facility=None, message="hello")
    ev.issues = ("no_pri",)
    ev.raw = b"hello \xff"
    text = format_event_details(ev)
    assert "Severity:       Unknown" in text
    assert "No PRI header" in text
    assert "hello \\xff" in text
    assert "192.0.2.1:514" in text


def test_filter_bar_builds_filter_and_roundtrips_state(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    assert bar.current_filter() == EventFilter()
    with qtbot.waitSignal(bar.changed, timeout=2000):
        bar.add_rule(FilterRule("text", "contains", "disk full"))
    bar.set_severities({0, 1, 2, 3})
    bar.add_rule(FilterRule("sender", "contains", "192.0.2."))
    bar.facility.setCurrentIndex(bar.facility.findData(1))
    f = bar.current_filter()
    assert f.rules == (FilterRule("text", "contains", "disk full"),
                       FilterRule("sender", "contains", "192.0.2."))
    assert f.facility == 1
    assert f.severities == frozenset({0, 1, 2, 3})
    assert bar.severity_button.text() == "Severity: errors"

    state = bar.state()
    other = FilterBar()
    qtbot.addWidget(other)
    with qtbot.assertNotEmitted(other.changed, wait=400):
        other.restore_state(state)
    assert other.current_filter() == f

    with qtbot.waitSignal(bar.changed):
        bar.reset()
    assert bar.current_filter() == EventFilter()


def test_filter_bar_unknown_severity(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    bar.set_severities({None})
    assert bar.current_filter().severities == frozenset({None})
    restored = FilterBar()
    qtbot.addWidget(restored)
    restored.restore_state(bar.state())
    assert restored.current_filter().severities == frozenset({None})


def test_rule_rows_roundtrip_remove_and_reset(qtbot):
    bar = FilterBar()
    other = FilterBar()
    qtbot.addWidget(bar)
    qtbot.addWidget(other)
    bar.add_rule_button.click()
    row = bar.rule_rows[0]
    assert bar._editors.currentWidget() is row.editor and not bar._editors.isHidden()
    assert row.edit_button.isChecked()
    row.value.setText("heartbeat")
    row.operator.setCurrentIndex(row.operator.findData("not_contains"))
    bar.add_rule(FilterRule("app", "equals", "db"))
    bar.rules_match.setCurrentIndex(1)
    with qtbot.waitSignal(bar.changed, timeout=2000):
        row.value.setText("poll")
    f = bar.current_filter()
    assert f.rules == (FilterRule("message", "not_contains", "poll"),
                       FilterRule("app", "equals", "db"))
    assert f.rules_match == "any"
    with qtbot.assertNotEmitted(other.changed, wait=400):
        other.restore_state(bar.state())
    assert other.current_filter() == f
    with qtbot.waitSignal(other.changed, timeout=2000):
        other.rule_rows[0].remove_button.click()
    assert other.current_filter().rules == (FilterRule("app", "equals", "db"),)
    other.reset()
    assert other.current_filter() == EventFilter()
    assert not other.rule_rows


def test_filter_rule_row_has_compact_summary_and_toggleable_editor(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    row = bar.add_rule(FilterRule("text", "words", "disk fail", required=True))
    assert row.editor.isHidden()
    assert "Text (all fields) contains all words: disk fail" in row.summary_button.text()
    assert "Always AND" in row.summary_button.text()
    row.edit_button.click()
    assert bar._editors.currentWidget() is row.editor and not bar._editors.isHidden()
    row.value.setText("kernel panic")
    assert "kernel panic" in row.summary_button.text()
    row.summary_button.click()
    assert bar._editors.isHidden()
    assert not row.edit_button.isChecked()
    row.summary_button.click()
    assert bar._editors.currentWidget() is row.editor and row.edit_button.isChecked()


def test_filter_editor_marks_current_rule_and_close_keeps_changes(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    bar.show()
    first = bar.add_rule(FilterRule(value="first"))
    second = bar.add_rule(FilterRule(value="second", enabled=False))
    first.summary_button.click()
    assert not first.editing_label.isHidden() and second.editing_label.isHidden()
    assert not first.isHidden() and second.isHidden()
    assert not bar.other_rules_label.isHidden() and bar.other_rules_label.text() == "1 other rule hidden"
    assert "2px" in first.chip.styleSheet()
    second.summary_button.click()
    assert first.editing_label.isHidden() and not second.editing_label.isHidden()
    assert first.isHidden() and not second.isHidden()
    assert "2px dashed" in second.chip.styleSheet()
    second.value.setText("changed")
    assert "2px dashed" in second.chip.styleSheet()
    assert second.edit_button.text() == "✓" and second.edit_button.toolTip() == "Close editor"
    second.edit_button.click()
    assert bar._editors.isHidden() and second.editing_label.isHidden()
    assert not first.isHidden() and not second.isHidden() and bar.other_rules_label.isHidden()
    assert not second.edit_button.isChecked() and "1px dashed" in second.chip.styleSheet()
    assert second.rule().value == "changed" and not second.rule().enabled


def test_removing_edited_filter_restores_other_rules(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    bar.show()
    first = bar.add_rule(FilterRule(value="first"))
    second = bar.add_rule(FilterRule(value="second"))
    third = bar.add_rule(FilterRule(value="third"))
    second.summary_button.click()
    assert bar.other_rules_label.text() == "2 other rules hidden"
    second.remove_button.click()
    assert bar._editors.isHidden() and bar.other_rules_label.isHidden()
    assert not first.isHidden() and not third.isHidden()
    assert bar.current_filter().rules == (first.rule(), third.rule())


def test_filter_editing_controls_are_localized(qtbot):
    from syslog_monitor.i18n import set_language

    set_language("de")
    try:
        bar = FilterBar()
        qtbot.addWidget(bar)
        first = bar.add_rule(FilterRule(value="eins"))
        bar.add_rule(FilterRule(value="zwei"))
        first.summary_button.click()
        assert first.editing_label.text() == "In Bearbeitung"
        assert first.edit_button.accessibleName() == "Bearbeitung schließen"
        assert bar.other_rules_label.text() == "1 weitere Regel ausgeblendet"
    finally:
        set_language("en")


def test_filter_rule_enabled_state_roundtrips_and_legacy_rules_default_to_enabled(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    bar.restore_state({"rules": [{"value": "legacy"}, {"value": "disabled", "enabled": False}]})
    first, second = bar.rule_rows
    assert first.enabled.isChecked()
    assert not second.enabled.isChecked()
    assert "dashed" in second.chip.styleSheet()
    with qtbot.waitSignal(bar.changed, timeout=2000):
        second.enabled.click()
    assert second.rule().enabled and "solid" in second.chip.styleSheet()
    second.enabled.click()
    restored = FilterBar()
    qtbot.addWidget(restored)
    restored.restore_state(bar.state())
    assert restored.current_filter().rules == (FilterRule(value="legacy"),
                                                FilterRule(value="disabled", enabled=False))
    restored.rule_rows[1].enabled.click()
    assert restored.rule_rows[1].rule().enabled


def test_filter_rule_chips_flow_side_by_side_with_embedded_pencil(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    bar.resize(760, 180)
    bar.show()
    first = bar.add_rule(FilterRule(value="first"))
    second = bar.add_rule(FilterRule(value="second"))
    qtbot.waitUntil(lambda: second.geometry().y() > first.geometry().y())
    assert first.geometry().y() == bar.add_rule_button.geometry().y()
    assert first.edit_button.parentWidget() is first.chip


def test_restore_ignores_invalid_saved_rules(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    bar.restore_state({"rules": [{"field": "bogus", "operator": "contains", "value": "x"},
                                 {"unknown": 1},
                                 {"field": "app", "operator": "not_equals", "value": "db"}]})
    assert bar.current_filter().rules == (FilterRule("app", "not_equals", "db"),)


def test_filter_rule_match_options_roundtrip_and_validate(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    row = bar.add_rule(FilterRule(value="Disk", case_sensitive=True))
    assert row.match_options.case_button.isChecked()
    assert "· Aa" in row.summary_button.text()
    row.match_options.regex_button.click()
    row.value.setText("disk (")
    assert "invalid regex" in row.summary_button.text()
    assert "border" in row.value.styleSheet()
    row.value.setText(r"disk \d+")
    assert row.value.styleSheet() == ""
    assert row.rule() == FilterRule(value=r"disk \d+", case_sensitive=True, regex=True)
    other = FilterBar()
    qtbot.addWidget(other)
    other.restore_state(bar.state())
    assert other.current_filter().rules == bar.current_filter().rules
    row.field.setCurrentIndex(row.field.findData("text"))
    row.operator.setCurrentIndex(row.operator.findData("words"))
    assert not row.match_options.isEnabled()
    assert row.value.styleSheet() == ""
    assert "· Aa" not in row.summary_button.text()


def test_legacy_filters_migrate_without_changing_or_semantics(qtbot, store):
    events = [
        make_event(0, message="disk failure", app_name="web", severity=3),
        make_event(1, message="disk failure", app_name="db", severity=6),
        make_event(2, message="disk failure", app_name="other", severity=7),
        make_event(3, message="other message", app_name="web", severity=3),
    ]
    store.insert(events)
    bar = FilterBar()
    qtbot.addWidget(bar)
    bar.restore_state({
        "text": "disk fail", "sender": "192.0.2.", "rules_match": "any",
        "rules": [{"field": "app", "operator": "equals", "value": "web"},
                  {"field": "app", "operator": "equals", "value": "db"}],
    })
    f = bar.current_filter()
    assert f.text == f.sender == ""
    assert f.rules[-2:] == (FilterRule("text", "words", "disk fail", required=True),
                            FilterRule("sender", "contains", "192.0.2.", required=True))
    with_runner = QueryRunner(store.path)
    try:
        assert {r.app_name for r in with_runner.fetch_older(f, None, 20)} == {"web", "db"}
        assert with_runner.histogram(f, BASE_MS, BASE_MS + 4, 4).total == 2
    finally:
        with_runner.close()
    state = bar.state()
    assert "text" not in state and "sender" not in state and "mode" not in state
    bar.restore_state(state)
    assert bar.current_filter() == f


def test_legacy_substring_and_app_migrate(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    bar.restore_state({"text": "code_17", "mode": TEXT_MODE_SUBSTRING, "app": "web"})
    assert bar.current_filter().rules == (
        FilterRule("text", "contains", "code_17"), FilterRule("app", "contains", "web"))


def test_word_operators_follow_field_and_required_roundtrips(qtbot):
    bar = FilterBar()
    qtbot.addWidget(bar)
    row = bar.add_rule(FilterRule("text", "words", "disk", required=True))
    assert row.rule().operator == "words"
    row.field.setCurrentIndex(row.field.findData("message"))
    assert row.operator.findData("words") == -1
    assert row.rule().field == "message"
    assert row.rule().required
    row.field.setCurrentIndex(row.field.findData("text"))
    assert row.operator.findData("words") >= 0


def test_app_icon_exports_multi_resolution_ico(qtbot):
    import struct

    from PySide6.QtCore import QSize
    from PySide6.QtGui import QImage

    from syslog_monitor.ui.icons import ICO_SIZES, app_ico_bytes, app_icon
    icon = app_icon()
    assert not icon.isNull()
    data = app_ico_bytes()
    reserved, kind, count = struct.unpack_from("<HHH", data)
    assert (reserved, kind, count) == (0, 1, len(ICO_SIZES))
    for i, size in enumerate(ICO_SIZES):
        width, _h, _c, _r, _planes, _bpp, length, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
        assert width == (0 if size == 256 else size)
        image = QImage.fromData(data[offset:offset + length], "PNG")
        assert (image.width(), image.height()) == (size, size)
        # Compare physical ICO pixels independently of the screen's scaling.
        assert image.convertToFormat(QImage.Format_ARGB32_Premultiplied) == icon.pixmap(QSize(size, size), 1.0).toImage()


def test_refreshed_app_icon_preserves_status_and_transparency(qtbot):
    from syslog_monitor.ui.icons import ICO_SIZES, STATE_COLORS, app_pixmap

    for size in ICO_SIZES:
        images = {state: app_pixmap(size, state).toImage() for state in STATE_COLORS}
        for image in images.values():
            assert image.pixelColor(0, 0).alpha() == 0
        assert images["running"] != images["stopped"]
        assert images["running"] != images["error"]
        assert images["stopped"] != images["error"]
        assert not any(
            color.alpha() and color.green() > color.red() + 30 and color.green() > color.blue() + 30
            for y in range(size) for x in range(round(29 * size / 64))
            for color in (images["running"].pixelColor(x, y),))


@pytest.mark.parametrize("size", [64, 256])
def test_app_magnifier_has_full_rainbow_in_every_status(qtbot, size):
    from syslog_monitor.ui.icons import STATE_COLORS, app_pixmap

    scale = size / 64
    for state in STATE_COLORS:
        image = app_pixmap(size, state).toImage()
        hues = set()
        for y in range(round(23 * scale), round(49 * scale)):
            for x in range(round(31 * scale), round(56 * scale)):
                distance_squared = ((x + 0.5) / scale - 43) ** 2 + ((y + 0.5) / scale - 35.5) ** 2
                if not 9.5 ** 2 <= distance_squared <= 12.5 ** 2:
                    continue
                color = image.pixelColor(x, y)
                if color.saturation() > 70 and color.value() > 150:
                    hues.add(color.hsvHue() // 60)
        assert set(range(6)) <= hues, (size, state, hues)
        handle = image.pixelColor(round(55 * scale), round(48 * scale))
        assert handle.blue() > handle.green() and handle.red() > handle.green()


def test_app_icon_has_open_magnifier_and_colored_tray_states(qtbot):
    from syslog_monitor.ui.icons import app_pixmap

    running = app_pixmap().toImage()
    lens_interior = running.pixelColor(43, 36)
    assert running.pixelColor(43, 25).lightness() > lens_interior.lightness() + 40
    assert running.pixelColor(55, 48).lightness() > lens_interior.lightness() + 40
    blue = running.pixelColor(20, 17)
    grey = app_pixmap(state="stopped").toImage().pixelColor(20, 17)
    red = app_pixmap(state="error").toImage().pixelColor(20, 17)
    assert blue.blue() > blue.red()
    assert grey.red() == grey.green() == grey.blue()
    assert red.red() > red.blue()


def test_vivid_magnifier_is_consistent_across_statuses(qtbot):
    from syslog_monitor.ui.icons import STATE_COLORS, app_pixmap

    colors = [app_pixmap(256, state).toImage().pixelColor(172, 100) for state in STATE_COLORS]
    assert colors[0].saturation() > 125
    assert all(color == colors[0] for color in colors)


def test_splash_uses_same_app_icon(qtbot):
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QPainter, QPixmap
    from syslog_monitor.ui.icons import app_pixmap
    from syslog_monitor.ui.splash import StartupSplash

    splash = StartupSplash()
    qtbot.addWidget(splash)
    actual = splash.pixmap().toImage()
    scale = actual.devicePixelRatio()
    expected = QPixmap(actual.size())
    expected.setDevicePixelRatio(scale)
    expected.fill(Qt.transparent)
    painter = QPainter(expected)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.drawPixmap(QRectF(32, 38, 72, 72), app_pixmap(144), QRectF(0, 0, 144, 144))
    painter.end()
    expected = expected.toImage()
    for x, y in ((80, 66), (93, 88), (60, 58)):
        x, y = round(x * scale), round(y * scale)
        assert expected.pixelColor(x, y).alpha() == 255
        assert actual.pixelColor(x, y) == expected.pixelColor(x, y)


@pytest.mark.parametrize("size", [24, 48, 96])
def test_settings_icon_has_broad_gear_teeth_instead_of_wheel_spokes(qtbot, size):
    from PySide6.QtGui import QPalette
    from syslog_monitor.ui.icons import navigation_icon

    image = navigation_icon("settings", QPalette()).pixmap(size).toImage()
    scale = size / 24
    assert image.pixelColor(round(10 * scale), round(2.5 * scale)).alpha() > 100
    assert image.pixelColor(round(14 * scale), round(2.5 * scale)).alpha() > 100
    assert image.pixelColor(round(12 * scale), round(5 * scale)).alpha() == 0
    assert image.pixelColor(round(12 * scale), round(12 * scale)).alpha() == 0
    assert image.pixelColor(0, 0).alpha() == 0

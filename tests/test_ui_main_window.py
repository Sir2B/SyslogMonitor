"""Main-window integration tests: layout, pages, state and lifecycle."""

import time
import pytest
from PySide6.QtCore import QAbstractAnimation, QPoint, QRect, QSettings, QSize, Qt
from PySide6.QtWidgets import QApplication
from syslog_monitor.query import FilterRule, HighlightRule
from ui_test_helpers import send


@pytest.mark.parametrize("window", ["compact"], indirect=True)
def test_compact_panel_bar_opens_sections_and_preserves_filters(qtbot, window):
    assert all(card.panel.isHidden() for card in window.tool_cards.values())
    assert all(not button.isChecked() for button in window.panel_buttons.values())
    buttons = list(window.panel_buttons.values())
    assert all(not button.icon().isNull() and button.accessibleName() for button in buttons)
    assert len({button.mapTo(window, QPoint()).y() for button in buttons}) == 1
    window.panel_buttons["filter"].click()
    assert not window.filter_section.panel.isHidden() and window.highlight_section.panel.isHidden()
    row = window.filter_bar.add_rule(FilterRule(value="disk"))
    window.filter_bar.add_rule(FilterRule(value="off", enabled=False))
    window.filter_bar.add_rule(FilterRule(value="(", regex=True))
    qtbot.waitUntil(lambda: window.panel_buttons["filter"].text() == "1", timeout=2000)
    window.panel_buttons["filter"].click()
    qtbot.waitUntil(window.filter_section.panel.isHidden)
    assert window.filter_bar.current_filter().rules[0] == row.rule()
    window.filter_bar.set_quick("app_name", {"app"})
    window.filter_bar.set_severities({3})
    window.filter_bar.facility.setCurrentIndex(window.filter_bar.facility.findData(1))
    assert window.panel_buttons["filter"].text() == "4"
    window.filter_bar.reset()
    assert window.panel_buttons["filter"].text() == ""
    window.highlights.rule_rows[0].enabled.click()
    assert window.panel_buttons["highlight"].text() == ""
    window.panel_buttons["highlight"].click()
    assert not window.highlight_section.panel.isHidden() and window.filter_section.panel.isHidden()
    window.panel_buttons["highlight"].click()
    qtbot.waitUntil(window.highlight_section.panel.isHidden)
    window.focus_search()
    assert window.panel_buttons["search"].isChecked() and window.search_text.hasFocus()
    window.panel_buttons["search"].click()
    qtbot.waitUntil(window.search_section.panel.isHidden)


@pytest.mark.parametrize("window", ["compact"], indirect=True)
def test_collapsed_tools_show_only_active_elided_previews(qtbot, window):
    text = "Disk failure while connecting to the storage controller"
    row = window.filter_bar.add_rule(FilterRule(value=text))
    window.filter_bar.add_rule(FilterRule(value="disabled filter", enabled=False))
    window.filter_bar.add_rule(FilterRule(value="(?P<bad", regex=True))
    window.highlights.rule_rows[0].value.setText("Initializing system and starting services")
    window.highlights.add_rule(HighlightRule("disabled highlight", enabled=False))
    window.highlights.add_rule(HighlightRule("(?P<bad", regex=True))
    filter_card = window.filter_section
    highlight_card = window.highlight_section
    qtbot.waitUntil(lambda: window.panel_buttons["filter"].text() == "1")
    assert filter_card.summary.isVisible() and highlight_card.summary.isVisible()
    assert filter_card.summary.toolTip() == text
    assert highlight_card.summary.toolTip() == "Initializing system and starting services"
    assert filter_card.summary.text().endswith("…")
    assert highlight_card.summary.text().endswith("…")
    assert filter_card.summary.fontMetrics().horizontalAdvance(filter_card.summary.text()) <= 110
    window.filter_bar.add_rule(FilterRule(value="network timeout"))
    qtbot.waitUntil(lambda: window.panel_buttons["filter"].text() == "2")
    assert "network timeout" in filter_card.summary.toolTip()
    row.enabled.click()
    qtbot.waitUntil(lambda: filter_card.summary.toolTip() == "network timeout")
    filter_card.summary.click()
    assert window.panel_buttons["filter"].isChecked() and filter_card.summary.isHidden()
    window.panel_buttons["filter"].click()
    qtbot.waitUntil(filter_card.panel.isHidden)
    assert filter_card.summary.isVisible()


@pytest.mark.parametrize("window", ["compact"], indirect=True)
def test_collapsed_filter_preview_marks_only_not_equals(qtbot, window):
    value = "Initializing system and connecting to a storage controller"
    row = window.filter_bar.add_rule(FilterRule("text", "not_equals", value))
    for text in ("two", "three", "four"):
        window.filter_bar.add_rule(FilterRule(value=text))
    card = window.filter_section
    qtbot.waitUntil(lambda: card.summary.text().startswith("≠ "))
    assert card.summary.text().endswith("; two; three")
    assert card.summary.toolTip() == f"≠ {value}; two; three; four"
    assert card.more_button.text() == "+1"
    for operator in ("equals", "contains", "not_contains", "words", "not_words"):
        row.operator.setCurrentIndex(row.operator.findData(operator))
        qtbot.waitUntil(lambda: not window.filter_bar._debounce.isActive())
        assert not card.summary.toolTip().startswith("≠ ")
        assert not card.summary.text().startswith("≠ ")
    row.operator.setCurrentIndex(row.operator.findData("not_equals"))
    qtbot.waitUntil(lambda: card.summary.toolTip().startswith("≠ "))
    row.enabled.click()
    qtbot.waitUntil(lambda: card.summary.text() == "two; three; four")
    assert card.more_button.isHidden()


@pytest.mark.parametrize("window", ["compact"], indirect=True)
def test_collapsed_previews_show_three_active_entries_and_indicate_more(qtbot, window):
    window.highlights.rule_rows[0].value.setText("one")
    filter_first = window.filter_bar.add_rule(FilterRule(value="one"))
    for text in ("two", "three"):
        window.filter_bar.add_rule(FilterRule(value=text))
        window.highlights.add_rule(HighlightRule(text))
    window.filter_bar.add_rule(FilterRule(value="inactive", enabled=False))
    window.highlights.add_rule(HighlightRule("inactive", enabled=False))
    for name in ("filter", "highlight"):
        card = window.tool_cards[name]
        assert window.panel_buttons[name].text() == "3"
        assert card.summary.text() == "one; two; three"
        assert card.summary.toolTip() == "one; two; three"
        assert card.more_button.isHidden()

    filter_fourth = window.filter_bar.add_rule(FilterRule(value="four"))
    highlight_fourth = window.highlights.add_rule(HighlightRule("four"))
    for name in ("filter", "highlight"):
        card = window.tool_cards[name]
        assert window.panel_buttons[name].text() == "4"
        assert card.summary.text() == "one; two; three"
        assert card.summary.toolTip() == "one; two; three; four"
        assert card.more_button.isVisible() and card.more_button.text() == "+1"
        assert card.more_button.accessibleName() == "Show 1 more active entry"
        assert card.more_button.toolTip() == card.more_button.accessibleName()
        qtbot.mouseClick(card.more_button, Qt.LeftButton)
        assert window.panel_buttons[name].isChecked() and card.more_button.isHidden()
        window.panel_buttons[name].click()
        qtbot.waitUntil(card.panel.isHidden)
        assert card.more_button.isVisible()
    fifth = window.highlights.add_rule(HighlightRule("five"))
    assert window.highlight_section.more_button.text() == "+2"
    assert window.highlight_section.more_button.accessibleName() == "Show 2 more active entries"
    fifth.enabled.click()
    filter_first.value.setText("...")
    qtbot.waitUntil(lambda: window.filter_section.summary.text() == "...; two; three")
    assert window.filter_section.more_button.text() == "+1"
    filter_first.value.setText("one")
    window.highlights.rule_rows[0].value.setText("...")
    qtbot.waitUntil(lambda: window.highlight_section.summary.text() == "...; two; three")
    assert window.highlight_section.more_button.text() == "+1"
    window.highlights.rule_rows[0].value.setText("one")
    filter_fourth.enabled.click()
    highlight_fourth.enabled.click()
    for name in ("filter", "highlight"):
        assert window.tool_cards[name].summary.text() == "one; two; three"
        assert window.tool_cards[name].more_button.isHidden()
    long_text = "Initializing system and connecting to a storage controller"
    filter_first.value.setText(long_text)
    window.highlights.rule_rows[0].value.setText(long_text)
    for name in ("filter", "highlight"):
        card = window.tool_cards[name]
        assert card.summary.text().endswith("…; two; three")
        assert card.summary.toolTip() == f"{long_text}; two; three"
    window.resize(1100, 750)
    for row in window.filter_bar.rule_rows[:3]:
        row.value.setText(long_text)
    for row in window.highlights.rule_rows[:3]:
        row.value.setText(long_text)
    filter_fourth.enabled.click()
    highlight_fourth.enabled.click()
    qtbot.waitUntil(lambda: all(card.width_animation.state() == QAbstractAnimation.Stopped
                               for card in window.tool_cards.values()))
    for name in ("filter", "highlight"):
        summary = window.tool_cards[name].summary
        more = window.tool_cards[name].more_button
        assert len(summary.text().split("; ")) == 3
        assert window.rect().contains(summary.mapTo(window, summary.rect().bottomRight()))
        assert more.isVisible() and more.text() == "+1"
        assert window.rect().contains(more.mapTo(window, more.rect().bottomRight()))
    assert window.rect().contains(window.search_text.mapTo(window, window.search_text.rect().bottomRight()))


@pytest.mark.parametrize("window", ["compact"], indirect=True)
def test_search_is_wider_and_usable_without_expanding(qtbot, window):
    qtbot.waitUntil(lambda: window.search_text.isVisible() and window.search_text.width() >= 200)
    assert window.search_section.width() > window.highlight_section.width()
    assert window.search_section.width() > window.filter_section.width()
    assert window.search_section.rect().contains(
        window.search_text.mapTo(window.search_section, window.search_text.rect().bottomRight()))
    send(window, "<134>Nov 25 00:00:00 host app: needle",
         "<134>Nov 25 00:00:01 host app: context")
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    qtbot.mouseClick(window.search_text, Qt.LeftButton)
    qtbot.keyClicks(window.search_text, "needle")
    qtbot.keyClick(window.search_text, Qt.Key_Return)
    qtbot.waitUntil(lambda: window._search_cursor is not None)
    assert not window.panel_buttons["search"].isChecked()
    assert window.search_section.panel.isHidden()
    row = window.model.row_at(window.table.currentIndex().row())
    assert row is not None and "needle" in row.message


def test_time_controls_heights_match_at_zoom(qtbot, window):
    from syslog_monitor.ui.palette import apply_theme

    source, time_range = window.source_selector, window.range_combo
    controls = (time_range, window.clear_view_button, window.reset_zoom_button)

    def heights_match():
        return all(control.height() == source.height() for control in controls)

    assert time_range.height() == source.height() == source.sizeHint().height()
    assert heights_match()
    try:
        for factor in (1.5, 0.8):
            window.zoom_controller.set_zoom(factor)
            qtbot.waitUntil(heights_match)
            assert all(control.minimumHeight() == source.minimumHeight() for control in controls)
        window.zoom_controller.set_zoom(1.0)
        for theme in ("dark", "light", "system"):
            apply_theme(theme)
            qtbot.waitUntil(heights_match)
    finally:
        window.zoom_controller.set_zoom(1.0)
        apply_theme(window.service.settings.theme)


@pytest.mark.parametrize("window", ["compact"], indirect=True)
def test_panel_animation_keeps_toggle_visible_and_handles_rapid_clicks(qtbot, window):
    from PySide6.QtCore import QAbstractAnimation

    button = window.panel_buttons["filter"]
    card = window.filter_section
    window.resize(1300, 750)
    QApplication.processEvents()
    position = button.mapTo(window, QPoint())
    width = card.width()
    button.click()
    qtbot.waitUntil(lambda: card.panel.maximumHeight() > 0)
    assert card.panel.animation.state() == QAbstractAnimation.Running
    assert button.isVisible() and button.mapTo(window, QPoint()) == position, (
        card.geometry(), button.geometry(), card.collapsed_width(), window.rules_splitter.geometry())
    button.click()
    button.click()
    qtbot.waitUntil(lambda: card.panel.animation.state() == QAbstractAnimation.Stopped)
    qtbot.waitUntil(lambda: card.width_animation.state() == QAbstractAnimation.Stopped)
    qtbot.waitUntil(lambda: card.width() > width)
    qtbot.waitUntil(lambda: card.width() >= 600)
    assert card.panel.expanded and card.panel.height() > 0
    window.zoom_controller.set_zoom(1.5)
    assert card.panel.maximumHeight() == 16777215
    window.zoom_controller.set_zoom(1.0)
    button.click()
    qtbot.waitUntil(card.panel.isHidden)
    assert button.isVisible() and not button.isChecked()


@pytest.mark.parametrize("window", ["compact"], indirect=True)
@pytest.mark.parametrize("name", ["filter", "highlight", "search"])
def test_open_tool_provides_editing_space_and_resizes(qtbot, window, name):
    window.resize(1300, 750)
    QApplication.processEvents()
    card = window.tool_cards[name]
    window.panel_buttons[name].click()
    qtbot.waitUntil(lambda: card.width_animation.state() == QAbstractAnimation.Stopped)
    qtbot.waitUntil(lambda: card.width() >= 600)
    assert card.panel.height() >= card.panel.content.minimumHeight()
    buttons = list(window.panel_buttons.values())
    assert len({button.mapTo(window, QPoint()).y() for button in buttons}) == 1
    if name == "search":
        assert card.rect().contains(window.search_text.mapTo(card, window.search_text.rect().center()))
    else:
        panel = window.filter_bar if name == "filter" else window.highlights
        panel.add_rule_button.click()
        qtbot.waitUntil(lambda: card.width_animation.state() == QAbstractAnimation.Stopped)
        qtbot.wait(100)
        viewport = card.panel.content.viewport()
        row = panel.rule_rows[-1]
        for widget in (row.value, row.edit_button):
            assert viewport.rect().contains(widget.mapTo(viewport, widget.rect().center()))
    width = card.width()
    window.resize(window.width() + 300, window.height())
    qtbot.waitUntil(lambda: card.width() > width + 200)
    window.panel_buttons[name].click()
    qtbot.waitUntil(lambda: card.width() == card.collapsed_width())
    qtbot.waitUntil(card.panel.isHidden)


def test_sidebar_width_animates_and_can_reverse(qtbot, window):
    from PySide6.QtCore import QAbstractAnimation

    rail = window.sidebar
    original = rail.width()
    rail.toggle.click()
    qtbot.waitUntil(lambda: rail.width() > original)
    assert rail.width_animation.state() == QAbstractAnimation.Running
    rail.toggle.click()
    rail.toggle.click()
    qtbot.waitUntil(lambda: rail.width_animation.state() == QAbstractAnimation.Stopped)
    assert rail.expanded and rail.width() > original
    rail.toggle.click()
    qtbot.waitUntil(lambda: rail.width_animation.state() == QAbstractAnimation.Stopped)
    qtbot.waitUntil(lambda: rail.width() == original)


def test_client_checks_dialog_keeps_normal_receiver_unchanged(qtbot, window):
    original_port = window.service.bound_port
    window.diagnostics_action.trigger()
    dialog = window._diagnostics_dialog
    assert dialog is not None
    assert window.current_page == "validation"
    assert window.service.bound_port == original_port
    window.show_page("logs")
    assert window._diagnostics_dialog is dialog
    send(window, "<134>Nov  6 00:00:00 client app: normal reception")
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)


@pytest.mark.parametrize("scale", [1.0, 1.5])
def test_expanded_navigation_has_more_space_between_icon_and_text(qtbot, scale):
    from PySide6.QtGui import QColor, QIcon, QPixmap
    from syslog_monitor.ui.navigation import NavigationButton

    button = NavigationButton()
    qtbot.addWidget(button)
    font = button.font()
    font.setPointSizeF(font.pointSizeF() * scale)
    button.setFont(font)
    button.expanded = True
    button.update_icon_size()
    button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    button.setText("Test")
    pixmap = QPixmap(button.iconSize())
    pixmap.fill(QColor("red"))
    button.setIcon(QIcon(pixmap))
    button.setStyleSheet("QToolButton { border: none; background: white; color: black; padding: 0px; }")
    button.resize(button.sizeHint())
    button.show()
    image = button.grab().toImage()
    red = []
    text = []
    for y in range(image.height()):
        for x in range(image.width()):
            color = image.pixelColor(x, y)
            if color.red() > 200 and color.green() < 30 and color.blue() < 30:
                red.append(x)
            elif max(color.red(), color.green(), color.blue()) < 100:
                text.append(x)
    assert red and text
    expected = round(8 * button.fontMetrics().height() / button._base_height)
    assert min(text) - max(red) - 1 >= expected


@pytest.mark.parametrize("expanded", [False, True])
@pytest.mark.parametrize("name", ["app", "logs", "toggle"])
def test_navigation_alignment_matches_sidebar_mode(qtbot, window, expanded, name):
    from PySide6.QtGui import QColor, QIcon, QPixmap

    rail = window.sidebar
    rail.set_expanded(expanded)
    rail.finish_transition()
    rail.setFixedWidth(300)
    button = rail.mark if name == "app" else rail.toggle if name == "toggle" else rail.buttons[name]
    button.setStyleSheet("QToolButton { border: none; background: white; color: black; padding: 0px; }")
    pixmap = QPixmap(button.iconSize())
    pixmap.fill(QColor("red"))
    button.setIcon(QIcon(pixmap))
    QApplication.processEvents()
    image = button.grab().toImage()
    red = [
        x for y in range(image.height()) for x in range(image.width())
        if image.pixelColor(x, y) == QColor("red")]
    assert red
    expected = (round(8 * button.fontMetrics().height() / button._base_height)
                if expanded else (button.width() - button.iconSize().width()) // 2)
    assert min(red) == expected
    if expanded:
        text = [
            x for y in range(image.height()) for x in range(image.width())
            if image.pixelColor(x, y) == QColor("black")]
        assert text
        expected_text = expected + button.iconSize().width() + expected
        assert expected_text <= min(text) < expected_text + button.fontMetrics().height() / 2


def test_sidebar_navigation_is_compact_expandable_and_stateful(qtbot, window):
    from syslog_monitor.ui.icons import app_pixmap

    expected_icon = app_pixmap().toImage()
    assert window.windowIcon().pixmap(QSize(64, 64), 1.0).toImage() == expected_icon
    assert window.sidebar.mark.icon().pixmap(QSize(64, 64), 1.0).toImage() == expected_icon
    assert window.current_page == "logs"
    assert list(window.sidebar.buttons) == [
        "search", "logs", "analysis", "compare", "import", "export", "validation", "receive", "settings", "about",
        "quit"]
    collapsed_width = window.sidebar.width()
    compact_icon = window.sidebar.buttons["logs"].iconSize()
    assert all(not button.icon().isNull() for button in window.sidebar.buttons.values())
    assert window.sidebar.buttons["logs"].toolButtonStyle() == Qt.ToolButtonIconOnly
    assert window.sidebar.mark.toolButtonStyle() == Qt.ToolButtonIconOnly
    assert window.sidebar.mark.iconSize().width() >= 2 * compact_icon.width()
    assert window.sidebar.mark.height() >= window.sidebar.mark.iconSize().height() + 16
    assert window.sidebar.mark.geometry().x() == window.sidebar.buttons["logs"].geometry().x()
    assert window.sidebar.mark.width() == window.sidebar.buttons["logs"].width()
    qtbot.mouseClick(window.sidebar.toggle, Qt.LeftButton)
    qtbot.waitUntil(lambda: window.sidebar.width() > collapsed_width)
    assert window.sidebar.buttons["logs"].iconSize().width() > compact_icon.width()
    assert window.sidebar.buttons["logs"].toolButtonStyle() == Qt.ToolButtonTextBesideIcon
    assert window.sidebar.mark.text() == "Syslog Monitor"
    assert window.sidebar.mark.toolButtonStyle() == Qt.ToolButtonTextBesideIcon
    assert window.sidebar.mark.iconSize().width() >= 1.5 * window.sidebar.buttons["logs"].iconSize().width()
    assert all(button.accessibleName() and button.toolTip()
               for button in window.sidebar.buttons.values())
    window._save_ui_state()
    assert window._ui_state.value("sidebar_expanded") is True
    window.sidebar.set_expanded(False)
    window._ui_state.setValue("sidebar_expanded", True)
    window._restore_ui_state()
    assert window.sidebar.expanded
    for name in ("analysis", "compare", "export", "settings", "about", "validation", "logs"):
        qtbot.mouseClick(window.sidebar.buttons[name], Qt.LeftButton)
        assert window.current_page == name
        assert window.pages.currentWidget() is window._pages[name]
        assert window.sidebar.buttons[name].isChecked()
        assert sum(window.sidebar.buttons[key].isChecked()
                   for key in ("logs", "analysis", "compare", "export", "settings", "about", "validation")) == 1
    assert QApplication.activeModalWidget() is None


def test_compare_page_uses_real_boots_and_normalization(qtbot, window):
    send(window, "<134>Nov  6 00:00:00 host app: Initializing system",
         "<134>Nov  6 00:00:00 host app: disk 12 failed",
         "<134>Nov  6 00:00:00 host app: Initializing system",
         "<134>Nov  6 00:00:00 host app: disk 13 failed")
    qtbot.waitUntil(lambda: window.model.rowCount() == 4, timeout=5000)
    window.sidebar.buttons["compare"].click()
    page = window._compare_page
    qtbot.waitUntil(lambda: page.compare_button.isEnabled(), timeout=5000)
    assert page.left_boot.count() == 2
    page.ignore_numbers.setChecked(True)
    page.compare_button.click()
    qtbot.waitUntil(lambda: page.result is not None, timeout=5000)
    assert len(page.result.common) == 2
    assert not page.result.only_left and not page.result.only_right
    assert {pair[0].text for pair in page.result.common} == {
        "Initializing system", "disk 13 failed"}


def test_compare_page_updates_marker_and_selected_database(qtbot, window, store):
    from dataclasses import replace
    from conftest import make_event

    store.insert([make_event(0, message="CUSTOM start"), make_event(1, message="ready")])
    window.show_page("compare")
    page = window._compare_page
    qtbot.waitUntil(lambda: page._job is None, timeout=5000)
    window.apply_settings(replace(window.service.settings, boot_marker="CUSTOM"))
    window._source_changed(store.path, "archive")
    qtbot.waitUntil(lambda: page.compare_button.isEnabled(), timeout=5000)
    assert page.left_boot.count() == 1
    page.compare_button.click()
    qtbot.waitUntil(lambda: page.result is not None, timeout=5000)
    assert len(page.result.common) == 2
    assert page.result.common[0][0].text == "CUSTOM start"


def test_compare_two_selected_log_positions(qtbot, window, store):
    from conftest import make_event

    store.insert([
        make_event(0, source_ip="192.0.2.1", message="selected 1"),
        make_event(100, source_ip="192.0.2.1", message="after 1"),
        make_event(1000, source_ip="192.0.2.2", message="selected 2"),
        make_event(1100, source_ip="192.0.2.2", message="after 2"),
        make_event(2000, source_ip="192.0.2.1", message="later"),
    ])
    window._source_changed(store.path, "archive")
    qtbot.waitUntil(lambda: window.model.rowCount() == 5)
    assert not window.compare_selected_action.isEnabled()
    for event_id, modifiers in ((3, Qt.NoModifier), (1, Qt.ControlModifier)):
        index = next(window.model.index(i, 0) for i in range(window.model.rowCount())
                     if window.model.row_at(i).id == event_id)
        qtbot.mouseClick(window.table.viewport(), Qt.LeftButton, modifiers,
                         pos=window.table.visualRect(index).center())
    assert window.compare_selected_action.isEnabled()
    assert window.compare_selected_button.isVisible()
    qtbot.mouseClick(window.compare_selected_button, Qt.LeftButton)
    page = window._compare_page
    qtbot.waitUntil(lambda: page.result is not None, timeout=10000)
    assert window.current_page == "compare"
    assert [row.left.text for row in page.result.rows if row.left] == ["selected 1", "after 1", "later"]
    assert [row.right.text for row in page.result.rows if row.right] == ["selected 2", "after 2"]
    assert page.result.rows[0].left.cursor[1] == 1
    assert page.result.rows[0].right.cursor[1] == 3
    page.duration.setValue(1)
    assert page.result is None
    page.compare_button.click()
    qtbot.waitUntil(lambda: page.result is not None, timeout=10000)
    assert [row.left.text for row in page.result.rows if row.left] == ["selected 1", "after 1"]


def test_mark_positions_across_filter_changes_and_clear_on_source_change(qtbot, window, store):
    from conftest import make_event
    from PySide6.QtCore import QItemSelectionModel, QTimer
    from PySide6.QtGui import QContextMenuEvent
    from PySide6.QtWidgets import QMenu

    store.insert([
        make_event(0, source_ip="192.0.2.1", message="first position"),
        make_event(1, source_ip="192.0.2.1", message="first following"),
        make_event(100, source_ip="192.0.2.2", message="second position"),
        make_event(101, source_ip="192.0.2.2", message="second following"),
    ])
    window._source_changed(store.path, "archive")
    qtbot.waitUntil(lambda: window.model.rowCount() == 4)

    def select(event_id):
        index = next(window.model.index(i, 0) for i in range(window.model.rowCount())
                     if window.model.row_at(i).id == event_id)
        window.table.selectionModel().setCurrentIndex(
            index, QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows)

    chosen = []
    def choose_mark():
        menu = next((menu for menu in window.table.findChildren(QMenu) if menu.isVisible()), None)
        if menu is not None:
            chosen.append(window.mark_compare_action in menu.actions())
            window.mark_compare_action.trigger()
            menu.close()

    def close_menu():
        for menu in window.table.findChildren(QMenu):
            if menu.isVisible():
                menu.close()

    index = next(window.model.index(i, 0) for i in range(window.model.rowCount())
                 if window.model.row_at(i).id == 1)
    position = window.table.visualRect(index).center()
    fallback = QTimer(window, singleShot=True)
    fallback.timeout.connect(close_menu)
    fallback.start(2000)
    QTimer.singleShot(30, choose_mark)
    QApplication.sendEvent(window.table.viewport(), QContextMenuEvent(
        QContextMenuEvent.Mouse, position, window.table.viewport().mapToGlobal(position)))
    fallback.stop()
    assert chosen == [True]
    assert len(window._compare_markers) == 1 and not window.compare_selected_action.isEnabled()
    assert window.compare_selection_bar.isVisible() and window.clear_compare_marks_button.isVisible()
    window.mark_compare_action.trigger()
    assert len(window._compare_markers) == 1
    assert "already marked" in window.statusBar().currentMessage()
    qtbot.mouseClick(window.clear_compare_marks_button, Qt.LeftButton)
    assert not window._compare_markers and window.compare_selection_bar.isHidden()
    window.mark_compare_action.trigger()
    window.filter_bar.set_quick("source_ip", {"192.0.2.2"})
    qtbot.waitUntil(lambda: window.model.rowCount() == 2 and
                    all(window.model.row_at(i).source_ip == "192.0.2.2" for i in range(2)))
    assert window._compare_markers[0].id == 1
    select(3)
    window.mark_compare_action.trigger()
    assert window.compare_selected_action.isEnabled()
    qtbot.mouseClick(window.compare_selected_button, Qt.LeftButton)
    page = window._compare_page
    qtbot.waitUntil(lambda: page.result is not None, timeout=10000)
    assert [row.left.text for row in page.result.rows if row.left] == ["first position", "first following"]
    assert [row.right.text for row in page.result.rows if row.right] == ["second position", "second following"]
    window._source_changed(window.service.db_path, "")
    assert not window._compare_markers
    assert page._selected_rows is None


def test_compare_page_shows_differences_in_context(qtbot, window):
    send(window, "<134>Nov  6 00:00:00 host app: Initializing system",
         "<134>Nov  6 00:00:00 host app: common before",
         "<134>Nov  6 00:00:00 host app: only old",
         "<134>Nov  6 00:00:00 host app: common after",
         "<134>Nov  6 00:00:00 host app: Initializing system",
         "<134>Nov  6 00:00:00 host app: common before",
         "<134>Nov  6 00:00:00 host app: only new",
         "<134>Nov  6 00:00:00 host app: common after")
    qtbot.waitUntil(lambda: window.model.rowCount() == 8, timeout=5000)
    window.show_page("compare")
    page = window._compare_page
    qtbot.waitUntil(lambda: page.compare_button.isEnabled(), timeout=5000)
    page.compare_button.click()
    qtbot.waitUntil(lambda: page.result is not None, timeout=5000)
    left, right = page.left_table.model().rows, page.right_table.model().rows
    assert page.tabs.currentIndex() == 0
    assert left[1][2] == right[1][2] == "common before"
    assert left[2][0] == "Only left" and left[2][2] == "only new"
    assert right[2][0] == "Missing"
    assert left[3][0] == "Missing"
    assert right[3][0] == "Only right" and right[3][2] == "only old"
    assert left[4][2] == right[4][2] == "common after"


@pytest.mark.parametrize("newest_first", [True, False])
def test_compare_log_jump_selects_exact_id_at_equal_timestamp(qtbot, window, store, newest_first):
    from conftest import BASE_MS, make_event
    from syslog_monitor.ui.boot_compare_dialog import CompareMessage

    store.insert([make_event(message="same time first"), make_event(message="target"),
                  make_event(message="same time last")])
    window._source_changed(store.path, "archive")
    window.log_view.set_newest_first(newest_first)
    row = window.filter_bar.add_rule(FilterRule(value="time", enabled=False))
    window.filter_bar.set_quick("app_name", {"app"})
    qtbot.waitUntil(lambda: not window.filter_bar._debounce.isActive())
    state = window.filter_bar.state()
    window.show_page("compare")
    window._compare_page.open_log_requested.emit(
        CompareMessage("target", 0, cursor=(BASE_MS, 2), source_path=store.path))
    qtbot.waitUntil(lambda: window.search_result.text().startswith("Original log message selected"))
    selected = window.model.row_at(window.table.currentIndex().row())
    assert selected.cursor == (BASE_MS, 2) and selected.message == "target"
    assert window.model.rowCount() == 3
    assert window.current_page == "logs" and not window.live_action.isChecked()
    assert window.filter_bar.state() == state and window.filter_bar.rule_rows[0] is row
    assert window.list_filter().quick == (("app_name", ("app",)),)


@pytest.mark.parametrize("hidden_by_filter", [False, True])
def test_compare_log_jump_changes_only_needed_filters_and_ranges(qtbot, window, store, monkeypatch, hidden_by_filter):
    from conftest import BASE_MS, make_event
    from syslog_monitor.ui.boot_compare_dialog import CompareMessage
    from syslog_monitor.ui.main_window import CUSTOM_RANGE_INDEX, RANGE_PRESETS
    from PySide6.QtWidgets import QMessageBox

    questions = []
    def confirm(*args):
        questions.append(args)
        return QMessageBox.Yes
    monkeypatch.setattr(QMessageBox, "question", confirm)

    store.insert([make_event(message="target"), make_event(10000, message="context")])
    window._source_changed(store.path, "archive")
    rule = window.filter_bar.add_rule(FilterRule(value="excluded" if hidden_by_filter else "target"))
    if hidden_by_filter:
        window.filter_bar.set_severities({3})
        window.filter_bar.set_facilities({2, 3})
        window.filter_bar.set_quick("app_name", {"other app"})
        window.filter_bar.highlight_only.setChecked(True)
    window.range_combo.setCurrentIndex(CUSTOM_RANGE_INDEX)
    window._set_custom(BASE_MS + 5000, BASE_MS + 20000)
    window._range_changed()
    window.zoom_to(BASE_MS + 8000, BASE_MS + 15000)
    qtbot.waitUntil(lambda: not window.filter_bar._debounce.isActive())
    state = window.filter_bar.state()
    window.open_compare_log(CompareMessage("target", 0, cursor=(BASE_MS, 1), source_path=store.path))
    qtbot.waitUntil(lambda: window.search_result.text().startswith("Original log message selected"))
    assert window.model.row_at(window.table.currentIndex().row()).cursor == (BASE_MS, 1)
    assert window._zoom is None and not window.reset_zoom_action.isEnabled()
    assert window.range_combo.currentIndex() == len(RANGE_PRESETS) - 1
    assert window.list_filter().start_ms is None and window.list_filter().end_ms is None
    assert "zoom reset" in window.search_result.text()
    assert "time range changed to All" in window.search_result.text()
    if hidden_by_filter:
        assert not rule.enabled.isChecked() and rule.value.text() == "excluded"
        assert "filters disabled" in window.search_result.text()
        assert window.panel_buttons["filter"].text() == ""
        assert window.list_filter().severities is None and window.list_filter().facility is None
        assert window.list_filter().facilities is None
        assert not window.list_filter().quick and window.list_filter().highlights is None
        assert window.model.rowCount() == 2
        assert len(questions) == 1
        assert "subsequent paging" in questions[0][2]
        assert questions[0][-1] == QMessageBox.No
    else:
        assert window.filter_bar.state() == state
        assert "filters disabled" not in window.search_result.text()
        assert window.model.rowCount() == 1
        assert not questions
    window.log_view.load_head()
    qtbot.waitUntil(lambda: not window.queries.busy)
    assert window.model.rowCount() == (2 if hidden_by_filter else 1)


def test_compare_log_jump_declined_filter_reset_keeps_view_and_range(qtbot, window, store, monkeypatch):
    from conftest import BASE_MS, make_event
    from PySide6.QtWidgets import QMessageBox
    from syslog_monitor.ui.boot_compare_dialog import CompareMessage
    from syslog_monitor.ui.main_window import CUSTOM_RANGE_INDEX

    store.insert([make_event(message="target"), make_event(10000, message="visible neighbour")])
    window._source_changed(store.path, "archive")
    window.filter_bar.add_rule(FilterRule(value="visible neighbour"))
    window.range_combo.setCurrentIndex(CUSTOM_RANGE_INDEX)
    window._set_custom(BASE_MS + 5000, BASE_MS + 20000)
    window._range_changed()
    window.zoom_to(BASE_MS + 8000, BASE_MS + 15000)
    qtbot.waitUntil(lambda: not window.filter_bar._debounce.isActive())
    qtbot.waitUntil(lambda: not window.queries.busy)
    state, bounds, zoom = window.filter_bar.state(), window.custom_bounds(), window._zoom
    selection = window.table.currentIndex()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.No)
    window.open_compare_log(CompareMessage("target", 0, cursor=(BASE_MS, 1), source_path=store.path))
    qtbot.waitUntil(lambda: "cancelled" in window.search_result.text())
    assert window.filter_bar.state() == state
    assert window.custom_bounds() == bounds and window._zoom == zoom
    assert window.range_combo.currentIndex() == CUSTOM_RANGE_INDEX
    assert window.table.currentIndex() == selection
    assert window.model.rowCount() == 1 and window.model.row_at(0).message == "visible neighbour"


def test_compare_log_jump_preserves_range_when_only_zoom_hides_target(qtbot, window, store):
    from conftest import BASE_MS, make_event
    from syslog_monitor.ui.boot_compare_dialog import CompareMessage
    from syslog_monitor.ui.main_window import CUSTOM_RANGE_INDEX

    store.insert([make_event(message="target")])
    window._source_changed(store.path, "archive")
    window.range_combo.setCurrentIndex(CUSTOM_RANGE_INDEX)
    window._set_custom(BASE_MS - 1000, BASE_MS + 20000)
    window._range_changed()
    bounds = window.custom_bounds()
    window.zoom_to(BASE_MS + 8000, BASE_MS + 15000)
    window.open_compare_log(CompareMessage("target", 0, cursor=(BASE_MS, 1), source_path=store.path))
    qtbot.waitUntil(lambda: window.search_result.text().startswith("Original log message selected"))
    assert window.model.row_at(window.table.currentIndex().row()).cursor == (BASE_MS, 1)
    assert window._zoom is None
    assert window.range_combo.currentIndex() == CUSTOM_RANGE_INDEX
    assert window.custom_bounds() == bounds
    assert (window.list_filter().start_ms, window.list_filter().end_ms) == bounds
    assert "zoom reset" in window.search_result.text()
    assert "time range changed" not in window.search_result.text()


@pytest.mark.parametrize("cursor", [(1_760_000_000_000, 999), (1_760_000_000_001, 1)])
def test_compare_log_jump_missing_event_does_not_select_neighbour(qtbot, window, store, cursor):
    from conftest import make_event
    from syslog_monitor.ui.boot_compare_dialog import CompareMessage

    store.insert([make_event(message="neighbour")])
    window._source_changed(store.path, "archive")
    window.filter_bar.add_rule(FilterRule(value="hide neighbour"))
    qtbot.waitUntil(lambda: not window.filter_bar._debounce.isActive())
    qtbot.waitUntil(lambda: not window.queries.busy)
    state = window.filter_bar.state()
    window.open_compare_log(CompareMessage("deleted", 0, cursor=cursor, source_path=store.path))
    qtbot.waitUntil(lambda: window.search_result.text() == "Original log message no longer exists")
    assert window.statusBar().currentMessage() == "Original log message no longer exists"
    assert window.model.rowCount() == 0
    assert not window.table.currentIndex().isValid()
    assert window.filter_bar.state() == state


def test_compare_log_jump_discards_result_after_database_switch(qtbot, window, store, monkeypatch):
    from conftest import BASE_MS, make_event
    from syslog_monitor.query import EventFilter, QueryRunner
    from syslog_monitor.ui.boot_compare_dialog import CompareMessage

    store.insert([make_event(message="archive target")])
    window._source_changed(store.path, "archive")
    qtbot.waitUntil(lambda: not window.queries.busy)
    callbacks = []
    original_submit = window.queries.submit
    monkeypatch.setattr(window.queries, "submit", lambda job, callback: callbacks.append(callback))
    window.open_compare_log(CompareMessage("target", 0, cursor=(BASE_MS, 1), source_path=store.path))
    monkeypatch.setattr(window.queries, "submit", original_submit)
    window._source_changed(window.service.db_path, "")
    runner = QueryRunner(store.path)
    try:
        context = runner.fetch_context(EventFilter(), (BASE_MS, 1), 501, 251)
    finally:
        runner.close()
    callbacks[0]((context, False))
    assert window.model.rowCount() == 0
    assert not window.table.currentIndex().isValid()
    window.open_compare_log(CompareMessage("target", 0, cursor=(BASE_MS, 1), source_path=store.path))
    assert window.search_result.text() == "Original log message belongs to another database"
    assert window.statusBar().currentMessage() == "Original log message belongs to another database"


def test_sidebar_stays_expanded_across_zoom_and_page_creation(qtbot, window):
    rail = window.sidebar
    try:
        rail.set_expanded(True)
        qtbot.waitUntil(lambda: rail.width() > 100)
        qtbot.waitUntil(lambda: rail.width_animation.state() == QAbstractAnimation.Stopped)
        expanded_width = rail.width()
        window.zoom_controller.set_zoom(1.5)
        window.show_page("about")
        qtbot.waitUntil(lambda: rail.width() > expanded_width)
        assert rail.buttons["logs"].iconSize().width() > 26
        assert rail.mark.iconSize().width() >= 1.5 * rail.buttons["logs"].iconSize().width()
        assert rail.mark.height() >= rail.mark.iconSize().height() + 24
        rail.set_expanded(False)
        qtbot.waitUntil(lambda: rail.width() < expanded_width)
        window.show_page("settings")
        QApplication.processEvents()
        assert rail.width() < expanded_width
        window.focus_search()
        assert window.current_page == "logs" and window.search_text.hasFocus()
    finally:
        window.zoom_controller.set_zoom(1.0)


def test_quit_popup_preserves_page_and_distinguishes_minimize_and_exit(qtbot, window, monkeypatch):
    exited = []
    monkeypatch.setattr(window, "quit_application", lambda: exited.append(True))
    window.show_page("settings")
    page = window.pages.currentWidget()
    window.sidebar.buttons["quit"].click()
    assert window.current_page == "settings" and window.pages.currentWidget() is page
    assert window.quit_popup.isVisible() and window.isVisible()
    assert not window.sidebar.buttons["quit"].isChecked()
    QApplication.processEvents()
    minimize_position = window.minimize_button.mapToGlobal(QPoint())
    exit_position = window.exit_button.mapToGlobal(QPoint())
    assert minimize_position.y() == exit_position.y()
    assert minimize_position.x() + window.minimize_button.width() < exit_position.x()
    assert window.exit_button.height() < 60
    anchor = window.sidebar.buttons["quit"]
    assert window.quit_popup.x() >= anchor.mapToGlobal(QPoint(anchor.width(), 0)).x()
    assert anchor.screen().availableGeometry().contains(window.quit_popup.frameGeometry())
    assert "background: #b42318" in window.exit_button.styleSheet()
    assert not exited
    qtbot.keyClick(window.quit_popup, Qt.Key_Escape)
    assert not window.quit_popup.isVisible() and window.current_page == "settings"
    window.activateWindow()
    qtbot.waitUntil(window.isActiveWindow)
    window._settings_page.host.setFocus()
    qtbot.waitUntil(window._settings_page.host.hasFocus)
    qtbot.keyClick(window, Qt.Key_Q, Qt.ControlModifier)
    qtbot.waitUntil(window.quit_popup.isVisible)
    window.minimize_button.click()
    qtbot.waitUntil(window.isMinimized)
    assert window.service.listening and not exited
    window.show_and_raise()
    window.sidebar.buttons["quit"].click()
    window.exit_button.click()
    assert exited == [True] and not window.quit_popup.isVisible()


def test_about_and_settings_use_compact_top_left_content(qtbot, window):
    from syslog_monitor.ui.about_dialog import AboutDialog

    window.resize(1600, 1000)
    window.show_page("about")
    about = window._pages["about"].findChild(AboutDialog)
    qtbot.waitUntil(lambda: about.isVisible())
    QApplication.processEvents()
    assert about.width() > 640
    assert about.nav.count() == 10
    assert about.nav.item(0).text() == "Program"
    assert not window.storage_info.isVisible()
    about.show_section("storage")
    QApplication.processEvents()
    label = about.storage_label
    assert label.isVisible()
    assert label.width() > 200
    assert label.height() + 4 >= label.heightForWidth(label.width())
    assert "How to use this program" in about.sections["overview"].text()
    assert "Receiving messages" in about.sections["receiving"].text()
    assert about.pos().x() == 0 and about.pos().y() == 0
    about.show_section("program")
    QApplication.processEvents()
    assert about.details_label.geometry().top() - about.version_label.geometry().bottom() < 30
    window.show_page("settings")
    settings = window._settings_page
    QApplication.processEvents()
    assert settings.width() <= 860
    assert settings.pos().x() == 0 and settings.pos().y() == 0
    assert settings.height() < settings.parentWidget().height()


def test_storage_info_link_opens_storage_help_on_about_page(qtbot, window):
    from syslog_monitor.ui.about_dialog import AboutDialog
    from syslog_monitor.ui.settings_dialog import STORAGE_HELP_LINK

    window.show_page("settings")
    info = window._settings_page.storage_info["archive_budget"]
    info.click()
    assert info.popup.isVisible() and STORAGE_HELP_LINK in info.label.text()

    info.label.linkActivated.emit(STORAGE_HELP_LINK)
    assert not info.popup.isVisible()
    assert window.current_page == "about"
    about = window._pages["about"].findChild(AboutDialog)
    assert "Archive" in about.storage_label.text()

    window.storage_info.link_activated.emit("settings:budget")
    assert window.current_page == "settings"
    assert window._settings_page._search_highlight is window._settings_page.budget

@pytest.mark.parametrize("name", ["export", "validation"])
def test_export_and_validation_use_bounded_top_left_content(window, name):
    window.resize(1600, 1000)
    window.show_page(name)
    dialog = window._export_dialog if name == "export" else window._diagnostics_dialog
    QApplication.processEvents()
    assert dialog.width() <= 1000
    assert dialog.pos().x() == 0 and dialog.pos().y() == 0
    assert dialog.isVisible()


def test_embedded_validation_has_no_nested_form_scroll_area(window):
    from PySide6.QtWidgets import QScrollArea

    window.show_page("validation")
    assert not window._diagnostics_dialog.findChildren(QScrollArea)
    assert len(window._pages["validation"].findChildren(QScrollArea)) == 1


def test_minimize_to_tray_keeps_receiver_running(window):
    from types import SimpleNamespace

    notifications = []
    window.tray = SimpleNamespace(notify_hidden_once=lambda: notifications.append(True))
    try:
        window.show_page("quit")
        window.minimize_button.click()
        assert not window.isVisible()
        assert window.service.listening and notifications == [True]
    finally:
        window.tray = None


def test_sidebar_can_scroll_to_bottom_actions_in_small_windows(qtbot):
    from PySide6.QtGui import QAction
    from syslog_monitor.ui.navigation import NavigationRail

    rail = NavigationRail()
    qtbot.addWidget(rail)
    for name in ("logs", "export", "validation", "receive", "settings", "about", "quit"):
        rail.add_item(name, QAction(name, rail), page=name != "receive")
    rail.resize(rail.sizeHint().width(), 200)
    rail.show()
    qtbot.waitUntil(lambda: rail.verticalScrollBar().maximum() > 0)
    last = rail.buttons["quit"]
    rail.ensureWidgetVisible(last)
    qtbot.waitUntil(lambda: rail.viewport().rect().contains(last.mapTo(rail.viewport(), last.rect().center())))


def test_validation_continues_across_navigation_and_settings_apply(qtbot, window):
    window.show_page("validation")
    dialog = window._diagnostics_dialog
    dialog.host.setText("127.0.0.1")
    dialog.client.setText("127.0.0.1")
    dialog.ssh_enabled.setChecked(False)
    dialog.port.setMinimum(0)
    dialog.port.setValue(0)
    dialog.start_check()
    qtbot.waitUntil(lambda: "Listening" in dialog.status.text())
    worker = dialog.worker
    window.show_page("settings")
    assert worker.isRunning() and not worker.cancel.is_set()
    settings = window._settings_page
    settings.theme.setCurrentIndex(settings.theme.findData("dark"))
    test_port = window.service.bound_port
    settings.port.setValue(test_port)
    settings.accept()
    assert window.service.settings.theme == "dark"
    assert window.service.settings.port == test_port
    assert window.current_page == "settings" and settings.isVisible()
    settings.theme.setCurrentIndex(settings.theme.findData("system"))
    settings.accept()
    window.show_page("validation")
    assert window._diagnostics_dialog is dialog
    dialog.stop_check()
    qtbot.waitUntil(lambda: dialog.worker is None)


def test_export_page_keeps_options_and_refreshes_filter_context(window):
    window.show_page("export")
    dialog = window._export_dialog
    dialog.format.setCurrentIndex(dialog.format.findData("jsonl"))
    window.show_page("logs")
    window.filter_bar.add_rule(FilterRule(value="router"))
    window.show_page("export")
    assert dialog is window._export_dialog
    assert dialog.format.currentData() == "jsonl"
    assert dialog._filters == window.filter_bar.current_filter()
    dialog.reject()
    assert dialog.isVisible()


def test_time_controls_are_grouped_with_minimap(qtbot, window):
    section = window.minimap.parentWidget()
    assert window.range_combo.parentWidget() is section
    assert window.reset_zoom_button.parentWidget() is section
    assert window.minimap_range_label.parentWidget() is section
    assert window.legend.parentWidget() is section
    assert window.range_combo.geometry().bottom() < window.minimap.geometry().top()
    assert window.legend.geometry().bottom() < window.minimap.geometry().top()
    # Highlight rules form an independent compact list, like the filter rules.
    assert window.highlights._editors.isHidden()
    assert window.highlights.rule_rows[0].summary_button.isVisible()
    assert window.filter_section.geometry().right() < window.highlight_section.geometry().left()
    assert window.filters_scroll.parent() is window.filter_section.panel
    assert window.search_text.parent() is window.search_section
    assert window.rules_splitter.mapTo(window, window.rules_splitter.rect().bottomLeft()).y() < (
        section.mapTo(window, section.rect().topLeft()).y())
    assert window.splitter.width() >= window.rules_splitter.width()
    assert window.mode_label.parentWidget() is window.statusBar()
    assert window.rules_splitter.handleWidth() == 6
    # the long range label must not force a wide window (snapping to half screen)
    window.minimap_range_label.setText("Minimap: 2026-10-24 19:10:20 – 2026-10-25 19:10:26 (automatic)")
    assert section.minimumSizeHint().width() < (
        window.legend.minimumSizeHint().width() + window.minimap_range_label.sizeHint().width())
    assert not window.reset_zoom_button.isEnabled()

    now = time.time_ns() // 1_000_000
    window.zoom_to(now - 10_000, now)
    assert window.reset_zoom_button.isEnabled()
    qtbot.mouseClick(window.reset_zoom_button, Qt.LeftButton)
    assert window._zoom is None
    assert not window.reset_zoom_button.isEnabled()


def test_top_rules_scroll_without_shrinking_message_list(qtbot, window):
    def settle_rules_layout():
        # The panel height is updated by a timer before its parent layout is recalculated.
        qtbot.waitUntil(lambda: not window._rules_height_timer.isActive())
        qtbot.waitUntil(lambda: all(card.width_animation.state() == QAbstractAnimation.Stopped
                                   for card in window.tool_cards.values()))
        window.centralWidget().layout().activate()
        qtbot.wait(100)

    window.resize(1300, 750)
    qtbot.wait(20)
    settle_rules_layout()
    height = window.rules_splitter.height()
    table_height = window.table.height()
    for i in range(12):
        window.highlights.add_rule(HighlightRule(f"highlight {i}"))
        window.filter_bar.add_rule(FilterRule(value=f"filter {i}"))
    qtbot.waitUntil(lambda: window.highlights_scroll.verticalScrollBar().maximum() > 0
                    and window.filters_scroll.verticalScrollBar().maximum() > 0)
    settle_rules_layout()
    qtbot.waitUntil(lambda: window.rules_splitter.height() >= height)
    assert window.rules_splitter.height() >= height
    assert window.table.height() <= table_height
    row = window.highlights.rule_rows[0]
    window.highlights.edit_rule(row)
    assert window.highlights._editors.currentWidget() is row.editor


def test_rules_height_grows_to_three_rows_then_scrolls_and_shrinks(qtbot, window):
    window.resize(2600, 900)
    qtbot.waitUntil(lambda: not window._rules_height_timer.isActive())
    window.centralWidget().layout().activate()
    row_height = max(
        panel._flow_layout.itemAt(index).sizeHint().height()
        for panel in (window.filter_bar, window.highlights)
        for index in range(panel._flow_layout.count()))
    qtbot.waitUntil(lambda: window.highlights_scroll.height() <= row_height + 6)
    initial_height = window.highlights_scroll.height()
    assert initial_height <= row_height + 6
    for index in range(30):
        window.highlights.add_rule(HighlightRule(f"Highlight example {index}"))
    qtbot.waitUntil(lambda: window.highlights_scroll.height() > initial_height)
    qtbot.waitUntil(lambda: window.highlights_scroll.verticalScrollBar().maximum() > 0)
    capped_height = window.highlights_scroll.height()
    assert capped_height <= 3 * row_height + 6
    for index in range(10):
        window.highlights.add_rule(HighlightRule(f"Additional example {index}"))
    qtbot.wait(50)
    assert window.highlights_scroll.height() == capped_height
    for row in list(window.highlights.rule_rows[1:]):
        window.highlights.remove_rule(row)
    qtbot.waitUntil(lambda: window.highlights_scroll.height() <= initial_height)


@pytest.mark.parametrize("existing", [0, 12])
def test_new_rule_close_buttons_are_visible_in_main_window(qtbot, window, existing):
    window.resize(1300, 750)
    for panel, scroll in ((window.filter_bar, window.filters_scroll),
                          (window.highlights, window.highlights_scroll)):
        for index in range(existing):
            if panel is window.filter_bar:
                panel.add_rule(FilterRule(value=f"filter {index}"))
            else:
                panel.add_rule(HighlightRule(f"highlight {index}"))
        panel.add_rule_button.click()
        row = panel.rule_rows[-1]
        button = row.edit_button
        qtbot.waitUntil(lambda: button.isVisible() and not window._rules_height_timer.isActive())
        qtbot.waitUntil(lambda: all(card.panel.maximumHeight() in (0, 16777215)
                                   for card in window.tool_cards.values()))
        qtbot.wait(100)
        viewport = scroll.viewport()
        center = button.mapTo(viewport, button.rect().center())
        assert viewport.rect().contains(center)
        input_center = row.value.mapTo(viewport, row.value.rect().center())
        assert viewport.rect().contains(input_center), (
            scroll.verticalScrollBar().value(), scroll.verticalScrollBar().maximum(),
            row.editor.geometry(), panel.height(), viewport.height(), button.geometry())
        qtbot.mouseClick(button, Qt.LeftButton)
        assert panel._editors.isHidden()


def test_rule_editor_remains_visible_with_horizontal_scrollbar(qtbot, window):
    scroll = window.filters_scroll
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
    window.filter_bar.add_rule_button.click()
    row = window.filter_bar.rule_rows[-1]
    qtbot.waitUntil(lambda: not window._rules_height_timer.isActive())
    qtbot.waitUntil(lambda: scroll.viewport().rect().contains(
        QRect(row.value.mapTo(scroll.viewport(), QPoint()), row.value.size())))


def test_close_without_tray_quits_and_saves_state(qtbot, window, tmp_path):
    window.filter_bar.add_rule(FilterRule("text", "words", "persist me"))
    assert window.close()
    state = QSettings(str(tmp_path / "ui.ini"), QSettings.IniFormat)
    assert "persist me" in state.value("filters")


def test_disabling_filter_updates_table_and_saved_state(qtbot, window):
    send(window, "<134>Nov  6 00:00:00 client app: disk event")
    send(window, "<134>Nov  6 00:00:00 client app: network event")
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    row = window.filter_bar.add_rule(FilterRule(value="disk"))
    qtbot.waitUntil(lambda: window.model.rowCount() == 1, timeout=5000)
    row.enabled.click()
    qtbot.waitUntil(lambda: window.model.rowCount() == 2, timeout=5000)
    window._save_ui_state()
    row.enabled.click()
    qtbot.waitUntil(lambda: window.model.rowCount() == 1, timeout=5000)
    window._restore_ui_state()
    assert not window.filter_bar.rule_rows[0].enabled.isChecked()
    qtbot.waitUntil(lambda: window.model.rowCount() == 2, timeout=5000)


def test_highlight_counter_filters_updates_and_restores_without_losing_other_filters(qtbot, window):
    send(window, "<131>Nov  6 00:00:00 host app: disk 1",
         "<131>Nov  6 00:00:00 host other: disk 2",
         "<134>Nov  6 00:00:00 host app: network",
         "<134>Nov  6 00:00:00 host app: failure")
    qtbot.waitUntil(lambda: window.model.rowCount() == 4)
    window.highlights.restore_state([{"text": "disk", "whole_word": True}])
    window.filter_bar.add_rule(FilterRule("app", "equals", "app"))
    qtbot.waitUntil(lambda: window.model.rowCount() == 3 and window.legend_highlights.isVisible())
    qtbot.mouseClick(window.legend_highlights, Qt.LeftButton)
    qtbot.waitUntil(lambda: window.model.rowCount() == 1 and window.model.row_at(0).message == "disk 1")
    assert window.filter_bar.highlight_only.isChecked()
    assert window.panel_buttons["filter"].text() == "2"
    window._save_ui_state()
    window.legend_highlights.setFocus()
    qtbot.keyClick(window.legend_highlights, Qt.Key_Space)
    qtbot.waitUntil(lambda: window.model.rowCount() == 3)
    window._restore_ui_state()
    qtbot.waitUntil(lambda: window.model.rowCount() == 1 and window.model.row_at(0).message == "disk 1")
    assert window.filter_bar.highlight_only.isChecked()

    window.highlights.restore_state([{"text": "network"}])
    qtbot.waitUntil(lambda: window.model.rowCount() == 1 and window.model.row_at(0).message == "network")
    window.show_page("export")
    assert window._export_dialog._filters.highlights == window.highlights.rules()
    window.show_page("analysis")
    qtbot.waitUntil(lambda: window._analysis_page.report is not None and not window._analysis_page.busy)
    assert window._analysis_page.report.total == 1
    window.show_page("logs")
    window.highlights.restore_state([{"text": "network", "enabled": False}])
    qtbot.waitUntil(lambda: window.model.rowCount() == 0 and window.legend_highlights.isVisible())
    qtbot.mouseClick(window.legend_highlights, Qt.LeftButton)
    qtbot.waitUntil(lambda: window.model.rowCount() == 3)
    window.highlights.restore_state([{"text": "network"}])
    qtbot.waitUntil(window.legend_highlights.isVisible)
    qtbot.mouseClick(window.legend_highlights, Qt.LeftButton)
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    window.legend_buttons["all"].click()
    qtbot.waitUntil(lambda: window.model.rowCount() == 3)
    assert not window.filter_bar.highlight_only.isChecked()
    assert len(window.filter_bar.rule_rows) == 1
    qtbot.mouseClick(window.legend_highlights, Qt.LeftButton)
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    window.filter_bar.reset()
    qtbot.waitUntil(lambda: window.model.rowCount() == 4)
    assert window.filter_bar.current_filter().highlights is None


def test_hidden_filter_rules_still_apply_during_editing(qtbot, window):
    send(window, "<134>Nov  6 00:00:00 client app: disk event")
    send(window, "<134>Nov  6 00:00:00 client app: network event")
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    active = window.filter_bar.add_rule(FilterRule(value="disk"))
    edited = window.filter_bar.add_rule(FilterRule("app", "equals", "app"))
    qtbot.waitUntil(lambda: window.model.rowCount() == 1, timeout=5000)
    edited.summary_button.click()
    assert active.isHidden() and window.filter_bar.other_rules_label.text() == "1 other rule hidden"
    window.refresh_all()
    qtbot.waitUntil(lambda: window.model.rowCount() == 1, timeout=5000)
    edited.edit_button.click()
    assert not active.isHidden()
    assert window.model.rowCount() == 1


def test_table_row_spacing_scales_with_zoom(qtbot, window):
    assert not window.table.showGrid()
    assert window.table.verticalHeader().defaultSectionSize() == 26
    try:
        window.zoom_controller.set_zoom(1.5)
        assert window.table.verticalHeader().defaultSectionSize() == 39
    finally:
        window.zoom_controller.set_zoom(1.0)
    assert window.table.verticalHeader().defaultSectionSize() == 26


def test_table_columns_can_be_hidden_and_visibility_is_saved(qtbot, window):
    window._populate_column_menu()
    sender_action = next(action for action in window.column_menu.actions()
                         if action.text() == "Sender")
    assert sender_action.isChecked()
    sender_action.trigger()
    assert window.table.isColumnHidden(3)

    window._save_ui_state()
    window.table.setColumnHidden(3, False)
    assert not window.table.isColumnHidden(3)
    window._restore_ui_state()
    assert window.table.isColumnHidden(3)

    window._populate_column_menu()
    for action in window.column_menu.actions():
        if action.isChecked():
            action.trigger()
    assert sum(not window.table.isColumnHidden(index)
               for index in range(window.model.columnCount())) == 1


def test_optional_time_diff_is_saved_and_included_in_copy_when_visible(qtbot, window):
    import csv
    import io

    from syslog_monitor.ui.event_model import TIME_DIFF_COLUMN

    assert window.table.isColumnHidden(TIME_DIFF_COLUMN)
    send(window, "<134>Nov 25 00:00:00 host app: first",
         "<134>Nov 25 00:00:01 host app: second")
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    window.table.selectRow(0)
    window.copy_action.trigger()
    original = next(csv.reader(io.StringIO(QApplication.clipboard().text()), delimiter="\t"))
    assert len(original) == 7
    window._populate_column_menu()
    action = next(action for action in window.column_menu.actions() if action.text() == "TimeDiff")
    assert not action.isChecked() and "older loaded" in action.toolTip()
    action.trigger()
    assert not window.table.isColumnHidden(TIME_DIFF_COLUMN)
    window.copy_action.trigger()
    copied = next(csv.reader(io.StringIO(QApplication.clipboard().text()), delimiter="\t"))
    assert copied[1] == window.model.index(0, TIME_DIFF_COLUMN).data()
    assert copied[:1] + copied[2:] == original
    window._save_ui_state()
    window.table.setColumnHidden(TIME_DIFF_COLUMN, True)
    window._restore_ui_state()
    assert not window.table.isColumnHidden(TIME_DIFF_COLUMN)


def test_time_diff_preserves_legacy_column_visibility(qtbot, window):
    import json

    from PySide6.QtGui import QStandardItemModel
    from PySide6.QtWidgets import QTableView
    from syslog_monitor.ui.event_model import TIME_DIFF_COLUMN

    table = QTableView()
    qtbot.addWidget(table)
    table.setModel(QStandardItemModel(0, 7, table))
    table.horizontalHeader().moveSection(3, 0)
    window._ui_state.setValue("columns", table.horizontalHeader().saveState())
    legacy = [True, False, True, False, True, False, True]
    window._ui_state.setValue("visible_columns", json.dumps(legacy))
    window.table.setColumnHidden(TIME_DIFF_COLUMN, False)
    window._restore_ui_state()
    assert [not window.table.isColumnHidden(index) for index in range(8)] == legacy + [False]
    header = window.table.horizontalHeader()
    assert header.visualIndex(3) == 0
    assert header.visualIndex(TIME_DIFF_COLUMN) == header.visualIndex(0) + 1


def test_time_diff_format_menu_and_persistence(qtbot, window):
    from syslog_monitor.ui.event_model import TIME_DIFF_COLUMN

    assert window.model.time_diff_format == "duration"
    window._populate_column_menu()
    submenu = next(action.menu() for action in window.column_menu.actions()
                   if action.menu() and action.text() == "TimeDiff format")
    duration, milliseconds, compact = submenu.actions()
    assert duration.isChecked() and not milliseconds.isChecked() and not compact.isChecked()
    milliseconds.trigger()
    assert window.model.time_diff_format == "milliseconds"
    assert window._ui_state.value("time_diff_format") == "milliseconds"
    window._set_time_diff_format("duration")
    window._ui_state.setValue("time_diff_format", "milliseconds")
    window._restore_ui_state()
    assert window.model.time_diff_format == "milliseconds"
    assert window.table.isColumnHidden(TIME_DIFF_COLUMN)
    window._populate_column_menu()
    submenu = next(action.menu() for action in window.column_menu.actions()
                   if action.menu() and action.text() == "TimeDiff format")
    assert submenu.actions()[1].isChecked()
    submenu.actions()[0].trigger()
    assert window.model.time_diff_format == "duration"
    assert window._ui_state.value("time_diff_format") == "duration"
    submenu.actions()[2].trigger()
    assert window.model.time_diff_format == "compact"
    assert window._ui_state.value("time_diff_format") == "compact"
    window._set_time_diff_format("duration")
    window._ui_state.setValue("time_diff_format", "compact")
    window._restore_ui_state()
    assert window.model.time_diff_format == "compact"
    window._ui_state.setValue("time_diff_format", "invalid")
    window._restore_ui_state()
    assert window.model.time_diff_format == "duration"
    assert "Invalid TimeDiff format" in window.statusBar().currentMessage()


def test_zoomed_sidebar_does_not_cover_autoscroll_status(qtbot, window):
    window.resize(1400, 800)
    window.sidebar.set_expanded(True)
    qtbot.waitUntil(lambda: window.sidebar.width_animation.state() == QAbstractAnimation.Stopped)
    window.zoom_controller.set_zoom(1.6)
    QApplication.processEvents()
    qtbot.waitUntil(lambda: window.sidebar.width_animation.state() == QAbstractAnimation.Stopped)
    QApplication.processEvents()

    mode_pos = window.mode_label.mapTo(window, window.mode_label.rect().topLeft())
    assert mode_pos.x() < 24
    assert mode_pos.x() < window.sidebar.width() - 20
    assert window.statusBar().contentsMargins().left() < 16
    quit_button = window.sidebar.buttons["quit"]
    mode_rect = QRect(mode_pos, window.mode_label.size())
    local = QRect(quit_button.mapFrom(window, mode_rect.topLeft()), mode_rect.size())
    assert not quit_button.visibleRegion().intersects(local)
    window.zoom_controller.set_zoom(1.0)


def test_native_window_event_failure_is_logged(monkeypatch, caplog):
    from syslog_monitor.ui import window_chrome

    class BrokenMessage:
        @staticmethod
        def from_address(address):
            raise ValueError("invalid native message")

    monkeypatch.setattr(window_chrome.sys, "platform", "win32")
    monkeypatch.setattr(window_chrome.wintypes, "MSG", BrokenMessage)
    assert window_chrome.handle_native_event(None, b"windows_generic_MSG", 1) == (False, 0)
    assert "Could not handle native window event" in caplog.text
    assert "invalid native message" in caplog.text


def test_custom_title_bar_replaces_the_windows_caption(qtbot, window, monkeypatch):
    from syslog_monitor.ui.window_chrome import HTCAPTION, caption_hit

    assert window.windowFlags() & Qt.FramelessWindowHint
    bar = window.title_bar
    assert window.sidebar.mapTo(window, QPoint(0, 0)).y() <= 1
    assert bar.mapTo(window, QPoint(0, 0)).x() >= window.sidebar.width() - 2
    assert bar.minimize_button.x() < bar.close_button.x()
    assert bar.maximize_button.x() < bar.close_button.x()
    assert window._tools_inspector_button.parentWidget() is bar
    assert window._tools_inspector_button.x() < bar.minimize_button.x()
    assert not window.sidebar.mark.icon().isNull()
    assert window.sidebar.mark.mapTo(window, QPoint(0, 0)).x() < window.sidebar.width()
    assert window.tools_group.parentWidget() is bar
    assert window.filter_section.mapTo(bar, QPoint(0, 0)).x() >= 12
    for section in (window.filter_section, window.highlight_section, window.search_section):
        assert section.mapTo(bar, QPoint()).y() == bar.minimize_button.y() + 2
    assert window.title_bar.layout().contentsMargins().top() >= 2
    assert window.filter_section.mapTo(window, QPoint(0, 0)).y() >= 2
    assert window.filter_section.mapTo(window, QPoint(0, 0)).y() < bar.minimize_button.height()
    closed = []
    monkeypatch.setattr(window, "close", lambda: closed.append(True) or True)
    bar.close_button.click()
    assert closed == [True]
    assert caption_hit(window, bar.drag_gutter.mapTo(window, bar.drag_gutter.rect().center())) == HTCAPTION
    assert caption_hit(window, bar.close_button.mapTo(window, bar.close_button.rect().center())) is None
    bar.minimize_button.click()
    qtbot.waitUntil(window.isMinimized)
    window.show_and_raise()
    from syslog_monitor.ui.window_chrome import _maximized_inset

    window.showMaximized()
    qtbot.waitUntil(window.isMaximized)
    inset = _maximized_inset()
    margins = window.contentsMargins()
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (inset, inset, inset, inset)
    assert window.sidebar.mapTo(window, QPoint(0, 0)).x() >= inset
    assert window.statusBar().mapTo(window, QPoint(0, window.statusBar().height())).y() <= window.height() - inset
    window.showNormal()
    qtbot.waitUntil(lambda: not window.isMaximized())
    restored = window.contentsMargins()
    assert (restored.left(), restored.top(), restored.right(), restored.bottom()) == (0, 0, 0, 0)


def test_zoom_shortcuts_and_factor_are_saved(qtbot, window):
    assert window.zoom_controller.factor == 1.0
    window.zoom_in_action.trigger()
    assert window.zoom_controller.factor == 1.1
    assert window.zoom_label.isVisible()
    assert window.zoom_label.text() == "110%"
    assert not window.zoom_label.icon().isNull()
    assert "<br>" not in window.counter_label.text()
    assert "Live:" in window.counter_label.toolTip()
    window._save_ui_state()
    window.zoom_reset_action.trigger()
    assert window.zoom_controller.factor == 1.0
    assert not window.zoom_label.isVisible()
    window._ui_state.setValue("zoom", 1.1)
    window._restore_ui_state()
    assert window.zoom_controller.factor == 1.1
    assert window.zoom_label.isVisible() and window.zoom_label.text() == "110%"
    window.zoom_reset_action.trigger()
    assert window.zoom_controller.factor == 1.0


def test_about_navigation_opens_embedded_page(qtbot, window, monkeypatch):
    from syslog_monitor.ui.about_dialog import AboutDialog

    opened = []
    monkeypatch.setattr(AboutDialog, "exec", lambda self: opened.append(self))

    window.about_action.trigger()

    assert not opened
    assert window.current_page == "about"
    dialog = window._pages["about"].findChild(AboutDialog)
    assert dialog.isVisible()
    qtbot.keyClick(dialog, Qt.Key_Escape)
    assert dialog.isVisible()


def test_import_page_adds_messages_from_a_file(qtbot, window, tmp_path):
    source = tmp_path / "messages.log"
    source.write_text("<34>Oct 11 22:14:15 mymachine su: imported line\n", encoding="utf-8")
    window.show_page("import")
    dialog = window._import_dialog
    assert not dialog.import_button.isEnabled()
    dialog.choose_file(str(source))
    assert dialog.format.currentData() == "lines"
    assert dialog.preview.rowCount() == 1 and dialog.preview.item(0, 1).text() == "mymachine"
    assert dialog.preview.item(0, 6).text() == "imported line"
    dialog.format.setCurrentIndex(dialog.format.findData("jsonl"))
    assert dialog.preview.rowCount() == 0 and not dialog.import_button.isEnabled()
    dialog.format.setCurrentIndex(dialog.format.findData("lines"))
    dialog.start_import()
    qtbot.waitUntil(lambda: dialog.worker is None, timeout=10_000)
    assert "1" in dialog.status.text() and "messages.log" in dialog.status.text()


def test_quick_filter_buttons_and_context_action(window, qtbot):
    bar = window.filter_bar
    with qtbot.waitSignal(bar.changed):
        bar.set_quick("source_ip", {"10.1.1.1"})
    assert bar.current_filter().quick == (("source_ip", ("10.1.1.1",)),)
    assert "10.1.1.1" in bar.quick_buttons["source_ip"].text()
    state = bar.state()
    bar.reset()
    assert bar.current_filter().quick == ()
    bar.restore_state(state)
    assert bar.quick_buttons["source_ip"].selected() == {"10.1.1.1"}
    bar.set_quick_values("hostname", [("a", 3), ("", 1)])
    texts = [a.text() for a in bar.quick_buttons["hostname"].menu().actions() if a.isCheckable()]
    assert len(texts) == 2


def test_quick_rows_filter_counts_and_hide_without_clearing(qtbot, window, store):
    from conftest import make_event

    events = [
        make_event(0, source_ip="192.0.2.1", facility=1, app_name="sshd", message="first"),
        make_event(1, source_ip="192.0.2.2", facility=2, app_name="sshd", message="second"),
        make_event(2, source_ip="192.0.2.3", facility=None, app_name="cron", message="third"),
    ]
    events[0].procid, events[1].procid = "100", "200"
    store.insert(events)
    window._source_changed(store.path, "archive")
    facility = window.quick_rows["facility"]
    assert window.quick_row_actions["severity"].isChecked()
    assert window.quick_row_actions["facility"].isChecked()
    assert not window.quick_row_actions["source_ip"].isChecked()
    assert not window.quick_row_actions["app_name"].isChecked()
    window.quick_row_actions["source_ip"].setChecked(True)
    window.quick_row_actions["app_name"].setChecked(True)
    sender, app = window.quick_rows["source_ip"], window.quick_rows["app_name"]
    qtbot.waitUntil(lambda: set(facility.buttons) == {"1", "2", ""}
                    and set(sender.buttons) == {"192.0.2.1", "192.0.2.2", "192.0.2.3"}
                    and set(app.buttons) == {"sshd", "cron"}, timeout=10000)
    assert app.buttons["sshd"].text().endswith(" 2")
    qtbot.mouseClick(facility.buttons["1"], Qt.LeftButton)
    assert facility.buttons["1"].font().bold()
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    qtbot.waitUntil(lambda: "2" in facility.buttons and facility.buttons["1"].font().bold())
    qtbot.mouseClick(facility.buttons["2"], Qt.LeftButton, Qt.ControlModifier)
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    assert window.list_filter().facilities == frozenset({1, 2})
    assert window.filter_bar.facility.currentText() == "Facilities: 2 selected"
    state = window.filter_bar.state()
    window.filter_bar.reset()
    window.filter_bar.restore_state(state)
    assert window.list_filter().facilities == frozenset({1, 2})
    facility.all_button.click()
    qtbot.waitUntil(lambda: window.model.rowCount() == 3)
    qtbot.waitUntil(lambda: "" in facility.buttons)
    qtbot.mouseClick(facility.buttons[""], Qt.LeftButton)
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    assert window.list_filter().facilities == frozenset({None})
    assert window.filter_bar.facility.currentText() == "Facility: unknown"
    window.filter_bar.facility.setCurrentIndex(window.filter_bar.facility.findData(2))
    qtbot.waitUntil(lambda: window.model.rowCount() == 1 and window.list_filter().facility == 2)
    assert window.filter_bar.facility.count() == 25
    facility.all_button.click()
    qtbot.waitUntil(lambda: window.model.rowCount() == 3)
    qtbot.waitUntil(lambda: "192.0.2.1" in sender.buttons and "sshd" in app.buttons)
    qtbot.mouseClick(sender.buttons["192.0.2.1"], Qt.LeftButton)
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    window.quick_row_actions["source_ip"].setChecked(False)
    assert sender.isHidden()
    assert window.filter_bar.quick_buttons["source_ip"].selected() == {"192.0.2.1"}
    window.quick_row_actions["source_ip"].setChecked(True)
    sender.all_button.click()
    qtbot.waitUntil(lambda: window.model.rowCount() == 3)
    qtbot.waitUntil(lambda: "sshd" in app.buttons)
    qtbot.mouseClick(app.buttons["sshd"], Qt.LeftButton)
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    assert window.filter_bar.quick_buttons["app_name"].selected() == {"sshd"}


def test_quick_row_limit_keeps_selected_values_accessible(qtbot, window, store):
    from conftest import make_event

    store.insert([make_event(i, app_name=f"app-{i:03}") for i in range(301)]
                 + [make_event(400, app_name="z-selected")])
    window._source_changed(store.path, "archive")
    window.filter_bar.set_quick("app_name", {"z-selected"})
    window.quick_row_actions["app_name"].setChecked(True)
    app = window.quick_rows["app_name"]
    qtbot.waitUntil(lambda: app.more_label.isVisible() and "z-selected" in app.buttons, timeout=10000)
    assert len(app.buttons) == 301
    assert app.buttons["z-selected"].font().bold()
    scrollbar = app.scroll.horizontalScrollBar()
    qtbot.waitUntil(lambda: scrollbar.maximum() > 0)
    scrollbar.setValue(scrollbar.maximum())
    assert scrollbar.value() == scrollbar.maximum()
    qtbot.mouseClick(app.buttons["z-selected"], Qt.LeftButton)
    qtbot.waitUntil(lambda: window.list_filter().quick == ())


def test_quick_row_visibility_persists_in_layout_settings(qtbot, window):
    actions = window.quick_row_actions
    actions["severity"].setChecked(False)
    actions["facility"].setChecked(False)
    actions["source_ip"].setChecked(True)
    actions["app_name"].setChecked(True)
    assert all(button.isHidden() for button in window.legend_buttons.values())
    assert window.quick_rows["facility"].isHidden()
    assert not window.quick_rows["source_ip"].isHidden()
    window._save_ui_state()
    for action in actions.values():
        action.setChecked(not action.isChecked())
    window._restore_ui_state()
    assert [actions[key].isChecked() for key in ("severity", "facility", "source_ip", "app_name")] == [
        False, False, True, True]


def test_source_selector_switches_between_live_data_and_archive(qtbot, window):
    from syslog_monitor.archive import Archive
    from syslog_monitor.storage import EVENT_COLUMNS
    from syslog_monitor.ui.main_window import RANGE_PRESETS

    archive = Archive(window.service.data_dir, EVENT_COLUMNS)
    old = int(time.time() * 1000) - 90 * 86_400_000
    archive.append([(old + i, "192.0.2.9", 514, 1, 6, "rfc3164", "", None, None, "oldhost", "app",
                     None, None, None, f"archived message {i}", b"raw") for i in range(3)], 2**30)
    archive.finish()
    send(window, "<134>Nov  6 00:00:00 client app: live message")
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    selector = window.source_selector
    selector.refresh()
    assert selector.count() == 2

    selector.activated.emit(1)
    qtbot.waitUntil(lambda: window.model.rowCount() == 3, timeout=10_000)
    assert window.range_combo.currentIndex() == len(RANGE_PRESETS) - 1
    assert "Archive" in window.mode_label.text()
    assert window.model.row_at(0).message.startswith("archived message")
    import sqlite3
    fts = sqlite3.connect(window._db_path)
    assert fts.execute("SELECT count(*) FROM events_fts WHERE events_fts MATCH 'archived'").fetchone()[0] == 3
    fts.close()

    selector.activated.emit(0)
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    qtbot.wait(300)  # live ticks must not add the row again
    assert window.model.rowCount() == 1
    assert window.model.row_at(0).message.endswith("live message")
    assert "Archive" not in window.mode_label.text()


def test_source_selector_is_only_as_wide_as_the_selected_entry(qtbot, window):
    from syslog_monitor.archive import Archive
    from syslog_monitor.storage import EVENT_COLUMNS

    selector = window.source_selector
    live_width = selector.sizeHint().width()
    archive = Archive(window.service.data_dir, EVENT_COLUMNS)
    old = int(time.time() * 1000) - 90 * 86_400_000
    archive.append([(old, "192.0.2.9", 514, 1, 6, "rfc3164", "", None, None, "h", "app", None, None,
                     None, "archived", b"raw")], 2**30)
    archive.finish()
    selector.refresh()
    assert selector.count() == 2
    assert selector.sizeHint().width() == live_width
    assert selector.view().minimumWidth() > live_width  # the popup shows full archive labels


def test_idle_histogram_refresh_waits_for_new_data(qtbot, window, monkeypatch):
    qtbot.wait(500)
    calls = []
    original = window._request_histogram
    monkeypatch.setattr(window, "_request_histogram", lambda: (calls.append(1), original()))
    qtbot.wait(800)
    assert calls == []
    send(window, "<14>Jan  1 00:00:00 host app: idle refresh")
    qtbot.waitUntil(lambda: bool(calls), timeout=3000)

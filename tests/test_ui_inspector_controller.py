"""GUI integration tests: inspector controller."""

from PySide6.QtCore import Qt
from syslog_monitor.query import FilterRule, QueryRunner
from ui_test_helpers import send


def test_selected_message_statistics_split_exact_and_numeric_family(qtbot, window):
    send(window, "<14>temperature=24.3", "<14>temperature=24.3", "<14>temperature=99.5",
         "<14>unrelated")
    qtbot.waitUntil(lambda: window.model.rowCount() == 4)
    window.set_live(False)
    window.table.setCurrentIndex(window.model.index(1, 0))
    qtbot.waitUntil(lambda: "Pattern (regex) · 3" in window.inspector.statistics_text())
    text = window.inspector.statistics_text()
    assert "Identical text · 1" in text and "Occurrences: 1" in text
    assert "/h" in text and "Standard deviation:" in window.inspector.summary.toolTip()
    window.inspector.mode_buttons["pattern"].click()
    assert window.inspector.regex.text() == r"^temperature=-?\d+(?:\.\d+)?$"
    assert sum(window.inspector.graph.series) == 3
    window._save_ui_state()
    assert window._ui_state.value("statistics_mode") == "pattern"
    window.inspector.regex.setText(r"^temperature=24")
    window.inspector.regex.returnPressed.emit()
    qtbot.waitUntil(lambda: "Custom regex · 2" in window.inspector.statistics_text())
    assert "Identical text · 1" in window.inspector.statistics_text()
    window.inspector.reset_regex.click()
    qtbot.waitUntil(lambda: "Pattern (regex) · 3" in window.inspector.statistics_text())
    assert "temperature=99.5" in window.details.toPlainText()
    assert window.splitter.orientation() == Qt.Vertical
    assert window.splitter.widget(0) is window.table
    assert window.splitter.widget(1) is window.inspector
    assert "temperature=99.5" in window.details.toPlainText()
    assert not window.inspector.raw.isVisible()
    window.inspector.toggle.click()
    assert window.inspector.raw.isVisible()
    window.inspector_action.setChecked(False)
    assert not window.inspector.isVisible()
    window.inspector_action.setChecked(True)
    window.table.setCurrentIndex(window.model.index(0, 0))
    qtbot.waitUntil(lambda: "^unrelated$" in window.inspector.statistics_text())
    assert "temperature=" not in window.inspector.statistics_text()
    window.filter_bar.add_rule(FilterRule(value="does not exist"))
    qtbot.waitUntil(lambda: window.model.rowCount() == 0)
    assert not window.inspector.statistics_text()


def test_statistics_errors_are_visible(qtbot, window, monkeypatch):
    def fail(*args):
        raise RuntimeError("statistics test failure")

    monkeypatch.setattr(QueryRunner, "message_statistics", fail)
    send(window, "<14>sample")
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    window.table.setCurrentIndex(window.model.index(0, 0))
    qtbot.waitUntil(lambda: "Statistics failed: statistics test failure" in window.inspector.statistics_text())


def test_inspector_visibility_and_bottom_layout_restore(window):
    window.inspector_action.setChecked(False)
    window._save_ui_state()
    assert window._ui_state.value("inspector_visible") is False
    window.inspector_action.setChecked(True)
    window._restore_ui_state()
    assert not window.inspector_action.isChecked()
    assert window.inspector.isHidden()
    assert window.splitter.orientation() == Qt.Vertical


def test_message_context_menu_opens_inspector_for_clicked_row(qtbot, window):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    send(window, "<14>first context message", "<14>second context message")
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    window.inspector_action.setChecked(False)
    target = window.model.index(1, 6)
    expected = window.model.row_at(1).message
    opened = []

    def choose_inspector():
        menu = QApplication.activePopupWidget()
        opened.append(window.show_inspector_action in menu.actions())
        window.show_inspector_action.trigger()
        menu.close()

    QTimer.singleShot(100, choose_inspector)
    window.table.customContextMenuRequested.emit(window.table.visualRect(target).center())
    assert opened == [True]
    assert window.inspector_action.isChecked() and window.inspector.isVisible()
    qtbot.waitUntil(lambda: expected in window.details.toPlainText())


def test_inspector_layout_menu_and_restore(qtbot, window):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QBoxLayout

    window.resize(1400, 850)
    qtbot.waitUntil(lambda: window.width() >= 1400)
    button = window._tools_inspector_button
    assert not button.icon().isNull() and button.accessibleName() and button.toolTip()
    assert button.parentWidget() is window.title_bar
    assert button.iconSize().width() == window.title_bar.close_button.iconSize().width()
    assert button.iconSize().width() >= 18
    before = button.iconSize().width()
    assert before >= 16
    window.zoom_controller.set_zoom(1.5)
    qtbot.waitUntil(lambda: button.iconSize().width() > before)
    window.zoom_controller.set_zoom(1.0)
    opened = []
    button.menu().aboutToShow.connect(lambda: opened.append(True))
    QTimer.singleShot(100, button.menu().close)
    qtbot.mouseClick(button, Qt.LeftButton)
    assert opened and window.inspector_position_actions["bottom"].isChecked()
    assert window.minimap_action.isChecked()
    window.minimap_action.trigger()
    assert window.minimap.isHidden() and window.minimap_range_label.isHidden()
    assert window.range_combo.isVisible() and window.source_selector.isVisible()
    window._save_ui_state()
    window.minimap_action.trigger()
    assert not window.minimap.isHidden()
    window._restore_ui_state()
    assert not window.minimap_action.isChecked() and window.minimap.isHidden()
    window.minimap_action.trigger()

    send(window, "<14>layout test")
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    window.table.selectRow(0)
    qtbot.waitUntil(lambda: "layout test" in window.details.toPlainText())
    window.splitter.setSizes([450, 200])
    window.inspector_position_actions["right"].trigger()
    assert window.splitter.orientation() == Qt.Horizontal
    assert window.inspector.layout().direction() == QBoxLayout.TopToBottom
    qtbot.waitUntil(lambda: window.inspector.width() < window.table.width())
    assert window.inspector.modes_layout.direction() == QBoxLayout.TopToBottom
    assert window.inspector_position_actions["right"].isChecked()
    assert "layout test" in window.details.toPlainText()
    assert window._ui_state.value("inspector_position") == "right"
    window.splitter.setSizes([700, 400])
    window._save_ui_state()
    right_state = window._ui_state.value("right_inspector_splitter")
    bottom_state = window._ui_state.value("bottom_inspector_splitter")
    assert right_state and bottom_state

    window.inspector_action.trigger()
    assert window.inspector.isHidden()
    window.inspector_position_actions["bottom"].trigger()
    assert window.inspector.isHidden()
    assert window.splitter.orientation() == Qt.Vertical
    assert window.inspector.layout().direction() == QBoxLayout.LeftToRight
    window.inspector_action.trigger()
    assert not window.inspector.isHidden()
    window._ui_state.setValue("inspector_position", "right")
    window._restore_ui_state()
    assert window.splitter.orientation() == Qt.Horizontal
    assert window.inspector.layout().direction() == QBoxLayout.TopToBottom
    assert window._inspector_splitters["right"] == right_state
    assert window._inspector_splitters["bottom"] == bottom_state


def test_inspector_layout_restores_in_new_window(qtbot, window, tmp_path):
    from PySide6.QtCore import QSettings
    from syslog_monitor.ui.main_window import MainWindow
    from ui_test_helpers import FAST, isolated_firewall_checker

    window._set_inspector_position("right")
    window.inspector_action.setChecked(False)
    window._save_ui_state()
    restored = MainWindow(window.service, settings_path=tmp_path / "settings.json",
                          ui_state=QSettings(str(tmp_path / "ui.ini"), QSettings.IniFormat),
                          tray_enabled=False, timings=FAST, firewall_checker=isolated_firewall_checker)
    qtbot.addWidget(restored)
    restored.show()
    try:
        assert restored.splitter.orientation() == Qt.Horizontal
        assert restored.inspector.isHidden()
        restored.inspector_action.setChecked(True)
        assert restored.inspector.isVisible()
        assert restored.inspector_position_actions["right"].isChecked()
    finally:
        restored.shutdown()


def test_statistics_refresh_for_paused_view_without_reloading_rows(qtbot, window):
    send(window, "<14>value 1")
    qtbot.waitUntil(lambda: window.model.rowCount() == 1)
    window.set_live(False)
    window.table.setCurrentIndex(window.model.index(0, 0))
    qtbot.waitUntil(lambda: "Occurrences: 1" in window.inspector.statistics_text())
    send(window, "<14>value 2")
    qtbot.waitUntil(lambda: window.service.snapshot().persisted == 2)
    window.inspector_controller.timer.start(0)
    qtbot.waitUntil(lambda: "Pattern (regex) · 2" in window.inspector.statistics_text())
    assert window.model.rowCount() == 1
    assert "value 1" in window.details.toPlainText()


def test_slow_statistics_do_not_block_details_or_publish_stale_selection(qtbot, window, monkeypatch):
    from threading import Event

    started, release = Event(), Event()
    original = QueryRunner.message_statistics

    def delayed(runner, filters, row, now, regex=None, *args, **kwargs):
        if row.message == "old selection":
            started.set()
            if not release.wait(5):
                raise TimeoutError("Test did not release statistics worker")
        return original(runner, filters, row, now, regex, *args, **kwargs)

    monkeypatch.setattr(QueryRunner, "message_statistics", delayed)
    send(window, "<14>old selection", "<14>new selection")
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    window.set_live(False)
    try:
        window.table.setCurrentIndex(window.model.index(1, 0))
        qtbot.waitUntil(started.is_set)
        qtbot.waitUntil(lambda: "old selection" in window.details.toPlainText())
        window.table.setCurrentIndex(window.model.index(0, 0))
        qtbot.waitUntil(lambda: "new selection" in window.details.toPlainText())
        window.inspector.set_mode("pattern")
        release.set()
        qtbot.waitUntil(lambda: "^new selection$" in window.inspector.statistics_text())
        assert "old selection" not in window.inspector.statistics_text()
    finally:
        release.set()

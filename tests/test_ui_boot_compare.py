import sqlite3
import threading

import pytest
from PySide6.QtCore import QPoint, QTimer, Qt
from PySide6.QtGui import QBrush, QContextMenuEvent
from PySide6.QtWidgets import QApplication, QMenu, QWidget
from conftest import make_event

from syslog_monitor.i18n import language, set_language, tr
from syslog_monitor.query import EventRow
from syslog_monitor.ui.boot_compare_dialog import (
    BootCompareDialog, Choice, CompareMessage, CompareRequest, ComparisonResult, ComparisonRow,
    DatabaseBootCompareService,
)


class FakeService:
    def __init__(self):
        self.devices = [Choice("a", "Device A"), Choice("b", "Device B")]
        self.boots = {
            "a": [Choice(10, "A: first boot"), Choice(20, "A: second boot")],
            "b": [Choice(30, "B: first boot")],
        }
        self.requests = []
        self.threads = []
        self.failure = None
        self.result = ComparisonResult((
            ComparisonRow(CompareMessage("pid 123 ready\nfull original", 1234, "pid # ready"),
                          CompareMessage("pid 456 ready", 1299, "pid # ready")),
            ComparisonRow(CompareMessage("pid 789 ready", 2000, "pid # ready"), None),
            ComparisonRow(None, CompareMessage("right only", 3099)),
            ComparisonRow(CompareMessage("<b>left only</b>", -1), None),
        ))

    def list_devices(self):
        self.threads.append(threading.get_ident())
        if self.failure == "devices":
            raise RuntimeError("<b>device query failed</b>")
        return self.devices

    def list_boots(self, device):
        self.threads.append(threading.get_ident())
        if self.failure == "boots":
            raise RuntimeError("boot query failed")
        return self.boots[device]

    def compare(self, request):
        self.threads.append(threading.get_ident())
        self.requests.append(request)
        if self.failure == "compare":
            raise RuntimeError("comparison failed")
        return self.result


@pytest.fixture
def dialog(qtbot):
    previous_language = language()
    set_language("en")
    service = FakeService()
    instance = BootCompareDialog(service)
    qtbot.addWidget(instance)
    instance.show()
    qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
    yield instance, service
    instance.reject()
    set_language(previous_language)


def test_selects_independent_devices_boots_and_passes_options(qtbot, dialog):
    instance, service = dialog
    assert instance.left_boot.currentData().key == 10
    assert instance.right_boot.currentData().key == 20
    assert instance.ignore_numbers.isChecked()
    assert instance.tolerate_order.isChecked()
    assert instance.reorder_seconds.value() == 3 and instance.reorder_seconds.isEnabled()
    instance.right_device.setCurrentIndex(1)
    qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
    assert instance.left_boot.currentData().key == 10
    assert instance.right_boot.currentText() == "B: first boot"
    instance.duration.setValue(90)
    instance.ignore_numbers.setChecked(True)
    instance.tolerate_order.setChecked(True)
    instance.reorder_seconds.setValue(5)
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert service.requests == [CompareRequest("a", 10, "b", 30, 90, True, 5)]
    assert all(thread != threading.get_ident() for thread in service.threads)


def test_options_are_compact_and_wrap(qtbot, dialog):
    instance, _ = dialog
    instance.resize(1200, 900)
    qtbot.waitUntil(lambda: instance.width() == 1200)
    widgets = (instance.duration, instance.ignore_numbers, instance.tolerate_order,
               instance.reorder_seconds, instance.reload_button, instance.compare_button)
    assert all(widget.isVisible() for widget in widgets)
    centers = [widget.mapTo(instance, widget.rect().center()).y() for widget in widgets]
    assert max(centers) - min(centers) < 70


def test_originals_relative_times_frequencies_and_invalidation(qtbot, dialog):
    instance, service = dialog
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert service.requests[0].duration_seconds == 0
    assert instance.left_table.model().rows == [
        ("Match (normalized)", "+1.234 s", "pid 123 ready\nfull original"),
        ("Only left", "+2.000 s", "pid 789 ready"),
        ("Missing", "", "—"),
        ("Only left", "−0.001 s", "<b>left only</b>"),
    ]
    assert instance.right_table.model().rows == [
        ("Match (normalized)", "+1.299 s", "pid 456 ready"),
        ("Missing", "", "—"),
        ("Only right", "+3.099 s", "right only"),
        ("Missing", "", "—"),
    ]
    left_model, right_model = instance.left_table.model(), instance.right_table.model()
    yellow = left_model.data(left_model.index(0, 0), Qt.BackgroundRole)
    red = left_model.data(left_model.index(1, 0), Qt.BackgroundRole)
    missing = right_model.data(right_model.index(1, 0), Qt.BackgroundRole)
    assert yellow != red
    assert isinstance(missing, QBrush) and missing.style() == Qt.BDiagPattern
    assert red == right_model.data(right_model.index(2, 0), Qt.BackgroundRole)
    assert isinstance(left_model.data(left_model.index(2, 0), Qt.BackgroundRole), QBrush)
    assert ("pid 123 ready\nfull original", 2, 1, 1) in instance.frequency_table.model().rows
    assert "Common: 1 · Only left: 2 · Only right: 1" == instance.status.text()
    instance.left_table.setCurrentIndex(left_model.index(0, 0))
    assert "pid 123 ready\nfull original" in instance.details.toPlainText()
    assert "pid 456 ready" in instance.details.toPlainText()
    assert instance.right_table.currentIndex().row() == 0
    instance.right_table.setCurrentIndex(right_model.index(1, 0))
    assert "pid 789 ready" in instance.details.toPlainText()
    assert "(missing)" in instance.details.toPlainText()
    assert instance.left_table.currentIndex().row() == 1
    instance.duration.setValue(1)
    assert instance.result is None
    assert instance.left_table.model().rowCount() == 0
    assert instance.right_table.model().rowCount() == 0
    assert instance.frequency_table.model().rowCount() == 0
    assert instance.details.toPlainText() == ""


@pytest.mark.parametrize("failure", ["devices", "boots", "compare"])
def test_service_errors_visible_and_retryable(qtbot, dialog, failure):
    instance, service = dialog
    service.failure = failure
    if failure == "compare":
        instance.compare()
    else:
        instance.reload()
    qtbot.waitUntil(lambda: instance.status.text().startswith("Error:"))
    assert instance.result is None
    assert instance.busy_indicator.isHidden()
    assert instance.reload_button.isEnabled()
    if failure != "compare":
        assert not instance.compare_button.isEnabled()
    service.failure = None
    instance.reload()
    qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)


def test_empty_devices_and_independent_empty_boots(qtbot, dialog):
    instance, service = dialog
    service.boots["b"] = []
    instance.right_device.setCurrentIndex(1)
    qtbot.waitUntil(lambda: instance._job is None)
    assert instance.left_boot.count() == 2
    assert instance.right_boot.count() == 0
    assert not instance.compare_button.isEnabled()
    assert "No boots available" in instance.status.text()
    service.devices = []
    instance.reload()
    qtbot.waitUntil(lambda: instance._job is None)
    assert instance.left_device.count() == instance.right_device.count() == 0
    assert not instance.compare_button.isEnabled()
    assert instance.status.text() == "No devices available."


def test_empty_comparison_is_a_valid_result(qtbot, dialog):
    instance, service = dialog
    service.result = ComparisonResult()
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert service.requests[0].ignore_numbers is True
    assert service.requests[0].reorder_seconds == 3
    assert instance.status.text() == "Common: 0 · Only left: 0 · Only right: 0"
    assert instance.compare_button.isEnabled()


def test_choice_loading_indicator_covers_initial_device_and_boot_queries(qtbot):
    service = FakeService()
    devices_entered, devices_release = threading.Event(), threading.Event()
    boots_entered, boots_release = threading.Event(), threading.Event()
    list_devices, list_boots = service.list_devices, service.list_boots

    def slow_devices():
        devices_entered.set()
        if not devices_release.wait(10):
            raise RuntimeError("test release timeout")
        return list_devices()

    def slow_boots(device):
        boots_entered.set()
        if not boots_release.wait(10):
            raise RuntimeError("test release timeout")
        return list_boots(device)

    service.list_devices, service.list_boots = slow_devices, slow_boots
    instance = BootCompareDialog(service)
    qtbot.addWidget(instance)
    instance.show()
    try:
        qtbot.waitUntil(devices_entered.is_set)
        assert instance.choices_loading.isVisible()
        assert instance.choices_indicator.minimum() == instance.choices_indicator.maximum() == 0
        assert instance.choices_loading.mapTo(instance, QPoint()).y() < instance.left_device.mapTo(
            instance, QPoint()).y()
        devices_release.set()
        qtbot.waitUntil(boots_entered.is_set)
        assert instance.choices_loading.isVisible()
        assert not instance.compare_button.isEnabled()
    finally:
        devices_release.set()
        boots_release.set()
    qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
    assert instance.choices_loading.isHidden()
    instance.shutdown(wait=True)


def test_choice_loading_indicator_on_device_change_and_error(qtbot, dialog):
    instance, service = dialog
    entered, release = threading.Event(), threading.Event()

    def slow_boots(device):
        entered.set()
        if not release.wait(10):
            raise RuntimeError("test release timeout")
        raise RuntimeError("boot query failed")

    service.list_boots = slow_boots
    try:
        instance.right_device.setCurrentIndex(1)
        qtbot.waitUntil(entered.is_set)
        assert instance.choices_loading.isVisible()
        assert not instance.right_boot.isEnabled()
    finally:
        release.set()
    qtbot.waitUntil(lambda: instance.status.text().startswith("Error:"))
    assert instance.choices_loading.isHidden()
    assert instance.reload_button.isEnabled()


def test_slow_comparison_keeps_gui_responsive_and_close_discards_result(qtbot, dialog):
    instance, service = dialog
    entered = threading.Event()
    release = threading.Event()
    finished = threading.Event()

    def slow_compare(request):
        entered.set()
        try:
            if not release.wait(5):
                raise RuntimeError("test release timeout")
            return service.result
        finally:
            finished.set()

    service.compare = slow_compare
    ticked = []
    timer = QTimer(instance)
    timer.timeout.connect(lambda: ticked.append(True))
    timer.start(10)
    try:
        instance.compare()
        qtbot.waitUntil(entered.is_set)
        assert not instance.compare_button.isEnabled()
        assert not instance.left_device.isEnabled()
        assert instance.busy_indicator.isVisible()
        assert instance.choices_loading.isHidden()
        assert instance.busy_indicator.minimum() == instance.busy_indicator.maximum() == 0
        qtbot.waitUntil(lambda: bool(ticked))
        instance.reject()
        assert not instance.isVisible()
        assert instance.busy_indicator.isHidden()
        assert not finished.is_set()
    finally:
        release.set()
    qtbot.waitUntil(lambda: instance._job is None)
    assert instance.result is None


def test_busy_indicator_stops_after_success(qtbot, dialog):
    instance, service = dialog
    entered, release = threading.Event(), threading.Event()

    def slow_compare(request):
        entered.set()
        if not release.wait(5):
            raise RuntimeError("test release timeout")
        return service.result

    service.compare = slow_compare
    try:
        instance.compare()
        qtbot.waitUntil(entered.is_set)
        assert instance.busy_indicator.isVisible()
    finally:
        release.set()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert instance.busy_indicator.isHidden()


def test_embedded_page_refreshes_changed_source_and_shutdown_is_idempotent(qtbot):
    parent = QWidget()
    qtbot.addWidget(parent)
    service = FakeService()
    instance = BootCompareDialog(service, parent, embedded=True)
    qtbot.addWidget(instance)
    parent.show()
    instance.show()
    qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
    assert not instance.isWindow()
    assert instance.notice.isVisible()
    assert "retention" in instance.notice.text()
    assert "in progress" in instance.notice.text()
    replacement = FakeService()
    replacement.boots["a"].append(Choice(40, "A: new boot"))
    instance.refresh(replacement)
    qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
    assert instance.left_boot.count() == 3
    assert instance.service is replacement
    instance.shutdown()
    instance.shutdown()
    instance.refresh()
    instance.compare()
    assert instance._job is None
    assert not instance.reload_button.isEnabled()
    assert not instance.compare_button.isEnabled()


def test_refresh_during_comparison_discards_old_result_and_reloads(qtbot, dialog):
    instance, service = dialog
    release = threading.Event()
    entered = threading.Event()

    def slow_compare(request):
        entered.set()
        if not release.wait(5):
            raise RuntimeError("test release timeout")
        return service.result

    service.compare = slow_compare
    replacement = FakeService()
    replacement.boots["a"] = [Choice(99, "Changed marker")]
    try:
        instance.compare()
        qtbot.waitUntil(entered.is_set)
        instance.refresh(replacement)
        assert instance.result is None
        assert not instance.compare_button.isEnabled()
        assert instance.choices_loading.isVisible()
    finally:
        release.set()
    qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
    assert instance.left_boot.currentData().key == 99
    assert instance.right_boot.currentData().key == 99
    assert instance.result is None
    assert instance.left_table.model().rowCount() == 0
    assert instance.choices_loading.isHidden()


def test_selected_positions_supersede_inflight_comparison(qtbot, dialog):
    instance, service = dialog
    entered, release = threading.Event(), threading.Event()
    expected = ComparisonResult((ComparisonRow(CompareMessage("new left", 0), None),))
    requests = []

    def compare(request):
        requests.append(request)
        if request.left_cursor is None:
            entered.set()
            if not release.wait(10):
                raise RuntimeError("test release timeout")
            return service.result
        return expected

    service.compare = compare
    left = EventRow(10, 100, "a", 1, 6, "host", "app", None, "arbitrary left", "")
    right = EventRow(20, 200, "b", 1, 6, "host", "app", None, "arbitrary right", "")
    try:
        instance.compare()
        qtbot.waitUntil(entered.is_set)
        instance.compare_selected(left, right)
        assert instance.selector_panel.isHidden()
        assert "arbitrary left" in instance.selected_positions.text()
        assert not instance.compare_button.isEnabled()
    finally:
        release.set()
    qtbot.waitUntil(lambda: instance.result is expected, timeout=10000)
    assert requests[-1].left_cursor == left.cursor and requests[-1].right_cursor == right.cursor
    instance.reload_button.click()
    qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
    assert instance._selected_rows is None and instance.selected_positions.isHidden()
    assert instance.selector_panel.isVisible()


def test_selected_positions_before_initial_load_compare_immediately(qtbot):
    service = FakeService()
    instance = BootCompareDialog(service)
    qtbot.addWidget(instance)
    left = EventRow(10, 100, "a", 1, 6, None, None, None, "left", "")
    right = EventRow(20, 200, "b", 1, 6, None, None, None, "right", "")
    instance.compare_selected(left, right)
    instance.show()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert service.requests[0].left_cursor == left.cursor
    assert service.requests[0].right_cursor == right.cursor
    assert instance._selected_rows == (left, right)
    instance.shutdown(wait=True)


def test_refresh_during_selected_comparison_discards_old_result(qtbot, dialog):
    instance, service = dialog
    entered, release = threading.Event(), threading.Event()
    left = EventRow(10, 100, "a", 1, 6, None, None, None, "left", "")
    right = EventRow(20, 200, "b", 1, 6, None, None, None, "right", "")

    def slow_compare(request):
        entered.set()
        if not release.wait(10):
            raise RuntimeError("test release timeout")
        return service.result

    service.compare = slow_compare
    try:
        instance.compare_selected(left, right)
        qtbot.waitUntil(entered.is_set)
        instance.refresh(FakeService())
        assert instance._selected_rows is None and instance.selected_positions.isHidden()
    finally:
        release.set()
    qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
    assert instance.result is None
    assert instance.selector_panel.isVisible()


def test_missing_selected_position_is_reported(qtbot, store):
    service = DatabaseBootCompareService(store.path, "boot")
    instance = BootCompareDialog(service)
    qtbot.addWidget(instance)
    left = EventRow(10, 100, "a", 1, 6, None, None, None, "deleted", "")
    right = EventRow(20, 200, "b", 1, 6, None, None, None, "deleted", "")
    instance.compare_selected(left, right)
    instance.show()
    qtbot.waitUntil(lambda: instance.status.text().startswith("Error:"))
    assert "no longer exists" in instance.status.text()
    assert instance.result is None and instance.compare_button.isEnabled()
    instance.shutdown(wait=True)


def test_compare_page_german_labels(qtbot):
    previous_language = language()
    set_language("de")
    instance = BootCompareDialog(FakeService(), embedded=True)
    qtbot.addWidget(instance)
    try:
        qtbot.waitUntil(lambda: instance.compare_button.isEnabled())
        assert instance.windowTitle() == "Logvergleich"
        assert instance.tolerate_order.text() == "Vertauschte Meldungen tolerieren"
        assert instance.tabs.tabText(0) == "Vergleich"
        assert "Aufbewahrungsregeln" in instance.notice.text()
        assert instance.busy_indicator.accessibleName() == "Laden"
        assert instance.choices_indicator.accessibleName() == "Geräte und Systemstarts werden geladen…"
        assert tr("Go to original message") == "Zur Originalmeldung springen"
        assert tr("Original log message no longer exists") == "Die Originalmeldung ist nicht mehr vorhanden"
    finally:
        instance.shutdown(wait=True)
        set_language(previous_language)


def test_comparison_sides_scroll_together_and_show_all_rows(qtbot, dialog):
    instance, service = dialog
    service.result = ComparisonResult(tuple(
        ComparisonRow(CompareMessage(f"left {i}", i), None) if i % 2 == 0
        else ComparisonRow(None, CompareMessage(f"right {i}", i))
        for i in range(100)
    ))
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert instance.tabs.currentIndex() == 0
    assert instance.left_table.isVisible() and instance.right_table.isVisible()
    assert instance.left_table.mapToGlobal(instance.left_table.rect().center()).x() < (
        instance.right_table.mapToGlobal(instance.right_table.rect().center()).x())
    assert instance.left_table.model().rowCount() == instance.right_table.model().rowCount() == 100
    left_scroll, right_scroll = instance.left_table.verticalScrollBar(), instance.right_table.verticalScrollBar()
    qtbot.waitUntil(lambda: left_scroll.maximum() > 0 and right_scroll.maximum() > 0)
    left_scroll.setValue(20)
    assert right_scroll.value() == 20
    right_scroll.setValue(35)
    assert left_scroll.value() == 35


@pytest.mark.parametrize("dark", [False, True])
def test_difference_highlighting_works_in_both_themes(qtbot, dialog, monkeypatch, dark):
    instance, service = dialog
    monkeypatch.setattr("syslog_monitor.ui.boot_compare_dialog.is_dark", lambda: dark)
    service.result = ComparisonResult((
        ComparisonRow(CompareMessage("same", 0), CompareMessage("same", 0)),
        ComparisonRow(CompareMessage("left", 1), None),
        ComparisonRow(None, CompareMessage("right", 2)),
    ))
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    model = instance.left_table.model()
    assert model.data(model.index(0, 0), Qt.DisplayRole) == "Same"
    assert model.data(model.index(0, 0), Qt.BackgroundRole) is None
    red = model.data(model.index(1, 0), Qt.BackgroundRole)
    missing = model.data(model.index(2, 0), Qt.BackgroundRole)
    right_red = instance.right_table.model().data(instance.right_table.model().index(2, 0), Qt.BackgroundRole)
    assert red == right_red
    assert (red.lightness() < 128) == dark
    assert isinstance(missing, QBrush) and missing.style() == Qt.BDiagPattern


def test_default_options_can_be_disabled(qtbot, dialog):
    instance, service = dialog
    instance.ignore_numbers.setChecked(False)
    instance.tolerate_order.setChecked(False)
    assert not instance.reorder_seconds.isEnabled()
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert service.requests[0].ignore_numbers is False
    assert service.requests[0].reorder_seconds is None


def test_difference_navigation_and_overview(qtbot, dialog):
    instance, service = dialog
    assert not instance.next_red_button.isEnabled()
    assert not instance.next_yellow_button.isEnabled()
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert instance.next_red_button.isEnabled() and instance.next_yellow_button.isEnabled()
    for row in (1, 2, 3, 1):
        instance.next_red_button.click()
        assert instance.left_table.currentIndex().row() == row
        assert instance.right_table.currentIndex().row() == row
    instance.next_yellow_button.click()
    assert instance.left_table.currentIndex().row() == 0
    overview = instance.difference_map
    assert overview.isVisible()
    image = overview.grab().toImage()
    assert image.pixelColor(5, overview._y(1)) == "#d62728"
    assert image.pixelColor(18, overview._y(0)) == "#e6a000"
    qtbot.mouseClick(overview, Qt.LeftButton, pos=QPoint(5, overview._y(3)))
    assert instance.left_table.currentIndex().row() == 3
    qtbot.mouseClick(overview, Qt.LeftButton, pos=QPoint(18, overview._y(0)))
    assert instance.left_table.currentIndex().row() == 0
    instance.duration.setValue(1)
    assert not instance.next_red_button.isEnabled()
    assert not instance.next_yellow_button.isEnabled()
    assert overview._count == 0


def test_selected_difference_remains_red(qtbot, dialog):
    instance, _ = dialog
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    instance.next_red_button.click()
    view = instance.left_table
    index = view.model().index(1, 2)
    rect = view.visualRect(index)
    assert rect.isValid()
    image = view.viewport().grab().toImage()
    assert image.pixelColor(rect.right() - 8, rect.center().y() + 4) == (
        view.model().data(index, Qt.BackgroundRole))
    missing_view = instance.right_table
    missing_index = missing_view.model().index(1, 2)
    missing_rect = missing_view.visualRect(missing_index)
    missing_image = missing_view.viewport().grab().toImage()
    pixels = {missing_image.pixelColor(x, y).name()
              for x in range(missing_rect.right() - 20, missing_rect.right() - 4)
              for y in range(missing_rect.top() + 4, missing_rect.bottom() - 4)}
    assert missing_index.data(Qt.BackgroundRole).color().name() in pixels
    assert len(pixels) > 1


def test_absent_difference_categories_disable_navigation(qtbot, dialog):
    instance, service = dialog
    service.result = ComparisonResult((
        ComparisonRow(CompareMessage("same", 0), CompareMessage("same", 0)),
        ComparisonRow(None, CompareMessage("only right", 1)),
    ))
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert instance.next_red_button.isEnabled()
    assert not instance.next_yellow_button.isEnabled()
    instance.next_red_button.click()
    assert instance.left_table.currentIndex().row() == 1


def test_yellow_only_comparison_and_empty_red_lane(qtbot, dialog):
    instance, service = dialog
    service.result = ComparisonResult((
        ComparisonRow(CompareMessage("value 1", 0), CompareMessage("value 2", 0)),
    ))
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    assert not instance.next_red_button.isEnabled()
    assert instance.next_yellow_button.isEnabled()
    overview = instance.difference_map
    qtbot.mouseClick(overview, Qt.LeftButton, pos=QPoint(5, overview._y(0)))
    assert not instance.left_table.currentIndex().isValid()
    instance.next_yellow_button.click()
    assert instance.left_table.currentIndex().row() == 0


def test_context_menu_opens_the_clicked_side_only(qtbot, dialog, tmp_path):
    instance, service = dialog
    path = tmp_path / "events.sqlite"
    left = CompareMessage("same", 0, cursor=(123, 10), source_path=path)
    right = CompareMessage("same", 0, cursor=(123, 11), source_path=path)
    service.result = ComparisonResult((ComparisonRow(left, right), ComparisonRow(left, None)))
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    selected, enabled = [], []
    instance.open_log_requested.connect(selected.append)

    for table, row in ((instance.left_table, 0), (instance.right_table, 0),
                       (instance.right_table, 1)):
        position = table.visualRect(table.model().index(row, 2)).center()
        event = QContextMenuEvent(QContextMenuEvent.Mouse, position,
                                  table.viewport().mapToGlobal(position))
        QApplication.sendEvent(table.viewport(), event)
        menu = next(menu for menu in table.findChildren(QMenu) if menu.isVisible())
        action = menu.actions()[0]
        enabled.append(action.isEnabled())
        action.trigger()
        menu.close()
    assert selected == [left, right]
    assert enabled == [True, True, False]


def test_context_menu_does_not_invent_an_event_identity(qtbot, dialog):
    instance, _ = dialog
    instance.compare()
    qtbot.waitUntil(lambda: instance.result is not None)
    selected = []
    instance.open_log_requested.connect(selected.append)
    table = instance.left_table
    position = table.visualRect(table.model().index(0, 2)).center()
    QApplication.sendEvent(table.viewport(), QContextMenuEvent(
        QContextMenuEvent.Mouse, position, table.viewport().mapToGlobal(position)))
    menu = next(menu for menu in table.findChildren(QMenu) if menu.isVisible())
    assert not menu.actions()[0].isEnabled()
    menu.actions()[0].trigger()
    menu.close()
    assert not selected


def test_real_comparison_preserves_event_identity_and_source(store):
    store.insert([make_event(0, message="boot"), make_event(0, message="same"),
                  make_event(0, message="boot"), make_event(0, message="same")])
    service = DatabaseBootCompareService(store.path, "boot")
    device = service.list_devices()[0].key
    boots = service.list_boots(device)
    result = service.compare(CompareRequest(device, boots[0].key, device, boots[1].key))
    with sqlite3.connect(store.path) as conn:
        expected = {row[0]: (row[1], row[2]) for row in
                    conn.execute("SELECT id, received_at, message FROM events")}
    messages = [message for row in result.rows for message in (row.left, row.right) if message is not None]
    assert len(messages) == 4
    for message in messages:
        assert message.cursor is not None
        assert expected[message.cursor[1]] == (message.cursor[0], message.text)
        assert message.source_path == store.path


def test_selected_position_comparison_does_not_require_a_boot_marker(store):
    from conftest import BASE_MS

    store.insert([make_event(0, message="first"), make_event(1, message="second")])
    service = DatabaseBootCompareService(store.path, "")
    result = service.compare(CompareRequest(
        "192.0.2.1", 1, "192.0.2.1", 2, left_cursor=(BASE_MS, 1), right_cursor=(BASE_MS + 1, 2)))
    assert [row.left.text for row in result.rows if row.left] == ["first", "second"]
    assert [row.right.text for row in result.rows if row.right] == ["second"]
    with pytest.raises(ValueError, match="no longer belongs"):
        service.compare(CompareRequest(
            "different sender", 1, "192.0.2.1", 2,
            left_cursor=(BASE_MS, 1), right_cursor=(BASE_MS + 1, 2)))


def test_context_menu_jumps_to_original_log(qtbot, window):
    from ui_test_helpers import send

    send(window, "<134>Nov  6 00:00:00 host app: Initializing system",
         "<134>Nov  6 00:00:00 host app: disk 12 failed",
         "<134>Nov  6 00:00:00 host app: Initializing system",
         "<134>Nov  6 00:00:00 host app: disk 13 failed")
    qtbot.waitUntil(lambda: window.model.rowCount() == 4, timeout=5000)
    window.show_page("compare")
    page = window._compare_page
    qtbot.waitUntil(lambda: page.compare_button.isEnabled(), timeout=5000)
    page.compare()
    qtbot.waitUntil(lambda: page.result is not None, timeout=5000)
    row_index = next(i for i, row in enumerate(page.result.rows)
                     if row.left is not None and row.left.text == "disk 13 failed")
    message = page.result.rows[row_index].left
    table = page.left_table
    position = table.visualRect(table.model().index(row_index, 2)).center()
    QApplication.sendEvent(table.viewport(), QContextMenuEvent(
        QContextMenuEvent.Mouse, position, table.viewport().mapToGlobal(position)))
    menu = next(menu for menu in table.findChildren(QMenu) if menu.isVisible())
    menu.actions()[0].trigger()
    menu.close()

    def selected_original():
        if window.current_page != "logs":
            return False
        row = window.model.row_at(window.table.currentIndex().row())
        return row is not None and row.cursor == message.cursor

    qtbot.waitUntil(selected_original, timeout=5000)
    assert not window.log_view.live

import pytest

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QImage, QKeySequence, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import QApplication, QScrollArea, QStyle, QStyleOptionViewItem, QWidget

from syslog_monitor.i18n import set_language
from syslog_monitor.query import FilterRule
from syslog_monitor.ui.global_search import GlobalSearchDialog, SHORTCUT_ROLE
from ui_test_helpers import send


@pytest.mark.parametrize("key, modifiers", [(Qt.Key_F1, Qt.NoModifier), (Qt.Key_K, Qt.ControlModifier)])
def test_global_search_opens_from_another_page_and_routes_to_log_search(qtbot, window, key, modifiers):
    window.filter_bar.add_rule(FilterRule(value="disk"))
    window.show_page("settings")
    qtbot.keyClick(window, key, modifiers)
    dialog = window.global_search_dialog
    qtbot.waitUntil(dialog.isVisible)
    qtbot.waitUntil(dialog.query.hasFocus)
    dialog.query.setText("SEARCH LOGS")
    assert dialog.results.count() == 1
    qtbot.keyClick(dialog.query, Qt.Key_Return)
    assert not dialog.isVisible()
    assert window.current_page == "logs"
    assert window.panel_buttons["search"].isChecked()
    qtbot.waitUntil(window.search_text.hasFocus)
    assert window.filter_bar.current_filter().rules[0].value == "disk"
    window.sidebar.buttons["search"].click()
    qtbot.waitUntil(dialog.isVisible)
    assert not dialog.query.text()
    qtbot.keyClick(dialog.query, Qt.Key_Escape)
    assert not dialog.isVisible() and window.current_page == "logs"


def test_global_search_lists_all_application_shortcuts_and_routes_context_actions(qtbot, window):
    send(window, "<134>Nov 6 00:00:00 host app: first", "<134>Nov 6 00:00:00 host app: second")
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    dialog = window.global_search_dialog
    registered = {key.toString(QKeySequence.NativeText)
                  for action in window.findChildren(QAction) for key in action.shortcuts()}
    available = {key.toString(QKeySequence.NativeText)
                 for action in dialog.actions for key in action.shortcuts()}
    assert registered <= available
    dialog.open_search()
    for row in range(dialog.results.count()):
        item = dialog.results.item(row)
        action = dialog.actions[item.data(Qt.UserRole)]
        assert item.text() == action.text().replace("&", "")
        assert item.data(SHORTCUT_ROLE) == " / ".join(
            key.toString(QKeySequence.NativeText) for key in action.shortcuts())
    dialog.query.setText("F1")
    assert dialog.results.count() == 1
    assert dialog.results.item(0).data(SHORTCUT_ROLE) == "F1 / Ctrl+K"
    qtbot.keyClick(dialog.query, Qt.Key_Escape)

    window.show_page("settings")
    dialog.open_search()
    dialog.query.setText("select all loaded rows")
    qtbot.keyClick(dialog.query, Qt.Key_Return)
    assert window.current_page == "logs"
    assert len(window.table.selectionModel().selectedRows()) == 2
    qtbot.waitUntil(window.table.hasFocus)
    qtbot.keyClick(window.table, Qt.Key_C, Qt.ControlModifier)
    assert "first" in QApplication.clipboard().text() and "second" in QApplication.clipboard().text()

    window.show_page("settings")
    before = window.search_options.case_button.isChecked()
    dialog.open_search()
    dialog.query.setText("Alt+C")
    assert dialog.results.count() == 1
    qtbot.keyClick(dialog.query, Qt.Key_Return)
    assert window.current_page == "logs"
    assert window.search_options.case_button.isChecked() != before
    qtbot.waitUntil(window.search_text.hasFocus)


@pytest.mark.parametrize("zoom", [1.0, 1.5])
@pytest.mark.parametrize("dark", [False, True])
def test_shortcut_hints_paint_right_aligned_muted_and_separate_from_long_titles(qtbot, zoom, dark):
    parent = QWidget()
    qtbot.addWidget(parent)
    actions = [QAction("Short title", parent, shortcut=QKeySequence("F1")),
               QAction("A very long action title " * 20, parent, shortcut=QKeySequence("Ctrl+Shift+K"))]
    dialog = GlobalSearchDialog(actions, parent)
    qtbot.addWidget(dialog)
    font = dialog.results.font()
    font.setPointSizeF(font.pointSizeF() * zoom)
    dialog.results.setFont(font)
    background, foreground = (QColor("#202020"), QColor("#eeeeee")) if dark else (
        QColor("#ffffff"), QColor("#000000"))
    palette = dialog.results.palette()
    palette.setColor(QPalette.Base, background)
    palette.setColor(QPalette.Text, foreground)
    dialog.results.setPalette(palette)
    dialog.open_search()
    QApplication.processEvents()

    class RecordingPainter(QPainter):
        def drawText(self, rect, flags, text):
            draws.append((QRect(rect), flags, text, self.opacity()))
            return super().drawText(rect, flags, text)

    right_edges = []
    for row in range(2):
        image = QImage(dialog.results.viewport().size(), QImage.Format_ARGB32)
        image.fill(background)
        option = QStyleOptionViewItem()
        option.initFrom(dialog.results)
        option.state = QStyle.State_Enabled | QStyle.State_Active
        option.rect = dialog.results.visualItemRect(dialog.results.item(row))
        draws = []
        painter = RecordingPainter(image)
        try:
            dialog.results.itemDelegate().paint(painter, option, dialog.results.model().index(row, 0))
        finally:
            painter.end()
        title_rect, _, title, title_opacity = draws[0]
        hint_rect, hint_flags, shortcut, hint_opacity = draws[1]
        assert title_rect.right() < hint_rect.left()
        assert hint_flags & Qt.AlignRight
        assert 0 < hint_opacity < title_opacity
        assert shortcut == actions[row].shortcut().toString(QKeySequence.NativeText)
        if row:
            assert title != actions[row].text()
        right_edges.append(hint_rect.right())

        def contrast(rect):
            return max(abs(image.pixelColor(x, y).red() - background.red())
                       for x in range(rect.left(), rect.right() + 1)
                       for y in range(rect.top(), rect.bottom() + 1))

        assert 0 < contrast(hint_rect) < contrast(title_rect) * 0.85
    assert right_edges[0] == right_edges[1]
    gap = dialog.results.viewport().width() - 1 - right_edges[0]
    margin = dialog.results.fontMetrics().horizontalAdvance("  ")
    assert margin <= gap <= margin + 8
    assert dialog.results.horizontalScrollBar().maximum() == 0


def test_global_search_filters_descriptions_and_skips_disabled_actions(qtbot):
    parent = QWidget()
    qtbot.addWidget(parent)
    disabled = QAction("Unavailable archive search", parent)
    disabled.setEnabled(False)
    available = QAction("Open archive", parent)
    available.setToolTip("Search stored messages")
    triggered = []
    disabled.triggered.connect(lambda: triggered.append("disabled"))
    available.triggered.connect(lambda: triggered.append("available"))
    dialog = GlobalSearchDialog([disabled, available], parent)
    qtbot.addWidget(dialog)
    dialog.open_search()
    dialog.query.setText("search")
    assert dialog.results.count() == 2
    assert dialog.results.currentRow() == 1
    qtbot.keyClick(dialog.query, Qt.Key_Up)
    assert dialog.results.currentRow() == 1
    dialog.query.setText("unavailable")
    assert dialog.results.count() == 1
    qtbot.keyClick(dialog.query, Qt.Key_Return)
    assert dialog.isVisible() and not triggered
    dialog.query.setText("no such action")
    assert dialog.empty_label.isVisible() and dialog.results.count() == 0
    qtbot.keyClick(dialog.query, Qt.Key_Return)
    assert dialog.isVisible() and not triggered
    dialog.query.setText("stored search")
    qtbot.keyClick(dialog.query, Qt.Key_Return)
    assert triggered == ["available"] and not dialog.isVisible()


def test_search_results_align_with_and_without_icons(qtbot):
    from syslog_monitor.ui.zoom import ZoomController

    parent = QWidget()
    qtbot.addWidget(parent)
    small = QPixmap(12, 12)
    small.fill(Qt.red)
    large = QPixmap(24, 24)
    large.fill(Qt.blue)
    actions = [QAction(QIcon(small), "Small icon", parent),
               QAction("No icon", parent),
               QAction(QIcon(large), "Large icon", parent)]
    dialog = GlobalSearchDialog(actions, parent)
    qtbot.addWidget(dialog)
    dialog.open_search()
    empty_icon = dialog.results.item(1).icon().pixmap(20, 20).toImage()
    assert empty_icon.pixelColor(10, 10).alpha() == 0
    controller = ZoomController(QApplication.instance(), parent)
    try:
        for zoom in (1.0, 1.5):
            controller.set_zoom(zoom)
            QApplication.processEvents()
            offsets, heights = [], []
            for row in range(dialog.results.count()):
                item = dialog.results.item(row)
                rect = dialog.results.visualItemRect(item)
                option = QStyleOptionViewItem()
                option.initFrom(dialog.results)
                option.rect = rect
                dialog.results.itemDelegate().initStyleOption(option, dialog.results.model().index(row, 0))
                text = dialog.results.style().subElementRect(QStyle.SE_ItemViewItemText, option, dialog.results)
                offsets.append(text.left() - rect.left())
                heights.append(rect.height())
            assert len(set(offsets)) == 1
            assert len(set(heights)) == 1
    finally:
        controller.set_zoom(1.0)


def test_global_search_uses_localized_action_names(qtbot):
    parent = QWidget()
    qtbot.addWidget(parent)
    set_language("de")
    try:
        from syslog_monitor.i18n import tr
        action = QAction(tr("Settings"), parent)
        dialog = GlobalSearchDialog([action], parent)
        qtbot.addWidget(dialog)
        dialog.open_search()
        dialog.query.setText("einstellungen")
        assert dialog.results.count() == 1
        assert dialog.windowTitle() == "Programmweite Suche"
    finally:
        set_language("en")


@pytest.mark.parametrize(("query", "field", "title"), [
    ("IPadresse", "host", "Listen address"),
    ("UDP PORT", "port", "UDP port"),
    ("Speicherlimit", "budget", "Storage budget"),
    ("MCP IP", "mcp_host", "MCP address"),
    ("TLS Zertifikat", "tls_cert", "TLS certificate"),
    ("Neustart", "boot_marker", "Boot marker"),
])
def test_search_opens_and_reveals_individual_settings(qtbot, window, query, field, title):
    window.resize(1100, 520)
    window.show_page("settings")
    settings = window._settings_page
    settings.host.setText("192.0.2.25")
    before = settings.result_settings()
    window.show_page("logs")
    dialog = window.global_search_dialog
    dialog.open_search()
    dialog.query.setText(query)
    matches = [index for index in range(dialog.results.count())
               if title in dialog.results.item(index).text()]
    assert len(matches) == 1
    dialog.results.setCurrentRow(matches[0])
    qtbot.keyClick(dialog.query, Qt.Key_Return)
    assert window.current_page == "settings"
    assert window._settings_page is settings
    target = getattr(settings, field)
    enablers = {"mcp_host": settings.mcp_enabled, "tls_cert": settings.tls_enabled}
    focused = target if target.isEnabled() else enablers[field]
    qtbot.waitUntil(focused.hasFocus)
    assert target.graphicsEffect() is not None
    scroll = window.pages.currentWidget().findChild(QScrollArea)
    qtbot.waitUntil(lambda: scroll.viewport().rect().contains(
        target.mapTo(scroll.viewport(), target.rect().center())))
    assert settings.result_settings() == before
    assert window.service.settings.bind_host != "192.0.2.25"
    settings._search_highlight_timer.setInterval(1)
    settings._search_highlight_timer.start()
    qtbot.waitUntil(lambda: target.graphicsEffect() is None)

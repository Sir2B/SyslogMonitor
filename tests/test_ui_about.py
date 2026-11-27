import pytest
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication

from syslog_monitor import APP_DISPLAY_NAME, __version__
from syslog_monitor.i18n import set_language
from syslog_monitor.ui.about_dialog import AboutDialog
from syslog_monitor.ui.zoom import ZoomController


def test_about_dialog_shows_version_runtime_license_and_project_links(qtbot):
    dialog = AboutDialog()
    qtbot.addWidget(dialog)

    assert dialog.windowTitle() == f"About {APP_DISPLAY_NAME}"
    assert __version__ in dialog.version_label.text()
    assert "MIT License" in dialog.details_label.text()
    assert "Python " in dialog.details_label.text()
    assert "Qt " in dialog.details_label.text()
    assert "https://github.com/Sir2B/SyslogMonitor" in dialog.details_label.text()
    assert "https://github.com/Sir2B/SyslogMonitor/issues" in dialog.details_label.text()


@pytest.mark.parametrize("width, zoom, language", [(820, 1.0, "de"), (1600, 1.0, "en"), (1600, 1.5, "de")])
def test_about_topics_have_spacious_navigation_and_bounded_unclipped_text(qtbot, width, zoom, language):
    # Finish deferred window destruction before collecting app-wide zoom metrics.
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    set_language(language)
    dialog = AboutDialog()
    qtbot.addWidget(dialog)
    controller = ZoomController(QApplication.instance(), dialog)
    try:
        dialog.resize(width, 600)
        dialog.show()
        controller.set_zoom(zoom)
        for key in ("program", *dialog.sections):
            dialog.show_section(key)
            QApplication.processEvents()
            scroll = dialog.stack.currentWidget()
            labels = (dialog.version_label, dialog.details_label) if key == "program" else (dialog.sections[key],)
            for label in labels:
                assert label.font().pointSizeF() > dialog.font().pointSizeF()
                assert 100 < label.width() <= round(720 * zoom)
                assert label.height() >= label.heightForWidth(label.width())
                assert label.mapTo(scroll.widget(), label.rect().topLeft()).x() <= round(20 * zoom)
            assert scroll.horizontalScrollBar().maximum() == 0
        row = dialog.nav.visualItemRect(dialog.nav.item(dialog.nav.currentRow()))
        assert row.height() >= dialog.nav.fontMetrics().height() + 14
        assert dialog.nav.font().pointSizeF() > dialog.font().pointSizeF()
        if width == 1600 and zoom == 1.0:
            assert dialog.storage_label.width() < dialog.stack.width() - 100
    finally:
        controller.set_zoom(1.0)
        set_language("en")

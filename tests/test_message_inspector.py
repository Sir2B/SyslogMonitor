from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from syslog_monitor.query import MessageFrequency, MessageStatistics
from syslog_monitor.ui.message_inspector import (
    MODE_EXACT, MODE_PATTERN, MODE_SIMILAR, MessageInspector, format_bucket,
)
from conftest import make_event


def test_inspector_groups_message_cards_and_expandable_raw_data(qtbot):
    inspector = MessageInspector()
    qtbot.addWidget(inspector)
    inspector.resize(1200, 260)
    inspector.show()
    inspector.show_event(make_event(message="selected message <script>"))
    assert "selected message <script>" in inspector.details.toPlainText()
    qtbot.waitUntil(lambda: inspector.details.verticalScrollBar().maximum() == 0)
    assert inspector.raw.isHidden()
    qtbot.mouseClick(inspector.toggle, Qt.LeftButton)
    assert inspector.raw.isVisible()
    assert inspector.toggle.arrowType() == Qt.DownArrow
    inspector.clear()
    assert not inspector.raw.toPlainText()
    assert not inspector.details.toPlainText()
    assert not inspector.statistics_text()


def _stats():
    return MessageStatistics(0, 3_600_000, MessageFrequency(2, 2, 0, (1, 0, 1)),
                             MessageFrequency(5, 5, 0, (3, 0, 2)), r"^value=-?\d+(?:\.\d+)?$",
                             1_200_000)


def test_statistics_mode_switch_graph_and_regex(qtbot, monkeypatch):
    inspector = MessageInspector()
    qtbot.addWidget(inspector)
    inspector.resize(1200, 260)
    inspector.show()
    modes = []
    inspector.mode_changed.connect(modes.append)
    inspector.show_statistics(_stats(), ["Regex", "<script>not markup</script>"], marker_ms=1_000)
    assert inspector.mode == MODE_EXACT
    assert "Occurrences: 2" in inspector.summary.text()
    assert inspector.graph.series == (1, 0, 1)
    assert inspector.regex_row.isHidden()
    assert "Identical text · 2" in inspector.statistics_text()
    assert "Pattern (regex) · 5" in inspector.statistics_text()
    assert "<script>not markup</script>" in inspector.statistics.toolTip()
    inspector.mode_buttons[MODE_PATTERN].click()
    assert modes == [MODE_PATTERN]
    assert "Occurrences: 5" in inspector.summary.text()
    assert inspector.graph.series == (3, 0, 2)
    assert inspector.regex_row.isVisible()
    assert inspector.regex.text() == r"^value=-?\d+(?:\.\d+)?$"
    inspector.copy_regex.click()
    assert QApplication.clipboard().text() == inspector.regex.text()
    assert "per 20 min" in inspector.footer.text()
    assert inspector.graph.bucket_at(inspector.graph.width() - 2) == 2
    assert "2 occurrences" in inspector.graph.bucket_tooltip(2)
    from PySide6.QtCore import QEvent, QPoint
    from PySide6.QtGui import QHelpEvent
    shown = []
    monkeypatch.setattr("syslog_monitor.ui.message_inspector.QToolTip.showText",
                        lambda pos, text, widget=None: shown.append((text, widget)))
    point = QPoint(inspector.graph.width() - 2, inspector.graph.height() // 2)
    help_event = QHelpEvent(QEvent.ToolTip, point, inspector.graph.mapToGlobal(point))
    assert QApplication.sendEvent(inspector.graph, help_event)
    assert len(shown) == 1 and "2 occurrences" in shown[0][0] and shown[0][1] is inspector.graph
    inspector.graph.grab()
    inspector.mode_buttons[MODE_SIMILAR].click()
    assert inspector.graph.series == (1, 0, 1)  # no similar series: falls back to exact
    inspector.show_statistics(replace(_stats(), alike=MessageFrequency(7, 7, 0, (4, 1, 2)),
                                      similarity=0.8, common="link … on port #"), [])
    assert inspector.common.isVisible() and inspector.common.text() == "Common: link … on port #"
    inspector.show_statistics(replace(_stats(), alike=MessageFrequency(7, 7, 0, (4, 1, 2)),
                                      similarity=0.8, common="link … on port #"), [])
    assert "Common: link … on port #" in inspector.statistics_text()
    assert "Similar (80 %) · 7" in inspector.statistics_text()
    assert "Occurrences: 7" in inspector.summary.text()
    assert inspector.graph.series == (4, 1, 2)
    assert inspector.regex_row.isHidden()
    assert inspector.similarity_slider.isVisible() and inspector.similarity_value.text() == "80 %"
    changed = []
    inspector.similarity_changed.connect(changed.append)
    inspector.similarity_slider.setValue(73)
    assert inspector.similarity == 0.75 and changed[-1] == 0.75
    assert inspector.similarity_value.text() == "75 %"
    inspector.set_mode(MODE_EXACT)
    assert inspector.similarity_slider.isHidden()
    assert inspector.common.isHidden()
    inspector.set_mode("bogus")
    assert inspector.mode == MODE_EXACT


def test_regex_editing_validates_applies_and_resets(qtbot):
    inspector = MessageInspector()
    qtbot.addWidget(inspector)
    inspector.show()
    inspector.set_mode(MODE_PATTERN)
    applied = []
    inspector.regex_changed.connect(applied.append)
    inspector.show_statistics(_stats(), [])
    assert not inspector.regex.isReadOnly()
    assert not inspector.reset_regex.isEnabled()
    inspector.regex.setFocus()
    inspector.regex.selectAll()
    qtbot.keyClicks(inspector.regex, "(")
    assert "Invalid regex" in inspector.regex.toolTip()
    qtbot.keyClick(inspector.regex, Qt.Key_Return)
    assert applied == []
    inspector.regex.selectAll()
    qtbot.keyClicks(inspector.regex, "^value")
    inspector.show_statistics(_stats(), [])  # refresh must not overwrite unapplied edits
    assert inspector.regex.text() == "^value"
    qtbot.keyClick(inspector.regex, Qt.Key_Return)
    assert applied == ["^value"]
    custom = MessageStatistics(0, 3_600_000, MessageFrequency(2, 2, 0, (1, 0, 1)),
                               MessageFrequency(4, 4, 0, (2, 0, 2)), "^value", 1_200_000, True)
    inspector.show_statistics(custom, [])
    assert "Custom regex · 4" in inspector.statistics_text()
    assert inspector.reset_regex.isEnabled()
    inspector.reset_regex.click()
    assert applied == ["^value", None]


def test_bucket_labels():
    assert format_bucket(1_000) == "1 s"
    assert format_bucket(300_000) == "5 min"
    assert format_bucket(7_200_000) == "2 h"
    assert format_bucket(86_400_000) == "1 d"


def test_inspector_keeps_raw_data_separate(qtbot):
    inspector = MessageInspector()
    qtbot.addWidget(inspector)
    inspector.resize(800, 260)
    inspector.show()
    inspector.toggle.setChecked(True)
    inspector.show_event(make_event(message="raw content"))
    assert inspector.raw.toPlainText() == "raw content"


def test_details_show_packet_metadata_before_message_and_adapt_to_width(qtbot):
    inspector = MessageInspector()
    qtbot.addWidget(inspector)
    inspector.resize(1800, 600)
    inspector.show()
    event = make_event(message="message <script>\n" + "long " * 300)
    event.raw = b"abc\xff"
    event.structured_data = '[meta@1 key="<tag>"]'
    event.hostname = "host-" + "x" * 200
    event.issues = ("bad_structured_data",)
    inspector.show_event(event)
    text = inspector.details.toPlainText()
    assert text.index("Raw data: 4 bytes") < text.index("Message:")
    assert text.index('Structured Data: [meta@1 key="<tag>"]') < text.index("Message:")
    assert "Malformed structured data" in text
    assert "message <script>\n" in text
    assert inspector.raw.toPlainText() == r"abc\xff"
    qtbot.waitUntil(lambda: inspector._detail_columns == 3)

    inspector.set_side_layout(True)
    qtbot.waitUntil(lambda: inspector.minimumSizeHint().width() < 450)
    inspector.resize(450, 700)
    qtbot.waitUntil(lambda: inspector._detail_columns == 2)
    assert inspector.details.horizontalScrollBar().maximum() == 0
    assert 'Structured Data: [meta@1 key="<tag>"]' in inspector.details.toPlainText()
    qtbot.waitUntil(lambda: inspector.details.verticalScrollBar().maximum() > 0)
    bar = inspector.details.verticalScrollBar()
    bar.setValue(bar.maximum())
    position = bar.value()
    inspector.show_event(replace(event))
    assert bar.value() == position
    inspector.resize(300, 700)
    qtbot.waitUntil(lambda: inspector._detail_columns == 1)
    inspector.clear_details("Message no longer exists")
    inspector.resize(800, 700)
    qtbot.wait(50)
    assert inspector.details.toPlainText() == "Message no longer exists"
    assert inspector.raw.toPlainText() == ""

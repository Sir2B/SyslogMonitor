from PySide6.QtCore import QAbstractAnimation
from PySide6.QtWidgets import QVBoxLayout, QWidget

from syslog_monitor.ui.collapsible_panel import CollapsiblePanel


def test_panel_animates_open_and_closed(qtbot):
    content = QWidget()
    content.setFixedHeight(100)
    panel = CollapsiblePanel(content)
    host = QWidget()
    layout = QVBoxLayout(host)
    layout.addWidget(panel)
    layout.addStretch()
    qtbot.addWidget(host)
    host.show()
    panel.set_expanded(True)
    qtbot.waitUntil(lambda: 0 < panel.height() < 100)
    qtbot.waitUntil(lambda: panel.animation.state() == QAbstractAnimation.Stopped)
    qtbot.waitUntil(lambda: panel.height() == 100)
    assert not panel.isHidden()
    panel.set_expanded(False)
    qtbot.waitUntil(lambda: 0 < panel.height() < 100)
    qtbot.waitUntil(panel.isHidden)
    assert content.isHidden()


def test_panel_can_reverse_an_animation(qtbot):
    content = QWidget()
    content.setFixedHeight(100)
    panel = CollapsiblePanel(content)
    host = QWidget()
    layout = QVBoxLayout(host)
    layout.addWidget(panel)
    layout.addStretch()
    qtbot.addWidget(host)
    host.show()
    panel.set_expanded(True)
    qtbot.waitUntil(lambda: panel.maximumHeight() > 0)
    panel.set_expanded(False)
    panel.set_expanded(True)
    qtbot.waitUntil(lambda: panel.animation.state() == QAbstractAnimation.Stopped)
    assert panel.expanded and not panel.isHidden()
    qtbot.waitUntil(lambda: panel.height() == 100)

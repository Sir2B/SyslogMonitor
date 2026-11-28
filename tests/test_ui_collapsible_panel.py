from PySide6.QtCore import QAbstractAnimation
from PySide6.QtWidgets import QToolButton, QVBoxLayout, QWidget

from syslog_monitor.ui.collapsible_panel import CollapsiblePanel, ExpandableTool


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


def test_repeated_layout_updates_do_not_restart_tool_animation(qtbot):
    tool = ExpandableTool(QToolButton(), QWidget(), "#008000")
    qtbot.addWidget(tool)
    tool.show()
    tool.animate_to(True, 500)
    tool.width_animation.setCurrentTime(90)
    tool.animate_to(True, 500)
    assert tool.width_animation.currentTime() == 90
    qtbot.waitUntil(lambda: tool.width_animation.state() == QAbstractAnimation.Stopped)
    tool.animate_to(True, 500)
    assert tool.width_animation.state() == QAbstractAnimation.Stopped
    tool.animate_to(True, 600)
    assert tool.width_animation.endValue() == 600
    tool.animate_to(False, 600)
    qtbot.waitUntil(tool.panel.isHidden)

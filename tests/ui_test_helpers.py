"""Shared traffic and interaction helpers for GUI integration tests."""

from conftest import send_udp
from PySide6.QtCore import Qt
from syslog_monitor.firewall import FirewallCheck, Level
from syslog_monitor.ui.main_window import Timings

FAST = Timings(live_ms=50, histogram_ms=200, status_ms=100)


def isolated_firewall_checker(bind_host, endpoints):
    return FirewallCheck(Level.OK, "Synthetic firewall result for GUI tests")


def click_severity(qtbot, window, link, modifiers=Qt.NoModifier):
    qtbot.mouseClick(window.legend_buttons[link], Qt.LeftButton, modifiers)


def selected_message(window):
    row = window.model.row_at(window.table.currentIndex().row())
    return None if row is None else row.message


def send(win, *messages: str):
    send_udp(win.service.bound_port, *(m.encode() for m in messages))

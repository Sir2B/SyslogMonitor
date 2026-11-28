"""Toggleable quick filter: pick exact values of one column (sender IP, host, application)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QMouseEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMenu, QScrollArea, QSizePolicy, QToolButton, QWidget

from syslog_monitor.i18n import tr
from syslog_monitor.ui.formatting import format_count

QUICK_LABELS = {"source_ip": "IP", "hostname": "Host", "app_name": "App"}
QUICK_TOOLTIPS = {
    "source_ip": "Quick filter by sender IP address",
    "hostname": "Quick filter by host name from the message",
    "app_name": "Quick filter by application (tag) from the message",
}
EMPTY_LABEL = "(none)"


class _StayOpenMenu(QMenu):
    """Checkable entries toggle without closing the menu, so several values can be picked."""

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        action = self.actionAt(event.position().toPoint())
        if action is not None and action.isCheckable() and action.isEnabled():
            action.trigger()
            return
        super().mouseReleaseEvent(event)


class QuickFilterButton(QToolButton):
    """Shows the values present in the current view; no checked value means no restriction."""

    changed = Signal()
    values_requested = Signal(str)

    def __init__(self, column: str, parent: QWidget | None = None) -> None:
        super().__init__(parent, popupMode=QToolButton.InstantPopup)
        self.column = column
        self._selected: set[str] = set()
        self._values: list[tuple[str, int]] = []
        self._menu = _StayOpenMenu(self)
        self._menu.aboutToShow.connect(self._menu_opening)
        self.setMenu(self._menu)
        self.setToolTip(tr(QUICK_TOOLTIPS[column]) + "\n" + tr("Check one or more values; nothing checked shows all."))
        self._rebuild()
        self._update_label()

    @property
    def name(self) -> str:
        return tr(QUICK_LABELS[self.column])

    def selected(self) -> set[str]:
        return set(self._selected)

    def set_selected(self, values: set[str], *, emit: bool = True) -> None:
        if values == self._selected:
            return
        self._selected = set(values)
        self._rebuild()
        self._update_label()
        if emit:
            self.changed.emit()

    def set_values(self, values: list[tuple[str, int]]) -> None:
        """Values (with counts) from the database, shown next time or immediately if open."""
        self._values = list(values)
        self._rebuild()

    def _menu_opening(self) -> None:
        self._rebuild()
        self.values_requested.emit(self.column)

    def _rebuild(self) -> None:
        menu = self._menu
        menu.clear()
        clear = menu.addAction(tr("All (no restriction)"), lambda: self.set_selected(set()))
        clear.setEnabled(bool(self._selected))
        menu.addSeparator()
        counts = dict(self._values)
        shown = [value for value, _count in self._values]
        shown += sorted(value for value in self._selected if value not in counts)
        if not shown:
            placeholder = menu.addAction(tr("Loading…") if not self._values else tr("No values"))
            placeholder.setEnabled(False)
        for value in shown:
            label = value or tr(EMPTY_LABEL)
            if value in counts:
                label += f"\t{format_count(counts[value])}"
            action = QAction(label, menu, checkable=True, checked=value in self._selected)
            action.toggled.connect(lambda checked, v=value: self._toggle(v, checked))
            menu.addAction(action)

    def _toggle(self, value: str, checked: bool) -> None:
        values = set(self._selected)
        if checked:
            values.add(value)
        else:
            values.discard(value)
        self._selected = values
        self._update_label()
        self._menu.actions()[0].setEnabled(bool(values))
        self.changed.emit()

    def _update_label(self) -> None:
        if not self._selected:
            text = self.name
        elif len(self._selected) == 1:
            value = next(iter(self._selected)) or tr(EMPTY_LABEL)
            text = f"{self.name}: {value}"
        else:
            text = tr("{name}: {count} selected", name=self.name, count=len(self._selected))
        self.setText(text)
        font = self.font()
        font.setBold(bool(self._selected))
        self.setFont(font)


class QuickFilterRow(QWidget):
    """Horizontally scrollable, counted shortcuts for a filter dimension."""

    chosen = Signal(str)
    reset_requested = Signal()

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        label = QLabel(title)
        layout.addWidget(label)
        self.all_button = QToolButton(text=tr("All"))
        self.all_button.clicked.connect(self.reset_requested)
        layout.addWidget(self.all_button)
        self.more_label = QLabel(tr("More…"))
        self.more_label.setToolTip(tr("Showing the 300 most frequent values."))
        self.more_label.hide()
        layout.addWidget(self.more_label)
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        contents = QWidget()
        self._layout = QHBoxLayout(contents)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(3)
        self._layout.addStretch()
        self.scroll.setWidget(contents)
        self.scroll.setFixedHeight(
            self.all_button.sizeHint().height() + self.scroll.horizontalScrollBar().sizeHint().height())
        layout.addWidget(self.scroll, 1)
        self.buttons: dict[str, QToolButton] = {}
        self._data: tuple[tuple[str, str, int | None], ...] = ()
        self._selected: frozenset[str] = frozenset()
        self.setToolTip(tr("Click: select one; click again: show all. Ctrl+click: add or remove."))

    def set_values(self, values: list[tuple[str, str, int | None]], selected: set[str]) -> None:
        data, selection = tuple(values), frozenset(selected)
        if data == self._data and selection == self._selected:
            return
        self._data = data
        previous = self.buttons
        while self._layout.count() > 1:
            self._layout.takeAt(0)
        self.buttons = {}
        for key, label, count in values:
            display = label if len(label) <= 50 else label[:47] + "…"
            button = previous.pop(key, None)
            if button is None:
                button = QToolButton()
                button.setCursor(Qt.PointingHandCursor)
                self._style_button(button, key in self._selected)
                button.clicked.connect(lambda checked=False, value=key: self.chosen.emit(value))
            text = f"{display} {format_count(count)}" if count is not None else display
            if button.text() != text:
                button.setText(text)
            if button.toolTip() != label:
                button.setToolTip(label)
            self._layout.insertWidget(self._layout.count() - 1, button)
            self.buttons[key] = button
        for button in previous.values():
            button.hide()
            button.deleteLater()
        self.set_selection(selected)

    def set_selection(self, selected: set[str]) -> None:
        selection = frozenset(selected)
        for key in selection ^ self._selected:
            if key in self.buttons:
                self._style_button(self.buttons[key], key in selection)
        self._selected = selection

    @staticmethod
    def _style_button(button: QToolButton, active: bool) -> None:
        font = button.font()
        font.setBold(active)
        button.setFont(font)
        border = "palette(highlight)" if active else "palette(mid)"
        button.setStyleSheet(
            f"QToolButton {{ border: 1px solid {border}; border-radius: 3px; padding: 3px 5px; }}"
            "QToolButton:hover { background: palette(midlight); }")

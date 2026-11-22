"""Searchable application actions, shared with menus and navigation."""

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QAction, QIcon, QPixmap
from PySide6.QtWidgets import (
    QDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from syslog_monitor.i18n import tr


class _SearchResultDelegate(QStyledItemDelegate):
    def __init__(self, view: QListWidget) -> None:
        super().__init__(view)
        self._view = view

    def initStyleOption(self, option, index) -> None:
        super().initStyleOption(option, index)
        option.decorationSize = self._view.iconSize()


class GlobalSearchDialog(QDialog):
    def __init__(self, actions: list[QAction], parent: QWidget) -> None:
        super().__init__(parent)
        self.actions = actions
        self.setWindowTitle(tr("Search everywhere"))
        self.resize(620, 420)
        self.query = QLineEdit(placeholderText=tr("Search pages, functions and settings..."), clearButtonEnabled=True)
        self.query.setAccessibleName(tr("Search everywhere"))
        self.results = QListWidget()
        self.results.setAccessibleName(tr("Search results"))
        self.results.setItemDelegate(_SearchResultDelegate(self.results))
        self._icon_font_height = self.results.fontMetrics().height()
        self.results.setIconSize(QSize(20, 20))
        placeholder = QPixmap(20, 20)
        placeholder.fill(Qt.transparent)
        self._empty_icon = QIcon(placeholder)
        self.empty_label = QLabel(tr("No matching pages, functions or settings."))
        layout = QVBoxLayout(self)
        layout.addWidget(self.query)
        layout.addWidget(self.empty_label)
        layout.addWidget(self.results, 1)
        layout.addWidget(QLabel(tr("Enter: open  |  Esc: close")))
        self.query.installEventFilter(self)
        self.results.installEventFilter(self)
        self.query.textChanged.connect(self._update_results)
        self.query.returnPressed.connect(self._activate)
        self.results.itemActivated.connect(self._activate)

    def open_search(self) -> None:
        self.query.clear()
        self._update_results()
        self.show()
        self.raise_()
        self.activateWindow()
        self.query.setFocus()

    def _update_results(self) -> None:
        terms = self.query.text().casefold().split()
        self.results.clear()
        for index, action in enumerate(self.actions):
            title = action.text().replace("&", "")
            text = f"{title} {action.toolTip()}".casefold()
            if not action.isVisible() or not all(term in text for term in terms):
                continue
            shortcut = action.shortcut().toString()
            icon = action.icon()
            item = QListWidgetItem(self._empty_icon if icon.isNull() else icon,
                                   f"{title}    {shortcut}" if shortcut else title)
            item.setToolTip(action.toolTip())
            item.setData(Qt.UserRole, index)
            if not action.isEnabled():
                item.setFlags(item.flags() & ~Qt.ItemIsEnabled)
            self.results.addItem(item)
        self.empty_label.setVisible(self.results.count() == 0)
        self._move_selection(1)

    def _move_selection(self, direction: int) -> None:
        row = self.results.currentRow() + direction
        while 0 <= row < self.results.count():
            if self.results.item(row).flags() & Qt.ItemIsEnabled:
                self.results.setCurrentRow(row)
                return
            row += direction

    def _activate(self) -> None:
        item = self.results.currentItem()
        if item is None:
            return
        action = self.actions[item.data(Qt.UserRole)]
        if action.isEnabled() and action.isVisible():
            self.accept()
            if parent := self.parentWidget():
                parent.activateWindow()
            action.trigger()

    def eventFilter(self, watched, event) -> bool:
        if watched is self.results and event.type() == QEvent.FontChange:
            size = round(20 * self.results.fontMetrics().height() / self._icon_font_height)
            self.results.setIconSize(QSize(size, size))
        if watched is self.query and event.type() == QEvent.KeyPress:
            if event.key() in (Qt.Key_Down, Qt.Key_Up):
                self._move_selection(1 if event.key() == Qt.Key_Down else -1)
                return True
        return super().eventFilter(watched, event)

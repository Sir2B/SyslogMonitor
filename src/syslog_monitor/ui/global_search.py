"""Searchable application actions, shared with menus and navigation."""

from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QAction, QIcon, QKeySequence, QPalette, QPixmap
from PySide6.QtWidgets import (
    QDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QStyle, QStyledItemDelegate,
    QStyleOptionViewItem, QVBoxLayout, QWidget,
)

from syslog_monitor.i18n import tr

SHORTCUT_ROLE = Qt.UserRole + 1


class _SearchResultDelegate(QStyledItemDelegate):
    def __init__(self, view: QListWidget) -> None:
        super().__init__(view)
        self._view = view

    def initStyleOption(self, option, index) -> None:
        super().initStyleOption(option, index)
        option.decorationSize = self._view.iconSize()

    def sizeHint(self, option, index) -> QSize:
        size = super().sizeHint(option, index)
        # Keep rows within the viewport so long titles cannot push shortcuts off-screen.
        return QSize(0, size.height())

    def paint(self, painter, option, index) -> None:
        shortcut = index.data(SHORTCUT_ROLE)
        if not shortcut:
            super().paint(painter, option, index)
            return
        item = QStyleOptionViewItem(option)
        self.initStyleOption(item, index)
        style = self._view.style()
        text_rect = style.subElementRect(QStyle.SE_ItemViewItemText, item, self._view)
        text_rect = text_rect.intersected(self._view.viewport().rect())
        metrics = item.fontMetrics
        text_rect.adjust(0, 0, -metrics.horizontalAdvance("  "), 0)
        width = min(metrics.horizontalAdvance(shortcut), max(0, text_rect.width()))
        hint_rect = QRect(text_rect.right() - width + 1, text_rect.top(), width, text_rect.height())
        title_rect = QRect(text_rect)
        title_rect.setRight(hint_rect.left() - metrics.horizontalAdvance("  "))
        title = metrics.elidedText(item.text, Qt.ElideRight, max(0, title_rect.width()))
        item.text = ""
        style.drawControl(QStyle.CE_ItemViewItem, item, painter, self._view)

        group = (QPalette.Disabled if not item.state & QStyle.State_Enabled else
                 QPalette.Active if item.state & QStyle.State_Active else QPalette.Inactive)
        role = QPalette.HighlightedText if item.state & QStyle.State_Selected else QPalette.Text
        painter.save()
        painter.setClipRect(text_rect)
        painter.setFont(item.font)
        painter.setPen(item.palette.color(group, role))
        painter.drawText(title_rect, Qt.AlignLeft | Qt.AlignVCenter, title)
        painter.setOpacity(0.6)
        painter.drawText(hint_rect, Qt.AlignRight | Qt.AlignVCenter, shortcut)
        painter.restore()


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
        self.results.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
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
            shortcut = " / ".join(key.toString(QKeySequence.NativeText) for key in action.shortcuts())
            text = f"{title} {action.toolTip()} {shortcut}".casefold()
            if not action.isVisible() or not all(term in text for term in terms):
                continue
            icon = action.icon()
            item = QListWidgetItem(self._empty_icon if icon.isNull() else icon, title)
            item.setToolTip(action.toolTip())
            item.setData(Qt.UserRole, index)
            item.setData(SHORTCUT_ROLE, shortcut)
            item.setData(Qt.AccessibleTextRole, f"{title}, {shortcut}" if shortcut else title)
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

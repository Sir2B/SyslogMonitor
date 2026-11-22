"""Message table with a full-width banner row for newer messages while autoscroll is off."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton, QStyle, QStyledItemDelegate,
    QStyleOptionViewItem, QTableView, QToolButton, QWidget,
)

from syslog_monitor.events import SeverityClass
from syslog_monitor.i18n import tr
from syslog_monitor.ui.event_model import SEVERITY_CLASS_ROLE
from syslog_monitor.ui.formatting import format_count
from syslog_monitor.ui.icons import navigation_icon

NEWER_COUNT_LIMIT = 10_000

SEVERITY_BADGE_COLORS = {
    SeverityClass.ERROR: QColor("#aa2638"),
    SeverityClass.WARNING: QColor("#805400"),
    SeverityClass.INFO: QColor("#176a9b"),
    SeverityClass.DEBUG: QColor("#52616f"),
    SeverityClass.UNKNOWN: QColor("#625a6a"),
}


class EventCellDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index) -> None:
        super().paint(painter, option, index)
        self._paint_separator(painter, option)

    @staticmethod
    def _paint_separator(painter, option) -> None:
        color = option.palette.color(QPalette.Text)
        color.setAlpha(24)
        painter.save()
        painter.setClipRect(option.rect)
        painter.setPen(color)
        painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
        painter.restore()


class SeverityBadgeDelegate(EventCellDelegate):
    def paint(self, painter, option, index) -> None:
        item = QStyleOptionViewItem(option)
        self.initStyleOption(item, index)
        text = item.text
        item.text = ""
        style = item.widget.style() if item.widget else QApplication.style()
        style.drawControl(QStyle.CE_ItemViewItem, item, painter, item.widget)
        self._paint_separator(painter, item)

        available = item.rect.adjusted(4, 2, -4, -2)
        if available.width() <= 12 or available.height() <= 0:
            return
        font = QFont(item.font)
        font.setBold(True)
        metrics = QFontMetrics(font)
        text = metrics.elidedText(text, Qt.ElideRight, available.width() - 12)
        if not text:
            return
        width = min(available.width(), metrics.horizontalAdvance(text) + 12)
        height = min(available.height(), metrics.height() + 4)
        badge = QRectF(available.x(), available.y() + (available.height() - height) / 2, width, height)
        color = SEVERITY_BADGE_COLORS[SeverityClass(index.data(SEVERITY_CLASS_ROLE))]
        painter.save()
        painter.setClipRect(item.rect)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(badge, 4, 4)
        painter.setFont(font)
        painter.setPen(QColor("#ffffff"))
        painter.drawText(badge, Qt.AlignCenter, text)
        painter.restore()


class NewerBanner(QWidget):
    """Pinned row spanning all columns; deliberately not styled like a message."""

    latest_requested = Signal()
    autoscroll_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("newer_banner")
        self.count: int | None = None
        self.new: int | None = None
        self.newest_first = False
        self.label = QLabel()
        font = QFont(self.label.font())
        font.setBold(True)
        self.label.setFont(font)
        self.latest_button = QPushButton(tr("▼ Show newest"))
        self.latest_button.setToolTip(tr("Jump to the newest matching messages once (F5). Autoscroll stays off."))
        self.autoscroll_button = QPushButton(tr("Enable autoscroll"))
        self.autoscroll_button.setToolTip(tr("Jump to the newest messages and keep following new ones."))
        self.latest_button.clicked.connect(self.latest_requested)
        self.autoscroll_button.clicked.connect(self.autoscroll_requested)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 3, 8, 3)
        layout.setSpacing(6)
        layout.addStretch(1)
        layout.addWidget(self.label)
        layout.addSpacing(10)
        layout.addWidget(self.latest_button)
        layout.addWidget(self.autoscroll_button)
        layout.addStretch(1)
        self.set_count(None)

    def set_count(self, count: int | None, new: int | None = None) -> None:
        self.count, self.new = count, new
        text = "⏸ " + tr("Autoscroll off")
        if count == 0:
            text += " · " + tr("no newer messages")
        elif count is not None:
            shown = lambda n: format_count(n) + ("+" if n >= NEWER_COUNT_LIMIT else "")  # noqa: E731
            if self.newest_first:
                text += " · " + (tr("1 message above") if count == 1
                                 else tr("{count} messages above", count=shown(count)))
            else:
                text += " · " + (tr("1 message below") if count == 1
                                 else tr("{count} messages below", count=shown(count)))
            if new is not None:
                text += " · " + tr("{count} new since pausing", count=shown(new))
        self.label.setText(text)

    def set_newest_first(self, value: bool) -> None:
        self.newest_first = value
        self.latest_button.setText(tr("▲ Show newest") if value else tr("▼ Show newest"))
        self.set_count(self.count, self.new)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        palette = self.palette()
        accent = palette.color(QPalette.Highlight)
        tint = QColor(accent)
        tint.setAlpha(45)
        painter.fillRect(self.rect(), palette.color(QPalette.Base))
        painter.fillRect(self.rect(), tint)
        painter.fillRect(0, self.height() - 2, self.width(), 2, accent)


class EventTable(QTableView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.banner = NewerBanner(self)
        self.banner.hide()
        self._banner_visible = False
        header = self.horizontalHeader()
        header.setMinimumHeight(32)
        self.header_settings = QToolButton(header)
        self._header_icon_font_height = self.header_settings.fontMetrics().height()
        self.header_settings.setIconSize(QSize(24, 24))
        self.header_settings.setAutoRaise(True)
        self.header_settings.setPopupMode(QToolButton.InstantPopup)
        self.header_settings.setIcon(navigation_icon("settings", self.palette()))
        self.header_settings.setToolTip(tr("Table settings and columns"))
        self.header_settings.setAccessibleName(tr("Table settings and columns"))
        header.installEventFilter(self)
        self.header_settings.installEventFilter(self)
        self.setShowGrid(False)
        self.setItemDelegate(EventCellDelegate(self))
        self.setItemDelegateForColumn(1, SeverityBadgeDelegate(self))

    def scrollTo(self, index, hint=QTableView.EnsureVisible) -> None:
        # Selecting a partly visible wide cell must not move the other columns out of view.
        horizontal = self.horizontalScrollBar()
        position = horizontal.value()
        super().scrollTo(index, hint)
        horizontal.setValue(position)

    def eventFilter(self, watched, event) -> bool:
        if watched is self.horizontalHeader() and event.type() == QEvent.Resize and hasattr(self, "header_settings"):
            self._position_header_settings()
        elif watched is getattr(self, "header_settings", None) and event.type() == QEvent.FontChange:
            size = round(24 * self.header_settings.fontMetrics().height() / self._header_icon_font_height)
            self.header_settings.setIconSize(QSize(size, size))
            self._position_header_settings()
        return super().eventFilter(watched, event)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.PaletteChange and hasattr(self, "header_settings"):
            self.header_settings.setIcon(navigation_icon("settings", self.palette()))

    def _position_header_settings(self) -> None:
        header = self.horizontalHeader()
        width = self.header_settings.sizeHint().width()
        self.header_settings.setGeometry(max(0, header.width() - width), 0, width, header.height())
        self.header_settings.raise_()

    @property
    def banner_visible(self) -> bool:
        return self._banner_visible

    def set_banner_visible(self, visible: bool) -> None:
        if visible == self._banner_visible:
            return
        self._banner_visible = visible
        self.banner.setVisible(visible)
        self.updateGeometries()

    def set_newest_first(self, value: bool) -> None:
        self.banner.set_newest_first(value)
        if self._banner_visible:
            self.updateGeometries()

    def updateGeometries(self) -> None:  # noqa: N802 - Qt naming
        super().updateGeometries()
        if hasattr(self, "header_settings"):
            self._position_header_settings()
        if not self._banner_visible:
            return
        margins = self.viewportMargins()
        header = self.horizontalHeader()
        header_height = header.height() if not header.isHidden() else 0
        height = self.banner.sizeHint().height()
        if self.banner.newest_first:
            self.setViewportMargins(margins.left(), header_height + height, margins.right(), 0)
        else:
            self.setViewportMargins(margins.left(), margins.top(), margins.right(), height)
        viewport = self.viewport().geometry()
        left, width = viewport.left(), viewport.width()
        if self.banner.newest_first:
            top = self.contentsRect().top()
            if header_height:
                header.setGeometry(left, top, width, header_height)
            self.banner.setGeometry(left, top + header_height, width, height)
        else:
            self.banner.setGeometry(left, viewport.bottom() + 1, width, height)
        self.banner.raise_()

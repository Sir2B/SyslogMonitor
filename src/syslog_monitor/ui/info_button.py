"""Small (i) button that opens a click-to-read explanation popup with optional links."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QStyle, QToolButton, QVBoxLayout, QWidget

from syslog_monitor.i18n import tr

POPUP_WIDTH = 360


class InfoButton(QToolButton):
    """Shows ``text`` (rich text) in a popup; ``link_activated`` is emitted for clicked links."""

    link_activated = Signal(str)

    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAutoRaise(True)
        self.setIcon(self.style().standardIcon(QStyle.SP_MessageBoxInformation))
        self.setIconSize(QSize(16, 16))
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tr("Click for an explanation"))
        self.setAccessibleName(tr("More information"))
        self.popup = QFrame(self, Qt.Popup)
        self.popup.setFrameShape(QFrame.StyledPanel)
        self.label = QLabel(text, self.popup)
        self.label.setTextFormat(Qt.RichText)
        self.label.setWordWrap(True)
        self.label.setFixedWidth(POPUP_WIDTH)
        self.label.setTextInteractionFlags(Qt.TextBrowserInteraction)
        self.label.linkActivated.connect(self._link_activated)
        layout = QVBoxLayout(self.popup)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.addWidget(self.label)
        self.clicked.connect(self.show_popup)

    def set_text(self, text: str) -> None:
        self.label.setText(text)
        if self.popup.isVisible():
            self.popup.adjustSize()

    def show_popup(self) -> None:
        self.show_for(self)

    def show_for(self, anchor: QWidget) -> None:
        self.popup.adjustSize()
        pos = anchor.mapToGlobal(QPoint(0, anchor.height()))
        screen = anchor.screen() or self.screen()
        if screen is not None:
            area = screen.availableGeometry()
            size = self.popup.size()
            if pos.x() + size.width() > area.right():
                pos.setX(max(area.left(), area.right() - size.width()))
            if pos.y() + size.height() > area.bottom():
                pos.setY(max(area.top(), anchor.mapToGlobal(QPoint(0, 0)).y() - size.height()))
        self.popup.move(pos)
        self.popup.show()

    def _link_activated(self, link: str) -> None:
        self.popup.hide()
        self.link_activated.emit(link)

"""About topics with readable text width, application version and project information."""

from __future__ import annotations

import platform

from PySide6.QtCore import QSize, Qt, QUrl, qVersion
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget,
)

from syslog_monitor import APP_DISPLAY_NAME, __version__
from syslog_monitor.i18n import tr
from syslog_monitor.ui.guide import GUIDE_SECTIONS


class WrappingLabel(QLabel):
    """Rich-text label whose height follows the wrapped text instead of clipping it."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setWordWrap(True)
        self.setTextFormat(Qt.RichText)
        self.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Minimum)
        self.setMinimumWidth(0)
        font = self.font()
        font.setPointSizeF(font.pointSizeF() * 1.08)
        self.setFont(font)

    def hasHeightForWidth(self) -> bool:
        return True

    def sizeHint(self) -> QSize:
        width = self.width() if self.width() > 1 else 600
        return QSize(width, self.heightForWidth(width))

    def minimumSizeHint(self) -> QSize:
        width = self.width() if self.width() > 1 else 600
        return QSize(0, self.heightForWidth(width))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.fit_height()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.fit_height()

    def fit_height(self) -> None:
        width = self.width()
        if width <= 0:
            return
        height = self.heightForWidth(width)
        if height > 0 and self.minimumHeight() != height:
            self.setMinimumHeight(height)
            self.updateGeometry()


class SectionScroll(QScrollArea):
    """Scrolls one topic without forcing the whole About page to the text height."""

    def __init__(self, content: QWidget) -> None:
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(16, 8, 20, 20)
        content.setMaximumWidth(720)
        layout.addWidget(content, alignment=Qt.AlignTop)
        layout.addStretch(1)
        self.setWidget(holder)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def sizeHint(self) -> QSize:
        return QSize(520, 280)

    def minimumSizeHint(self) -> QSize:
        return QSize(240, 160)


class AboutDialog(QDialog):
    def __init__(self, parent: QWidget | None = None, *, embedded: bool = False) -> None:
        super().__init__(parent)
        self._embedded = embedded
        self.setWindowTitle(tr("About {name}", name=APP_DISPLAY_NAME))
        self.setWindowModality(Qt.WindowModal)
        if embedded:
            self.setWindowFlags(Qt.Widget)
            self.setWindowModality(Qt.NonModal)

        self.version_label = WrappingLabel(
            f"<h2>{APP_DISPLAY_NAME}</h2><p>{tr('Version {version}', version=__version__)}</p>")
        self.details_label = WrappingLabel()
        self.details_label.setText(
            f"<p>{tr('Receive syslog messages over UDP, TCP, and TLS. Store, search, filter, and inspect messages locally.')}</p>"
            f"<p>{tr('Copyright © 2026 Tobias Obermayer · MIT License')}<br>"
            f"Python {platform.python_version()} · Qt {qVersion()}</p>"
            f'<a href="https://github.com/Sir2B/SyslogMonitor">{tr("Project website")}</a>'
            '&nbsp;·&nbsp;'
            f'<a href="https://github.com/Sir2B/SyslogMonitor/issues">{tr("Report an issue")}</a>')
        self.details_label.setOpenExternalLinks(False)
        self.details_label.linkActivated.connect(self.follow_link)
        self.sections: dict[str, WrappingLabel] = {}
        self.nav = QListWidget()
        self.nav.setObjectName("aboutNav")
        self.nav.setFixedWidth(280)
        font = self.nav.font()
        font.setPointSizeF(font.pointSizeF() * 1.12)
        self.nav.setFont(font)
        self.nav.setStyleSheet(
            "QListWidget#aboutNav { padding: 6px; }"
            "QListWidget#aboutNav::item { padding: 9px 12px; border-radius: 4px; }"
            "QListWidget#aboutNav::item:selected {"
            " background: palette(highlight); color: palette(highlighted-text); }")
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.nav.setTextElideMode(Qt.ElideRight)
        self.nav.setSizeAdjustPolicy(QListWidget.AdjustIgnored)
        self.nav.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.stack = QStackedWidget()
        program = QWidget()
        program_layout = QVBoxLayout(program)
        program_layout.setContentsMargins(0, 0, 0, 0)
        program_layout.addWidget(self.version_label)
        program_layout.addWidget(self.details_label)
        program_layout.addStretch(1)
        self._add_topic("program", tr("Program"), program)
        for key, title, paragraphs in GUIDE_SECTIONS:
            label = WrappingLabel(
                f"<h3>{tr(title)}</h3>" + "".join(f"<p>{tr(text)}</p>" for text in paragraphs))
            label.setObjectName(f"guide_{key}")
            self.sections[key] = label
            self._add_topic(key, tr(title), label)
        self.storage_label = self.sections["storage"]
        self.nav.currentRowChanged.connect(self._show_row)
        self.nav.setCurrentRow(0)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        body = QHBoxLayout()
        body.setSpacing(18)
        body.addWidget(self.nav)
        body.addWidget(self.stack, 1)
        layout.addLayout(body, 1)
        layout.addWidget(buttons)
        if embedded:
            buttons.hide()
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def _add_topic(self, key: str, title: str, content: QWidget) -> None:
        item = QListWidgetItem(title)
        item.setData(Qt.UserRole, key)
        item.setToolTip(title)
        self.nav.addItem(item)
        self.stack.addWidget(SectionScroll(content))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.fit_text()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.fit_text()

    def fit_text(self) -> None:
        self.version_label.fit_height()
        self.details_label.fit_height()
        row = self.nav.currentRow()
        if row < 0:
            return
        label = self.sections.get(self.nav.item(row).data(Qt.UserRole))
        if label is not None:
            label.fit_height()

    def _show_row(self, row: int) -> None:
        if row < 0:
            return
        self.stack.setCurrentIndex(row)
        self.fit_text()

    def show_section(self, key: str) -> None:
        for row in range(self.nav.count()):
            if self.nav.item(row).data(Qt.UserRole) == key:
                self.nav.setCurrentRow(row)
                return

    def follow_link(self, link: str) -> None:
        if link.startswith(("http://", "https://")):
            QDesktopServices.openUrl(QUrl(link))
            return
        self.show_section(link.removeprefix("help:"))

    def reject(self) -> None:
        if not self._embedded:
            super().reject()

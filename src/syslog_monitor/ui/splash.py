"""Lightweight startup screen, created before the rest of the UI is imported."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QMouseEvent, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QSplashScreen

from syslog_monitor import APP_DISPLAY_NAME, __version__
from syslog_monitor.ui.icons import app_pixmap


class StartupSplash(QSplashScreen):
    def __init__(self) -> None:
        screen = QApplication.primaryScreen()
        scale = screen.devicePixelRatio() if screen else 1.0
        image = QPixmap(round(480 * scale), round(230 * scale))
        image.setDevicePixelRatio(scale)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        background = QLinearGradient(0, 0, 480, 230)
        background.setColorAt(0, QColor("#25374b"))
        background.setColorAt(1, QColor("#111c2a"))
        painter.fillRect(QRectF(0, 0, 480, 230), background)
        painter.setPen(QPen(QColor("#40566d"), 1))
        painter.drawRect(QRectF(0.5, 0.5, 479, 229))
        painter.drawPixmap(QRectF(32, 38, 72, 72), app_pixmap(144), QRectF(0, 0, 144, 144))
        title = QFont()
        title.setPixelSize(27)
        title.setWeight(QFont.DemiBold)
        painter.setFont(title)
        painter.setPen(QColor("#f3f7fc"))
        painter.drawText(QRectF(120, 45, 325, 40), Qt.AlignVCenter, APP_DISPLAY_NAME)
        subtitle = QFont()
        subtitle.setPixelSize(13)
        painter.setFont(subtitle)
        painter.setPen(QColor("#a8bdd1"))
        painter.drawText(QRectF(122, 85, 300, 24), Qt.AlignVCenter, f"v{__version__}")
        painter.setPen(QPen(QColor("#344a60"), 1))
        painter.drawLine(33, 155, 447, 155)
        painter.end()
        super().__init__(image)
        self.setAccessibleName(APP_DISPLAY_NAME)

    def drawContents(self, painter: QPainter) -> None:
        font = QFont()
        font.setPixelSize(14)
        painter.setFont(font)
        painter.setPen(QColor("#c5d5e5"))
        painter.drawText(QRectF(34, 171, 412, 30), Qt.AlignVCenter, self.message())

    def mousePressEvent(self, event: QMouseEvent) -> None:
        event.ignore()

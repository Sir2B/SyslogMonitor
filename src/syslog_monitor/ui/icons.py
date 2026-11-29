"""Scalable log-and-magnifier app icon and navigation icons, drawn with Qt without binary assets."""

from __future__ import annotations

import struct
from math import cos, radians, sin

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QPixmap

STATE_COLORS = {
    "running": QColor(70, 155, 235),
    "stopped": QColor(130, 130, 130),
    "error": QColor(214, 39, 40),
}
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
_DESIGN_SIZE = 64


def navigation_icon(name: str, palette: QPalette) -> QIcon:
    paths = {
        "logs": (((5, 3), (19, 3), (19, 21), (5, 21), (5, 3)),
                 ((8, 8), (16, 8)), ((8, 12), (16, 12)), ((8, 16), (14, 16))),
        "analysis": (((3, 20.5), (21, 20.5)), ((6.5, 17), (6.5, 11)), ((11.5, 17), (11.5, 5)),
                     ((16.5, 17), (16.5, 9)), ((21, 17), (21, 14))),
        "compare": (((3, 4), (10, 4), (10, 20), (3, 20), (3, 4)),
                    ((14, 4), (21, 4), (21, 20), (14, 20), (14, 4)),
                    ((5, 8), (8, 8)), ((16, 8), (19, 8)), ((5, 12), (8, 12)),
                    ((16, 12), (19, 12))),
        "export": (((4, 14), (4, 20), (20, 20), (20, 14)),
                   ((12, 3), (12, 15)), ((7, 10), (12, 15), (17, 10))),
        "import": (((4, 14), (4, 20), (20, 20), (20, 14)),
                   ((12, 15), (12, 3)), ((7, 8), (12, 3), (17, 8))),
        "validation": (((12, 2), (21, 6), (19, 16), (12, 22), (5, 16), (3, 6), (12, 2)),
                       ((7, 11), (11, 15), (17, 8))),
        "quit": (((12, 2), (12, 11)),),
        "about": (((12, 10), (12, 17)), ((12, 6), (12, 7))),
        "start": (((8, 4), (20, 12), (8, 20), (8, 4)),),
        "stop": (((5, 5), (19, 5), (19, 19), (5, 19), (5, 5)),),
        "expand": (((8, 5), (15, 12), (8, 19)),),
        "collapse": (((16, 5), (9, 12), (16, 19)),),
        "settings": (),
        "layout": (((3, 4), (21, 4), (21, 20), (3, 20), (3, 4)),
                   ((15, 4), (15, 20)), ((15, 12), (21, 12))),
        "minimize": (((5, 12), (19, 12)),),
        "maximize": (((5, 5), (19, 5), (19, 19), (5, 19), (5, 5)),),
        "restore": (((8, 6), (18, 6), (18, 16), (8, 16)),
                    ((6, 8), (16, 8), (16, 18), (6, 18), (6, 8))),
        "close": (((6, 6), (18, 18)), ((18, 6), (6, 18))),
        "filter": (((3, 4), (21, 4), (14, 12), (14, 20), (10, 18), (10, 12), (3, 4)),),
        "highlight": (((7, 15), (16, 3), (21, 7), (12, 19), (7, 15)),
                      ((7, 15), (4, 20), (10, 20))),
        "search": (((15, 15), (21, 21)),),
    }
    strokes = paths[name]
    icon = QIcon()
    for mode, state, role in (
        (QIcon.Normal, QIcon.Off, QPalette.WindowText),
        (QIcon.Normal, QIcon.On, QPalette.HighlightedText),
        (QIcon.Disabled, QIcon.Off, QPalette.PlaceholderText),
    ):
        for size in (24, 48, 96):
            pixmap = QPixmap(size, size)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.scale(size / 24, size / 24)
            painter.setPen(QPen(palette.color(role), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            for points in strokes:
                path = QPainterPath()
                path.moveTo(*points[0])
                for point in points[1:]:
                    path.lineTo(*point)
                painter.drawPath(path)
            if name == "about":
                painter.drawEllipse(2, 2, 20, 20)
            elif name == "search":
                painter.drawEllipse(3, 3, 13, 13)
            elif name == "quit":
                painter.drawArc(3, 3, 18, 18, 135 * 16, 270 * 16)
            elif name == "settings":
                gear = QPainterPath()
                for tooth in range(8):
                    for offset, radius in ((-22.5, 7.5), (-15, 7.5), (-11, 10),
                                           (11, 10), (15, 7.5), (22.5, 7.5)):
                        angle = radians(tooth * 45 - 90 + offset)
                        point = QPointF(12 + radius * cos(angle), 12 + radius * sin(angle))
                        if tooth == 0 and offset == -22.5:
                            gear.moveTo(point)
                        else:
                            gear.lineTo(point)
                gear.closeSubpath()
                painter.drawPath(gear)
                painter.drawEllipse(QRectF(8.5, 8.5, 7, 7))
            painter.end()
            icon.addPixmap(pixmap, mode, state)
    return icon


def app_pixmap(size: int = _DESIGN_SIZE, state: str = "running") -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(size / _DESIGN_SIZE, size / _DESIGN_SIZE)
    background = QLinearGradient(4, 4, 60, 60)
    background.setColorAt(0, QColor(35, 49, 66))
    background.setColorAt(1, QColor(23, 35, 48))
    painter.setBrush(background)
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(QRectF(4, 4, 56, 56), 10, 10)
    accent = STATE_COLORS.get(state, STATE_COLORS["stopped"])
    hue = max(0.0, accent.hsvHueF())
    saturation = accent.hsvSaturationF()
    tones = ((0.25, 1.0, 0.65, 0.95), (0.6, 0.94, 0.8, 0.92),
             (0.85, 0.85, 1.0, 0.84), (1.0, 0.72, 1.0, 0.61))

    def log_line(x: float, y: float, width: float, height: float, level: int) -> None:
        start_saturation, start_value, end_saturation, end_value = tones[level]
        gradient = QLinearGradient(x, y, x + width, y)
        gradient.setColorAt(0, QColor.fromHsvF(hue, saturation * start_saturation, start_value))
        gradient.setColorAt(1, QColor.fromHsvF(hue, saturation * end_saturation, end_value))
        painter.setBrush(gradient)
        painter.drawRoundedRect(QRectF(x, y, width, height), height / 2, height / 2)

    for level, (y, width) in enumerate(((15, 37), (23.5, 20), (31.5, 17), (39.5, 17))):
        log_line(11, y, width, 5.5, level)

    lens = QLinearGradient(35, 24, 52, 47)
    for position, color in (
        (0, "#ff80c8"), (0.18, "#ff80ad"), (0.32, "#ffb572"),
        (0.44, "#f7e978"), (0.57, "#80e5a2"), (0.70, "#54d3ee"),
        (0.77, "#6787ff"), (0.86, "#a88bff"), (1, "#c0a5ff"),
    ):
        tone = QColor(color)
        tone.setHsvF(tone.hsvHueF(), min(1.0, tone.hsvSaturationF() * 1.15), tone.valueF())
        lens.setColorAt(position, tone)
    painter.setPen(QPen(QBrush(lens), 5, Qt.SolidLine, Qt.RoundCap))
    painter.drawLine(QPointF(51.3, 44), QPointF(56.2, 49))
    painter.setPen(Qt.NoPen)
    painter.setBrush(background)
    painter.drawEllipse(QRectF(32, 24.5, 22, 22))
    log_line(35.5, 30.5, 12, 4.5, 1)
    log_line(35, 37.5, 11, 4.5, 2)
    painter.setBrush(Qt.NoBrush)
    painter.setPen(QPen(QBrush(lens), 2.5))
    painter.drawEllipse(QRectF(32, 24.5, 22, 22))
    painter.end()
    return pixmap


def app_icon(state: str = "running") -> QIcon:
    icon = QIcon()
    for size in ICO_SIZES:
        icon.addPixmap(app_pixmap(size, state))
    return icon


def app_ico_bytes(sizes: tuple[int, ...] = ICO_SIZES) -> bytes:
    """Multi-resolution Windows .ico (PNG-compressed entries) for the packaged executable."""
    images = []
    for size in sizes:
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        app_pixmap(size).save(buffer, "PNG")
        images.append((size, bytes(buffer.data())))
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = len(header) + 16 * len(images)
    directory, data = b"", b""
    for size, png in images:
        dim = 0 if size >= 256 else size  # 0 means 256 in the ICO directory
        directory += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png), offset + len(data))
        data += png
    return header + directory + data

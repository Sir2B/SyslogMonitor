"""Custom title bar that replaces the Windows caption while keeping resize and snap."""

from __future__ import annotations

import ctypes
import logging
import sys
from ctypes import wintypes

from PySide6.QtCore import QEvent, QMargins, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QAbstractButton, QAbstractScrollArea, QAbstractSlider, QAbstractSpinBox, QApplication, QComboBox,
    QHBoxLayout, QLineEdit, QMainWindow, QToolButton, QWidget,
)

from syslog_monitor.i18n import tr
from syslog_monitor.ui.icons import navigation_icon

log = logging.getLogger(__name__)

BORDER = 6
HTCAPTION = 2
HTLEFT = 10
HTRIGHT = 11
HTTOP = 12
HTTOPLEFT = 13
HTTOPRIGHT = 14
HTBOTTOM = 15
HTBOTTOMLEFT = 16
HTBOTTOMRIGHT = 17
WM_NCCALCSIZE = 0x0083
WM_NCHITTEST = 0x0084
_WINDOWS_MSG = b"windows_generic_MSG"


class _RECT(ctypes.Structure):
    _fields_ = (
        ("left", ctypes.c_long), ("top", ctypes.c_long),
        ("right", ctypes.c_long), ("bottom", ctypes.c_long),
    )


class _WINDOWPOS(ctypes.Structure):
    _fields_ = (
        ("hwnd", ctypes.c_void_p), ("hwndInsertAfter", ctypes.c_void_p),
        ("x", ctypes.c_int), ("y", ctypes.c_int), ("cx", ctypes.c_int), ("cy", ctypes.c_int),
        ("flags", ctypes.c_uint),
    )


class _NCCALCSIZE_PARAMS(ctypes.Structure):
    _fields_ = (("rgrc", _RECT * 3), ("lppos", ctypes.POINTER(_WINDOWPOS)))


class _MONITORINFO(ctypes.Structure):
    _fields_ = (("cbSize", ctypes.c_ulong), ("rcMonitor", _RECT), ("rcWork", _RECT),
                ("dwFlags", ctypes.c_ulong))


class CaptionButton(QToolButton):
    def __init__(self, kind: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.kind = kind
        self._sized = False
        self.setObjectName("windowCloseButton" if kind == "close" else f"window{kind.title()}Button")
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.ArrowCursor)
        self._apply_icon()

    def _apply_icon(self) -> None:
        self.setIcon(navigation_icon(self.kind, self.palette()))
        side = max(18, self.fontMetrics().height() + 2)
        self.setIconSize(QSize(side, side))
        if not self._sized:
            self.setFixedSize(side + 14, side + 10)
            self._sized = True

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.FontChange, QEvent.PaletteChange, QEvent.StyleChange):
            self._apply_icon()


class TitleBar(QWidget):
    """Drag region and window buttons, shown above the pages (the sidebar keeps the full height)."""

    def __init__(self, window: QMainWindow) -> None:
        super().__init__(window)
        self._window = window
        self._drag_offset: QPoint | None = None
        self.setObjectName("windowTitleBar")
        self.setStyleSheet(
            "QWidget#windowTitleBar { background: palette(window); border: none; }"
            "QWidget#windowTitleBar > QToolButton { border: none; background: transparent; "
            "border-radius: 6px; padding: 2px; }"
            "QWidget#windowTitleBar > QToolButton:hover { background: palette(midlight); }"
            "QWidget#windowTitleBar > QToolButton#windowCloseButton:hover { background: #c42b1c; }"
            "QWidget#windowTitleBar > QToolButton::menu-indicator { image: none; width: 0; }")
        self.minimize_button = CaptionButton("minimize", self)
        self.maximize_button = CaptionButton("maximize", self)
        self.close_button = CaptionButton("close", self)
        self.minimize_button.clicked.connect(lambda: self._window.showMinimized())
        self.maximize_button.clicked.connect(self._toggle_maximized)
        self.close_button.clicked.connect(lambda: self._window.close())
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 2, 4, 1)
        layout.setSpacing(2)
        self.drag_gutter = QWidget(self)
        self.drag_gutter.setObjectName("windowDragGutter")
        self.drag_gutter.setMinimumWidth(28)
        self.drag_gutter.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.drag_gutter, 1)
        layout.addWidget(self.minimize_button, 0, Qt.AlignTop)
        layout.addWidget(self.maximize_button, 0, Qt.AlignTop)
        layout.addWidget(self.close_button, 0, Qt.AlignTop)
        self._refresh_buttons()
        window.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:
        if watched is self._window and event.type() == QEvent.WindowStateChange:
            self._refresh_buttons()
        elif event.type() in (QEvent.Show, QEvent.Hide) and watched is not self._window:
            self._sync_gutter()
        return super().eventFilter(watched, event)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.FontChange, QEvent.PaletteChange):
            self._sync_tools()

    def add_tool(self, button: QToolButton) -> None:
        """Place an existing tool button immediately left of the window buttons."""
        button.setParent(self)
        button.setAutoRaise(True)
        button.setFocusPolicy(Qt.NoFocus)
        button.setCursor(Qt.ArrowCursor)
        self.layout().insertWidget(self.layout().count() - 3, button, 0, Qt.AlignTop)
        self._sync_tools()

    def place_leading(self, widget: QWidget) -> None:
        """Put page tools on the left of the caption row so they sit beside the window buttons."""
        widget.setParent(self)
        widget.installEventFilter(self)
        self.layout().insertWidget(0, widget, 1, Qt.AlignTop)
        self._sync_gutter()

    def _sync_gutter(self) -> None:
        layout = self.layout()
        gutter = layout.indexOf(self.drag_gutter)
        leading = layout.itemAt(0).widget() if layout.count() else None
        tools_visible = leading is not None and leading is not self.drag_gutter and leading.isVisible()
        if gutter >= 0:
            layout.setStretch(gutter, 0 if tools_visible else 1)

    def _sync_tools(self) -> None:
        side = max(18, self.fontMetrics().height() + 2)
        caption = (self.minimize_button, self.maximize_button, self.close_button)
        for button in self.findChildren(QToolButton):
            if button.parentWidget() is not self or button in caption:
                continue
            button.setIconSize(QSize(side, side))
            button.setFixedSize(self.minimize_button.size())

    def _refresh_buttons(self) -> None:
        maximized = self._window.isMaximized()
        # The thick frame hangs off every screen edge while maximized. Inset the whole window,
        # including the status bar — a top-only margin left the other edges clipped.
        inset = _maximized_inset() if maximized else 0
        margins = QMargins(inset, inset, inset, inset)
        if self._window.contentsMargins() != margins:
            self._window.setContentsMargins(margins)
        shell = self._window.centralWidget()
        layout = shell.layout() if shell is not None else None
        if layout is not None and layout.contentsMargins().top() != 0:
            current = layout.contentsMargins()
            layout.setContentsMargins(current.left(), 0, current.right(), current.bottom())
        self.maximize_button.kind = "restore" if maximized else "maximize"
        self.maximize_button._apply_icon()
        self.minimize_button.setToolTip(tr("Minimize window"))
        self.minimize_button.setAccessibleName(tr("Minimize window"))
        restore = tr("Restore") if maximized else tr("Maximize")
        self.maximize_button.setToolTip(restore)
        self.maximize_button.setAccessibleName(restore)
        self.close_button.setToolTip(tr("Close"))
        self.close_button.setAccessibleName(tr("Close"))
        self.setToolTip(tr("Drag to move the window. Double-click to maximize or restore."))

    def _toggle_maximized(self) -> None:
        if self._window.isMaximized():
            self._window.showNormal()
        else:
            self._window.showMaximized()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton and self.childAt(event.position().toPoint()) is None:
            self._drag_offset = event.globalPosition().toPoint() - self._window.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            if self._window.isMaximized():
                ratio = event.position().x() / max(1, self.width())
                self._window.showNormal()
                width = self._window.width()
                top_left = event.globalPosition().toPoint() - QPoint(round(width * ratio), event.position().y())
                self._drag_offset = event.globalPosition().toPoint() - top_left
            self._window.move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton and self.childAt(event.position().toPoint()) is None:
            self._toggle_maximized()
        super().mouseDoubleClickEvent(event)


_INTERACTIVE = (QAbstractButton, QLineEdit, QComboBox, QAbstractSpinBox, QAbstractSlider, QAbstractScrollArea)


def _blocks_caption(window: QMainWindow, local: QPoint) -> bool:
    widget = window.childAt(local)
    while widget is not None and widget is not window:
        if isinstance(widget, _INTERACTIVE):
            return True
        widget = widget.parentWidget()
    return False


def caption_hit(window: QMainWindow, local: QPoint) -> int | None:
    """Windows hit-test for resize borders and the custom title bar. None means the client area."""
    rect = window.rect()
    if not rect.contains(local):
        return None
    bar = getattr(window, "title_bar", None)
    on_bar = False
    if isinstance(bar, TitleBar):
        on_bar = QRect(bar.mapTo(window, QPoint(0, 0)), bar.size()).contains(local)
        if on_bar and _blocks_caption(window, local):
            return None
    if not window.isMaximized():
        left = local.x() < BORDER
        right = local.x() >= rect.width() - BORDER
        top = local.y() < BORDER
        bottom = local.y() >= rect.height() - BORDER
        if top and left:
            return HTTOPLEFT
        if top and right:
            return HTTOPRIGHT
        if bottom and left:
            return HTBOTTOMLEFT
        if bottom and right:
            return HTBOTTOMRIGHT
        if left:
            return HTLEFT
        if right:
            return HTRIGHT
        if top:
            return HTTOP
        if bottom:
            return HTBOTTOM
    if on_bar:
        return HTCAPTION
    return None


def handle_native_event(window: QMainWindow, event_type, message) -> tuple[bool, int]:
    if sys.platform != "win32" or bytes(event_type) != _WINDOWS_MSG:
        return False, 0
    # Do not call winId() here: creating a handle inside the window procedure crashes.
    try:
        msg = wintypes.MSG.from_address(int(message))
        if msg.message == WM_NCHITTEST:
            x = ctypes.c_short(msg.lParam & 0xFFFF).value
            y = ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value
            ratio = window.devicePixelRatio() or 1
            local = window.mapFromGlobal(QPoint(round(x / ratio), round(y / ratio)))
            hit = caption_hit(window, local)
            return (True, hit) if hit is not None else (False, 0)
        if msg.message == WM_NCCALCSIZE and msg.wParam and not window.isMinimized():
            _fit_maximized_work_area(msg.hwnd, msg.lParam, window.isMaximized())
            return True, 0
    except Exception:
        log.exception("Could not handle native window event")
        return False, 0
    return False, 0


def _maximized_inset() -> int:
    """Pixels the thick frame hangs off-screen while maximized; keep the caption below that."""
    if sys.platform != "win32":
        return 8
    return int(ctypes.windll.user32.GetSystemMetrics(33) + ctypes.windll.user32.GetSystemMetrics(92))


def _real_windows_hwnd(window: QMainWindow) -> int | None:
    app = QApplication.instance()
    if sys.platform != "win32" or app is None or app.platformName() != "windows":
        return None
    return int(window.winId())


def enable_native_frame(window: QMainWindow) -> None:
    """Keep a thick frame (resize, snap, shadow) after the caption has been removed."""
    if getattr(window, "_native_frame_ready", False):
        return
    hwnd = _real_windows_hwnd(window)
    if hwnd is None:
        return
    style = ctypes.windll.user32.GetWindowLongW(hwnd, -16)
    style |= 0x00C00000 | 0x00040000 | 0x00020000 | 0x00010000 | 0x00080000
    ctypes.windll.user32.SetWindowLongW(hwnd, -16, style)

    class _MARGINS(ctypes.Structure):
        _fields_ = (("cxLeftWidth", ctypes.c_int), ("cxRightWidth", ctypes.c_int),
                    ("cyTopHeight", ctypes.c_int), ("cyBottomHeight", ctypes.c_int))

    ctypes.windll.dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(_MARGINS(1, 1, 1, 1)))
    # Apply the restored thick frame without moving the window.
    ctypes.windll.user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0002 | 0x0001 | 0x0004 | 0x0020)
    window._native_frame_ready = True


def _fit_maximized_work_area(hwnd: int, lparam: int, maximized: bool) -> None:
    if not maximized or not hwnd:
        return
    params = ctypes.cast(lparam, ctypes.POINTER(_NCCALCSIZE_PARAMS)).contents
    monitor = ctypes.windll.user32.MonitorFromWindow(hwnd, 2)
    info = _MONITORINFO()
    info.cbSize = ctypes.sizeof(_MONITORINFO)
    if not ctypes.windll.user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return
    params.rgrc[0].left = info.rcWork.left
    params.rgrc[0].top = info.rcWork.top
    params.rgrc[0].right = info.rcWork.right
    params.rgrc[0].bottom = info.rcWork.bottom

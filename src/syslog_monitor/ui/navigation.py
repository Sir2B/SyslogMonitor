"""Compact, keyboard-accessible navigation rail."""

from PySide6.QtCore import QEasingCurve, QEvent, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QAction, QActionGroup, QIcon, QRegion
from PySide6.QtWidgets import (
    QScrollArea, QSizePolicy, QStyle, QStyleOptionToolButton, QStylePainter, QToolButton,
    QVBoxLayout, QWidget,
)

from syslog_monitor import APP_DISPLAY_NAME
from syslog_monitor.i18n import tr
from syslog_monitor.ui.icons import app_icon, navigation_icon


class NavigationButton(QToolButton):
    def __init__(self, *, icon_size: int | None = None, left_aligned: bool = False):
        super().__init__()
        self.expanded = False
        self._icon_size = icon_size
        self._left_aligned = left_aligned
        self._base_height = self.fontMetrics().height()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def sizeHint(self) -> QSize:
        scale = self.fontMetrics().height() / self._base_height
        height = max(round(44 * scale), self.iconSize().height() + round(16 * scale))
        if not self.expanded:
            return QSize(height, height)
        # Icon, gap and text fit exactly; the rail aligns all buttons to the widest one.
        text = self.text() or (self.defaultAction().text() if self.defaultAction() else "")
        width = self.iconSize().width() + self.fontMetrics().horizontalAdvance(text) + round(34 * scale)
        return QSize(width, height)

    def paintEvent(self, event) -> None:
        if not self.expanded:
            super().paintEvent(event)
            return
        option = QStyleOptionToolButton()
        self.initStyleOption(option)
        painter = QStylePainter(self)
        background = QStyleOptionToolButton(option)
        background.icon = QIcon()
        background.text = ""
        painter.drawComplexControl(QStyle.CC_ToolButton, background)
        scale = self.fontMetrics().height() / self._base_height
        gap = round(8 * scale)
        text_width = self.fontMetrics().horizontalAdvance(option.text)
        width = option.iconSize.width() + gap + text_width
        left = round(8 * scale) if self._left_aligned else (self.width() - width) // 2
        icon = QStyleOptionToolButton(option)
        icon.toolButtonStyle = Qt.ToolButtonIconOnly
        icon.text = ""
        icon.rect.setLeft(left)
        icon.rect.setWidth(option.iconSize.width())
        text = QStyleOptionToolButton(option)
        text.toolButtonStyle = Qt.ToolButtonTextOnly
        text.icon = QIcon()
        text.rect.setLeft(left + option.iconSize.width() + gap)
        text.rect.setWidth(text_width)
        icon.rect = QStyle.visualRect(self.layoutDirection(), self.rect(), icon.rect)
        text.rect = QStyle.visualRect(self.layoutDirection(), self.rect(), text.rect)
        painter.drawControl(QStyle.CE_ToolButtonLabel, icon)
        painter.drawControl(QStyle.CE_ToolButtonLabel, text)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.FontChange:
            self.update_icon_size()

    def update_icon_size(self) -> None:
        base_size = self._icon_size if self._icon_size is not None else (26 if self.expanded else 20)
        size = round(base_size * self.fontMetrics().height() / self._base_height)
        self.setIconSize(QSize(size, size))


class NavigationRail(QScrollArea):
    expanded_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.expanded = False
        self.buttons: dict[str, NavigationButton] = {}
        self.width_animation = QVariantAnimation(self)
        self.width_animation.setDuration(180)
        self.width_animation.setEasingCurve(QEasingCurve.InOutCubic)
        self.width_animation.valueChanged.connect(lambda value: self.setFixedWidth(int(value)))
        self.width_animation.finished.connect(self.finish_transition)
        self._group = QActionGroup(self)
        self._group.setExclusive(True)
        body = QWidget()
        self.setWidget(body)
        self._layout = QVBoxLayout(body)
        self._layout.setContentsMargins(6, 8, 6, 8)
        self._layout.setSpacing(6)
        self.mark = NavigationButton(icon_size=40, left_aligned=True)
        self.mark.setObjectName("appMark")
        self.mark.setIcon(app_icon())
        self.mark.setText(APP_DISPLAY_NAME)
        self.mark.setToolTip(APP_DISPLAY_NAME)
        self.mark.setAccessibleName(APP_DISPLAY_NAME)
        self.mark.setFocusPolicy(Qt.NoFocus)
        self.mark.setAutoRaise(True)
        self._layout.addWidget(self.mark)
        self.toggle = NavigationButton(left_aligned=True)
        self.toggle.clicked.connect(lambda: self.set_expanded(not self.expanded))
        self._layout.addWidget(self.toggle)
        self.set_expanded(False)
        self.setStyleSheet(
            "NavigationRail, NavigationRail > QWidget > QWidget { background: palette(alternate-base); }"
            "QToolButton { padding: 8px; border: 1px solid transparent; border-radius: 6px; }"
            "QToolButton:hover { background: palette(midlight); }"
            "QToolButton:checked { background: palette(highlight); color: palette(highlighted-text); }"
            "QToolButton#appMark:hover, QToolButton#appMark:pressed { background: transparent; }")

    def add_item(self, name: str, action: QAction,
                 *, page: bool = True) -> QToolButton:
        button = NavigationButton(left_aligned=True)
        button.setDefaultAction(action)
        button.setAccessibleName(action.text())
        if page:
            action.setCheckable(True)
            self._group.addAction(action)
        self.buttons[name] = button
        self._layout.addWidget(button)
        self._style_button(button)
        if name == "receive":
            action.toggled.connect(self._refresh_icons)
        self._refresh_icons()
        return button

    def _refresh_mark(self) -> None:
        self.mark.setIcon(app_icon())
        self._style_button(self.mark)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.PaletteChange, QEvent.FontChange) and hasattr(self, "mark"):
            self._refresh_mark()
        if event.type() == QEvent.PaletteChange and hasattr(self, "buttons"):
            self._refresh_icons()

    def _refresh_icons(self) -> None:
        self.toggle.setIcon(navigation_icon("collapse" if self.expanded else "expand", self.palette()))
        for name, button in self.buttons.items():
            icon = ("stop" if button.isChecked() else "start") if name == "receive" else name
            button.defaultAction().setIcon(navigation_icon(icon, self.palette()))

    def add_stretch(self) -> None:
        self._layout.addStretch(1)

    def sizeHint(self) -> QSize:
        size = self.widget().sizeHint()
        width = size.width()
        if size.height() > self.viewport().height() > 0:
            width += self.style().pixelMetric(QStyle.PM_ScrollBarExtent)
        return QSize(width, size.height())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if event.oldSize().height() != event.size().height():
            self.updateGeometry()  # the scrollbar may have appeared or disappeared
        # A stylesheet on this scroll area can let tall zoomed buttons paint past the rail
        # onto the status bar. The mask keeps every child inside the rail.
        if not self.rect().isEmpty():
            self.setMask(QRegion(self.rect()))

    def minimumSizeHint(self) -> QSize:
        return QSize(self.sizeHint().width(), 0)

    def _style_button(self, button: NavigationButton) -> None:
        button.expanded = self.expanded
        button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if self.expanded else Qt.ToolButtonIconOnly)
        button.update_icon_size()
        button.updateGeometry()

    def set_expanded(self, expanded: bool) -> None:
        changed = expanded != self.expanded
        start = self.width()
        self.width_animation.stop()
        self.expanded = expanded
        title = tr("Collapse sidebar") if expanded else tr("Expand sidebar")
        self.toggle.setText(title)
        self.toggle.setToolTip(title)
        self.toggle.setAccessibleName(title)
        self._style_button(self.mark)
        self._style_button(self.toggle)
        for button in self.buttons.values():
            self._style_button(button)
        self._refresh_icons()
        self._layout.invalidate()
        if changed and self.isVisible():
            self.setFixedWidth(start)
            self.width_animation.setStartValue(start)
            self.width_animation.setEndValue(self.sizeHint().width())
            self.width_animation.start()
        else:
            self.finish_transition()
        self.updateGeometry()
        self.expanded_changed.emit(expanded)

    def finish_transition(self) -> None:
        self.width_animation.stop()
        self.setMinimumWidth(0)
        self.setMaximumWidth(16777215)
        self.updateGeometry()

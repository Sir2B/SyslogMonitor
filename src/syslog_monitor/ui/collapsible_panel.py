"""Animated expansion without moving the panel's toggle button."""

from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QEvent, QPropertyAnimation, QSize, Qt, QVariantAnimation
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLayout, QSizePolicy, QToolButton, QVBoxLayout, QWidget

from syslog_monitor.i18n import tr


class CollapsiblePanel(QWidget):
    def __init__(self, content: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.content = content
        self.expanded = False
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSizeConstraint(QLayout.SetNoConstraint)
        layout.addWidget(content)
        self.animation = QPropertyAnimation(self, b"maximumHeight", self)
        self.animation.setDuration(180)
        self.animation.setEasingCurve(QEasingCurve.InOutCubic)
        self.animation.finished.connect(self.finish_transition)
        self.setMaximumHeight(0)
        content.hide()
        self.hide()

    def set_expanded(self, expanded: bool) -> None:
        if expanded == self.expanded:
            return
        start = self.height() if not self.isHidden() else 0
        self.animation.stop()
        self.expanded = expanded
        self.content.show()
        self.show()
        target = max(self.content.minimumHeight(), self.content.sizeHint().height()) if expanded else 0
        self.animation.setStartValue(start)
        self.animation.setEndValue(target)
        self.animation.start()

    def finish_transition(self) -> None:
        self.animation.stop()
        if self.expanded:
            self.setMaximumHeight(16777215)
        else:
            self.content.hide()
            self.hide()


class ExpandableTool(QFrame):
    def __init__(self, button: QToolButton, content: QWidget, color: str,
                 *, header_widget: QWidget | None = None) -> None:
        super().__init__()
        self.button = button
        self.header_widget = header_widget
        self._base_font_height = button.fontMetrics().height()
        self._summary_items: list[str] = []
        self._expanded_width = 0
        self.panel = CollapsiblePanel(content)
        self.setObjectName("expandable_tool")
        self.setStyleSheet(
            f"QFrame#expandable_tool {{ border: 1px solid {color}; border-radius: 5px; }}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 3, 4, 3)
        layout.setSpacing(3)
        layout.setAlignment(Qt.AlignTop)
        layout.setSizeConstraint(QLayout.SetNoConstraint)
        self.header = QHBoxLayout()
        self.header.setSpacing(4)
        self.header.addWidget(button, 0, Qt.AlignTop)
        self.summary = QToolButton(autoRaise=True)
        self.summary.setStyleSheet(f"QToolButton {{ color: {color}; text-align: left; }}")
        self.summary.clicked.connect(button.click)
        self.summary.hide()
        self.header.addWidget(self.summary, 0, Qt.AlignTop)
        self.more_button = QToolButton(autoRaise=True)
        self.more_button.setStyleSheet(
            f"QToolButton {{ color: {color}; border: 1px solid {color}; border-radius: 6px; "
            "padding: 0px 4px; font-weight: bold; }"
            "QToolButton:hover { background-color: palette(alternate-base); }")
        self.more_button.clicked.connect(button.click)
        self.more_button.hide()
        self.header.addWidget(self.more_button, 0, Qt.AlignTop)
        if header_widget is not None:
            header_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            self.header.addWidget(header_widget, 1)
        else:
            self.header.addStretch()
        layout.addLayout(self.header)
        layout.addWidget(self.panel)
        self.width_animation = QVariantAnimation(self)
        self.width_animation.setDuration(180)
        self.width_animation.setEasingCurve(QEasingCurve.InOutCubic)
        self.width_animation.valueChanged.connect(lambda value: self.setFixedWidth(int(value)))
        self.width_animation.finished.connect(self.finish_transition)
        self.finish_transition()

    def minimumSizeHint(self) -> QSize:
        height = self.button.sizeHint().height()
        if self.header_widget is not None:
            height = max(height, self.header_widget.sizeHint().height())
        margins = self.layout().contentsMargins()
        return QSize(self.collapsed_width(), height + margins.top() + margins.bottom() + 2 * self.frameWidth())

    def sizeHint(self) -> QSize:
        size = super().sizeHint()
        size.setWidth(self._expanded_width if self.panel.expanded else self.collapsed_width())
        return size

    def collapsed_width(self) -> int:
        margins = self.layout().contentsMargins()
        width = self.button.sizeHint().width() + margins.left() + margins.right() + 2 * self.frameWidth()
        if self._summary_items:
            width += self.summary.sizeHint().width() + self.header.spacing()
        if len(self._summary_items) > 3:
            width += self.more_button.sizeHint().width() + self.header.spacing()
        if self.header_widget is not None:
            scale = self.button.fontMetrics().height() / self._base_font_height
            width += round(220 * scale) + self.header.spacing()
        return width

    def set_summary(self, items: list[str]) -> None:
        text = "; ".join(items)
        self._summary_items = [" ".join(item.split()) for item in items]
        self.summary.setToolTip(text)
        self.summary.setAccessibleName(text)
        self._update_summary()
        if self.width_animation.state() == QAbstractAnimation.Stopped:
            self.finish_transition()

    def _update_summary(self) -> None:
        scale = self.button.fontMetrics().height() / self._base_font_height
        width = round((110 if len(self._summary_items) == 1 else 72) * scale)
        items = [self.summary.fontMetrics().elidedText(item, Qt.ElideRight, width)
                 for item in self._summary_items[:3]]
        self.summary.setText("; ".join(items))
        self.summary.setVisible(bool(self._summary_items) and not self.panel.expanded)
        remaining = max(0, len(self._summary_items) - 3)
        self.more_button.setText(f"+{remaining}" if remaining else "")
        description = (tr("Show 1 more active entry") if remaining == 1
                       else tr("Show {count} more active entries", count=remaining))
        self.more_button.setToolTip(description if remaining else "")
        self.more_button.setAccessibleName(description if remaining else "")
        self.more_button.setVisible(remaining > 0 and not self.panel.expanded)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.FontChange and hasattr(self, "width_animation"):
            self._update_summary()
            if self.width_animation.state() == QAbstractAnimation.Stopped:
                self.finish_transition()

    def animate_to(self, expanded: bool, width: int) -> None:
        if not expanded and not self.panel.expanded:
            self.finish_transition()
            return
        if expanded == self.panel.expanded and width == self._expanded_width:
            return
        start = self.width()
        self.width_animation.stop()
        self._expanded_width = width
        self.panel.set_expanded(expanded)
        self._update_summary()
        self.width_animation.setStartValue(start)
        self.width_animation.setEndValue(width if expanded else self.collapsed_width())
        self.width_animation.start()

    def finish_transition(self) -> None:
        self.width_animation.stop()
        self._update_summary()
        self.setMinimumWidth(self.collapsed_width())
        self.setMaximumWidth(16777215 if self.panel.expanded else self.collapsed_width())
        self.updateGeometry()

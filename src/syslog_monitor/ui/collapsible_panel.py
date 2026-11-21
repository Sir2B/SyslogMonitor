"""Animated expansion without moving the panel's toggle button."""

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt, QVariantAnimation
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLayout, QSizePolicy, QToolButton, QVBoxLayout, QWidget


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
    def __init__(self, button: QToolButton, content: QWidget, color: str) -> None:
        super().__init__()
        self.button = button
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
        header = QHBoxLayout()
        header.addWidget(button)
        header.addStretch()
        layout.addLayout(header)
        layout.addWidget(self.panel)
        self.width_animation = QVariantAnimation(self)
        self.width_animation.setDuration(180)
        self.width_animation.setEasingCurve(QEasingCurve.InOutCubic)
        self.width_animation.valueChanged.connect(lambda value: self.setFixedWidth(int(value)))
        self.width_animation.finished.connect(self.finish_transition)
        self.finish_transition()

    def minimumSizeHint(self) -> QSize:
        return QSize(self.collapsed_width(), self.button.sizeHint().height() + 6)

    def sizeHint(self) -> QSize:
        size = super().sizeHint()
        size.setWidth(self._expanded_width if self.panel.expanded else self.collapsed_width())
        return size

    def collapsed_width(self) -> int:
        return self.button.sizeHint().width() + 8

    def animate_to(self, expanded: bool, width: int) -> None:
        if not expanded and not self.panel.expanded:
            self.finish_transition()
            return
        start = self.width()
        self.width_animation.stop()
        self._expanded_width = width
        self.panel.set_expanded(expanded)
        self.width_animation.setStartValue(start)
        self.width_animation.setEndValue(width if expanded else self.collapsed_width())
        self.width_animation.start()

    def finish_transition(self) -> None:
        self.width_animation.stop()
        self.setMinimumWidth(self.collapsed_width())
        self.setMaximumWidth(16777215 if self.panel.expanded else self.collapsed_width())
        self.updateGeometry()

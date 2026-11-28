"""Adapter-driven boot comparison UI, independent of the comparison engine.

Pass a service implementing ``BootCompareService`` to ``BootCompareDialog``.
Use ``BootCompareDialog(service, parent, embedded=True)`` for a sidebar page.
Call ``refresh(service=None)`` after changing database or boot marker; optionally
replace the adapter for a new database. Refresh invalidates results immediately,
and reloads device/start choices after any outstanding call finishes. Call
``shutdown()`` before disposing the page. It is idempotent and nonblocking.
``Choice.key`` is an opaque engine/device/start identifier; labels are supplied
by the adapter (for example hostname and boot timestamp). All three service
methods run off the GUI thread, serially per dialog. The adapter must open any
thread-affine database connections inside these methods, not reuse GUI-thread
connections. Return materialized sequences, not lazy database cursors.

``duration_seconds=0`` means the entire boot range; otherwise the engine should
compare [0, duration_seconds) relative to each selected boot. The adapter owns
normalization, matching and second-window ordering semantics. Common entries
are occurrence pairs, not deduplicated messages. Preserve original text and
relative milliseconds in each ``CompareMessage``. Supply ``signature`` to group
normalized equivalents in the frequency summary; None groups by original text.

Closing is nonblocking: an in-flight call finishes in the global Qt thread pool
and its result is discarded. Services should bound I/O timeouts. No engine API
or main-window integration is imposed by this module.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from typing import Callable, Protocol, Sequence

from PySide6.QtCore import (
    QAbstractTableModel, QModelIndex, QObject, QPoint, QRunnable, QSignalBlocker, Qt, QThreadPool, QTimer,
    Signal, Slot,
)
from PySide6.QtGui import QBrush, QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QMenu, QPlainTextEdit, QProgressBar, QPushButton,
    QSizePolicy, QSpinBox, QSplitter, QStyle, QStyledItemDelegate, QStyleOptionViewItem,
    QTableView, QTabWidget, QVBoxLayout, QWidget,
)

from syslog_monitor.i18n import tr
from syslog_monitor.boot_compare import BootCompare, normalize_message
from syslog_monitor.query import Cursor, EventRow
from syslog_monitor.ui.flow_layout import FlowLayout
from syslog_monitor.ui.formatting import format_ts
from syslog_monitor.ui.palette import is_dark


@dataclass(frozen=True)
class Choice:
    key: object
    label: str


@dataclass(frozen=True)
class CompareRequest:
    left_device: object
    left_boot: object
    right_device: object
    right_boot: object
    duration_seconds: int = 0
    ignore_numbers: bool = False
    reorder_seconds: int | None = None
    left_cursor: Cursor | None = None
    right_cursor: Cursor | None = None


@dataclass(frozen=True)
class CompareMessage:
    text: str
    relative_ms: int
    signature: str | None = None
    cursor: Cursor | None = None
    source_path: Path | None = None


@dataclass(frozen=True)
class ComparisonRow:
    left: CompareMessage | None
    right: CompareMessage | None


@dataclass(frozen=True)
class ComparisonResult:
    rows: Sequence[ComparisonRow] = ()

    @property
    def common(self) -> list[tuple[CompareMessage, CompareMessage]]:
        return [(row.left, row.right) for row in self.rows
                if row.left is not None and row.right is not None]

    @property
    def only_left(self) -> list[CompareMessage]:
        return [row.left for row in self.rows if row.left is not None and row.right is None]

    @property
    def only_right(self) -> list[CompareMessage]:
        return [row.right for row in self.rows if row.right is not None and row.left is None]


class BootCompareService(Protocol):
    def list_devices(self) -> Sequence[Choice]: ...

    def list_boots(self, device: object) -> Sequence[Choice]: ...

    def compare(self, request: CompareRequest) -> ComparisonResult: ...


class DatabaseBootCompareService:
    def __init__(self, path: Path, marker: str) -> None:
        self.path = path
        self.marker = marker

    def _core(self) -> BootCompare:
        return BootCompare(self.path, boot_marker=self.marker)

    def list_devices(self) -> Sequence[Choice]:
        core = self._core()
        cursor = None
        choices = []
        while True:
            page = core.list_devices(cursor=cursor)
            choices.extend(Choice(ip, ip) for ip in page.items)
            if page.next_cursor is None:
                return choices
            cursor = page.next_cursor

    def list_boots(self, device: object) -> Sequence[Choice]:
        if not isinstance(device, str):
            raise ValueError("Invalid device")
        core = self._core()
        cursor = None
        choices = []
        while True:
            page = core.list_boots(device, cursor=cursor)
            choices.extend(Choice(boot.id, f"{format_ts(boot.received_at)} · "
                                  f"{boot.hostname or boot.source_ip} · {boot.message}")
                           for boot in page.items)
            if page.next_cursor is None:
                return choices
            cursor = page.next_cursor

    def compare(self, request: CompareRequest) -> ComparisonResult:
        if type(request.left_boot) is not int or type(request.right_boot) is not int:
            raise ValueError("Invalid boot selection")
        if request.left_cursor is not None and request.right_cursor is not None:
            if request.left_cursor[1] != request.left_boot or request.right_cursor[1] != request.right_boot:
                raise ValueError("Selected event identity does not match")
            # Arbitrary positions do not depend on a configured boot marker.
            result = BootCompare(self.path).compare_from(
                request.left_cursor, request.right_cursor, duration_seconds=request.duration_seconds or None,
                ignore_numbers=request.ignore_numbers, reorder_seconds=request.reorder_seconds)
        elif request.left_cursor is None and request.right_cursor is None:
            result = self._core().compare(
                request.left_boot, request.right_boot, duration_seconds=request.duration_seconds or None,
                ignore_numbers=request.ignore_numbers, reorder_seconds=request.reorder_seconds)
        else:
            raise ValueError("Both selected event positions are required")
        if (result.left_boot.source_ip != request.left_device
                or result.right_boot.source_ip != request.right_device):
            raise ValueError("Selected log message no longer belongs to the selected device"
                             if request.left_cursor is not None
                             else "Selected boot no longer belongs to the selected device")

        def message(event):
            return CompareMessage(event.row.message, event.relative_ms,
                                  normalize_message(event.row.message, ignore_numbers=request.ignore_numbers),
                                  event.row.cursor, self.path)

        return ComparisonResult([
            ComparisonRow(message(entry.left) if entry.left is not None else None,
                          message(entry.right) if entry.right is not None else None)
            for entry in result.entries
        ])


class _Signals(QObject):
    finished = Signal(object, object)


class _Job(QRunnable):
    def __init__(self, operation: Callable[[], object]) -> None:
        super().__init__()
        self.operation = operation
        self.signals = _Signals()
        self.done = Event()

    def run(self) -> None:
        try:
            try:
                result = self.operation()
            except Exception as exc:
                self.signals.finished.emit(None, str(exc) or type(exc).__name__)
            else:
                self.signals.finished.emit(result, None)
        finally:
            self.done.set()


class _RowsModel(QAbstractTableModel):
    def __init__(self, headers: Sequence[str], parent: QObject) -> None:
        super().__init__(parent)
        self.headers = tuple(headers)
        self.rows: list[tuple[object, ...]] = []
        self.kinds: list[str] = []

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.headers)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> object:
        if index.isValid() and role in (Qt.DisplayRole, Qt.ToolTipRole):
            return str(self.rows[index.row()][index.column()])
        if index.isValid() and role == Qt.BackgroundRole and self.kinds:
            colors = {
                "red": ("#ffdfdf", "#633039"),
                "normalized": ("#fff1bd", "#665624"),
            }
            if kind := self.kinds[index.row()]:
                if kind == "missing":
                    return QBrush(QColor("#737373" if is_dark() else "#a0a0a0"), Qt.BDiagPattern)
                return QColor(colors[kind][int(is_dark())])
        return None

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: int = Qt.DisplayRole) -> object:
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.headers[section]
        return None

    def replace(self, rows: list[tuple[object, ...]], kinds: list[str] | None = None) -> None:
        self.beginResetModel()
        self.rows = rows
        self.kinds = kinds or []
        self.endResetModel()


class _ComparisonDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index) -> None:
        selected = bool(option.state & QStyle.State_Selected)
        if not selected or index.data(Qt.BackgroundRole) is None:
            super().paint(painter, option, index)
            return
        plain = QStyleOptionViewItem(option)
        plain.state &= ~QStyle.State_Selected
        super().paint(painter, plain, index)
        painter.save()
        painter.setPen(QPen(option.palette.highlight().color(), 2))
        painter.drawLine(option.rect.topLeft(), option.rect.topRight())
        painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
        painter.restore()


class _DifferenceMap(QWidget):
    row_clicked = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self.setFixedWidth(26)
        self.setMinimumHeight(40)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(tr("Difference overview"))
        self.setToolTip(tr("Red: unmatched messages. Yellow: matching messages with different original text. "
                           "Click a marker lane to jump to a difference."))
        self._count = 0
        self._red: tuple[int, ...] = ()
        self._yellow: tuple[int, ...] = ()
        self._selected: int | None = None
        self._cached_height = -1
        self._pixels: tuple[set[int], set[int]] = (set(), set())

    def set_rows(self, kinds: Sequence[str]) -> None:
        self._count = len(kinds)
        self._red = tuple(i for i, kind in enumerate(kinds) if kind == "red")
        self._yellow = tuple(i for i, kind in enumerate(kinds) if kind == "normalized")
        self._selected = None
        self._cached_height = -1
        self.update()

    def set_selected(self, row: int) -> None:
        self._selected = row
        self.update()

    def _y(self, row: int) -> int:
        return 2 + round(row * max(0, self.height() - 5) / max(1, self._count - 1))

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.palette().base())
        painter.setPen(self.palette().mid().color())
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        if self._cached_height != self.height():
            self._pixels = ({self._y(row) for row in self._red},
                            {self._y(row) for row in self._yellow})
            self._cached_height = self.height()
        for pixels, x, color in ((self._pixels[0], 2, QColor("#d62728")),
                                 (self._pixels[1], 13, QColor("#e6a000"))):
            for y in pixels:
                painter.fillRect(x, y, 10, 2, color)
        if self._selected is not None and self._count:
            painter.setPen(QPen(self.palette().highlight().color(), 1))
            y = self._y(self._selected)
            painter.drawLine(0, y - 2, 0, y + 2)
            painter.drawLine(self.width() - 1, y - 2, self.width() - 1, y + 2)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.LeftButton or not self._count:
            return
        rows = self._red if event.position().x() < self.width() / 2 else self._yellow
        if not rows:
            return
        position = min(max(event.position().y() - 2, 0), max(1, self.height() - 5))
        target = round(position * (self._count - 1) / max(1, self.height() - 5))
        index = bisect_left(rows, target)
        choices = rows[max(0, index - 1):min(len(rows), index + 1)]
        self.row_clicked.emit(min(choices, key=lambda row: abs(row - target)))


def _relative(ms: int) -> str:
    sign = "+" if ms >= 0 else "−"
    seconds, millis = divmod(abs(ms), 1000)
    return f"{sign}{seconds}.{millis:03d} s"


def _initial_choices(service: BootCompareService) -> tuple[list[Choice], list[Choice]]:
    devices = list(service.list_devices())
    boots = list(service.list_boots(devices[0].key)) if devices else []
    return devices, boots


class BootCompareDialog(QDialog):
    """Two independent device/boot selectors and asynchronous result inspection."""

    open_log_requested = Signal(object)

    def __init__(self, service: BootCompareService, parent: QWidget | None = None,
                 *, embedded: bool = False) -> None:
        super().__init__(parent)
        self.service = service
        self._job: _Job | None = None
        self._completion: Callable[[object], None] | None = None
        self._closed = False
        self._refresh_pending = False
        self._loading_choices = True
        self._selected_rows: tuple[EventRow, EventRow] | None = None
        self._pending_selection = False
        self.result: ComparisonResult | None = None
        self._differences: dict[str, tuple[int, ...]] = {"red": (), "normalized": ()}
        if embedded:
            self.setWindowFlags(Qt.Widget)
        self.setWindowTitle(tr("Log comparison"))
        self.resize(1000, 720)
        layout = QVBoxLayout(self)
        self.choices_loading = QWidget()
        loading_layout = QHBoxLayout(self.choices_loading)
        loading_layout.setContentsMargins(0, 0, 0, 0)
        loading_layout.addWidget(QLabel(tr("Loading devices and boots…")))
        self.choices_indicator = QProgressBar()
        self.choices_indicator.setRange(0, 0)
        self.choices_indicator.setTextVisible(False)
        self.choices_indicator.setFixedSize(80, 10)
        self.choices_indicator.setAccessibleName(tr("Loading devices and boots…"))
        loading_layout.addWidget(self.choices_indicator)
        loading_layout.addStretch()
        layout.addWidget(self.choices_loading)
        self.selector_panel = QWidget()
        selectors = QHBoxLayout(self.selector_panel)
        selectors.setContentsMargins(0, 0, 0, 0)
        self.left_device, self.right_device = QComboBox(), QComboBox()
        self.left_boot, self.right_boot = QComboBox(), QComboBox()
        for title, device, boot in (
            ("Left", self.left_device, self.left_boot),
            ("Right", self.right_device, self.right_boot),
        ):
            group = QGroupBox(tr(title))
            form = QFormLayout(group)
            form.addRow(tr("Device:"), device)
            form.addRow(tr("Boot:"), boot)
            selectors.addWidget(group)
        layout.addWidget(self.selector_panel)
        self.selected_positions = QLabel()
        self.selected_positions.setTextFormat(Qt.PlainText)
        self.selected_positions.setWordWrap(True)
        self.selected_positions.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.selected_positions.hide()
        layout.addWidget(self.selected_positions)
        options = FlowLayout(horizontal_spacing=12, vertical_spacing=4)
        options.setContentsMargins(0, 0, 0, 0)
        self.duration = QSpinBox(minimum=0, maximum=2_147_483_647)
        self.duration.setSpecialValueText(tr("All"))
        self.duration.setSuffix(tr(" seconds"))
        self.duration.setToolTip(tr("Compare this many seconds from each start. 0 compares the entire available boot."))
        duration_group = QWidget()
        duration_layout = QHBoxLayout(duration_group)
        duration_layout.setContentsMargins(0, 0, 0, 0)
        duration_layout.addWidget(QLabel(tr("Duration:")))
        duration_layout.addWidget(self.duration)
        self.ignore_numbers = QCheckBox(tr("Ignore numbers"))
        self.ignore_numbers.setChecked(True)
        self.ignore_numbers.setToolTip(tr(
            "Numbers in message text are ignored, including numbers in addresses and identifiers."))
        self.tolerate_order = QCheckBox(tr("Tolerate reordered messages"))
        self.tolerate_order.setChecked(True)
        self.reorder_seconds = QSpinBox(minimum=1, maximum=3600, value=3)
        self.reorder_seconds.setToolTip(tr(
            "Reordered messages must be within this interval in both starts. "
            "Messages in the same order can occur at different relative times."))
        self.reorder_seconds.setSuffix(tr(" seconds"))
        order_group = QWidget()
        order_layout = QHBoxLayout(order_group)
        order_layout.setContentsMargins(0, 0, 0, 0)
        order_layout.addWidget(self.tolerate_order)
        order_layout.addWidget(self.reorder_seconds)
        self.reload_button = QPushButton(tr("Reload devices and boots"))
        self.compare_button = QPushButton(tr("Compare"))
        for widget in (duration_group, self.ignore_numbers, order_group, self.reload_button, self.compare_button):
            options.addWidget(widget)
        layout.addLayout(options)
        self.notice = QLabel(tr(
            "Only message text is compared; severity and application are not. "
            "Missing logs, logs truncated by retention, and a boot still in progress "
            "can affect comparison results. Matching is heuristic; very complex comparisons "
            "may require a shorter duration."
        ))
        self.notice.setWordWrap(True)
        layout.addWidget(self.notice)
        self.status = QLabel()
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        status_layout = QHBoxLayout()
        status_layout.addWidget(self.status, 1)
        self.busy_indicator = QProgressBar()
        self.busy_indicator.setRange(0, 0)
        self.busy_indicator.setTextVisible(False)
        self.busy_indicator.setFixedSize(80, 10)
        self.busy_indicator.setAccessibleName(tr("Loading"))
        self.busy_indicator.hide()
        status_layout.addWidget(self.busy_indicator)
        layout.addLayout(status_layout)
        splitter = QSplitter(Qt.Vertical)
        self.tabs = QTabWidget()
        comparison_page = QWidget()
        comparison_layout = QVBoxLayout(comparison_page)
        comparison_layout.setContentsMargins(0, 0, 0, 0)
        jump_layout = QHBoxLayout()
        self.next_red_button = QPushButton(tr("Next red difference"))
        self.next_yellow_button = QPushButton(tr("Next yellow difference"))
        self.next_red_button.setToolTip(tr("Jump to the next message present on only one side."))
        self.next_yellow_button.setToolTip(tr("Jump to the next normalized match with different original text."))
        self.next_red_button.clicked.connect(lambda: self._jump_next("red"))
        self.next_yellow_button.clicked.connect(lambda: self._jump_next("normalized"))
        jump_layout.addWidget(self.next_red_button)
        jump_layout.addWidget(self.next_yellow_button)
        jump_layout.addStretch()
        comparison_layout.addLayout(jump_layout)
        comparison_body = QHBoxLayout()
        comparison_body.setContentsMargins(0, 0, 0, 0)
        comparison = QSplitter(Qt.Horizontal)
        self.left_table = self._table(("Status", "Relative time", "Original text"))
        self.right_table = self._table(("Status", "Relative time", "Original text"))
        for title, table in (("Left", self.left_table), ("Right", self.right_table)):
            panel = QGroupBox(tr(title))
            panel_layout = QVBoxLayout(panel)
            panel_layout.addWidget(table)
            comparison.addWidget(panel)
            table.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
            table.setVerticalScrollMode(QAbstractItemView.ScrollPerItem)
            table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
            table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            table.setItemDelegate(_ComparisonDelegate(table))
            table.setContextMenuPolicy(Qt.CustomContextMenu)
            table.customContextMenuRequested.connect(
                lambda position, view=table: self._show_context_menu(view, position))
            table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
            table.setColumnWidth(1, 100)
            table.selectionModel().currentRowChanged.connect(
                lambda current, previous, view=table: self._select_comparison_row(view, current))
        self.left_table.verticalScrollBar().valueChanged.connect(self.right_table.verticalScrollBar().setValue)
        self.right_table.verticalScrollBar().valueChanged.connect(self.left_table.verticalScrollBar().setValue)
        self.difference_map = _DifferenceMap()
        self.difference_map.row_clicked.connect(self._jump_to)
        comparison_body.addWidget(comparison, 1)
        comparison_body.addWidget(self.difference_map)
        comparison_layout.addLayout(comparison_body, 1)
        self.tabs.addTab(comparison_page, tr("Comparison"))
        self.frequency_table = self._table((
            "Message example", "Left count", "Right count", "Left − right",
        ))
        self.frequency_table.selectionModel().currentRowChanged.connect(
            lambda current, previous: self._show_frequency_details(current))
        self.tabs.addTab(self.frequency_table, tr("Frequencies"))
        splitter.addWidget(self.tabs)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setPlaceholderText(tr("Select a row to inspect the full original text."))
        splitter.addWidget(self.details)
        splitter.setSizes([350, 120])
        layout.addWidget(splitter, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.button(QDialogButtonBox.Close).setText(tr("Close"))
        buttons.rejected.connect(self.reject)
        buttons.setVisible(not embedded)
        layout.addWidget(buttons)
        self._controls = (
            self.left_device, self.right_device, self.left_boot, self.right_boot,
            self.duration, self.ignore_numbers, self.tolerate_order,
        )
        self.left_device.currentIndexChanged.connect(lambda: self._device_changed("left"))
        self.right_device.currentIndexChanged.connect(lambda: self._device_changed("right"))
        self.duration.valueChanged.connect(self._invalidate)
        self.ignore_numbers.toggled.connect(self._invalidate)
        self.tolerate_order.toggled.connect(self._invalidate)
        self.reorder_seconds.valueChanged.connect(self._invalidate)
        self.left_boot.currentIndexChanged.connect(self._invalidate)
        self.right_boot.currentIndexChanged.connect(self._invalidate)
        self.reload_button.clicked.connect(self.reload)
        self.compare_button.clicked.connect(self.compare)
        self._enable_controls()
        QTimer.singleShot(0, self._load_initial)

    def _table(self, headers: Sequence[str]) -> QTableView:
        table = QTableView()
        table.setModel(_RowsModel([tr(text) for text in headers], table))
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setWordWrap(False)
        table.horizontalHeader().setStretchLastSection(True)
        return table

    def _select_comparison_row(self, table: QTableView, index: QModelIndex) -> None:
        if not index.isValid() or self.result is None:
            return
        other = self.right_table if table is self.left_table else self.left_table
        with QSignalBlocker(other.selectionModel()):
            other.setCurrentIndex(other.model().index(index.row(), 0))
        self.difference_map.set_selected(index.row())
        row = self.result.rows[index.row()]
        left = row.left.text if row.left is not None else tr("(missing)")
        right = row.right.text if row.right is not None else tr("(missing)")
        self.details.setPlainText(f"{tr('Left')}:\n{left}\n\n{tr('Right')}:\n{right}")

    def _show_context_menu(self, table: QTableView, position: QPoint) -> None:
        index = table.indexAt(position)
        if not index.isValid() or self.result is None:
            return
        row = self.result.rows[index.row()]
        message = row.left if table is self.left_table else row.right
        table.setCurrentIndex(index)
        menu = QMenu(table)
        menu.setAttribute(Qt.WA_DeleteOnClose)
        action = menu.addAction(tr("Go to original message"))
        action.setEnabled(message is not None and message.cursor is not None and message.source_path is not None)
        if message is not None and action.isEnabled():
            action.triggered.connect(lambda checked=False: self.open_log_requested.emit(message))
        menu.popup(table.viewport().mapToGlobal(position))

    def _jump_next(self, kind: str) -> None:
        rows = self._differences[kind]
        if not rows:
            return
        current = self.left_table.currentIndex().row()
        index = bisect_right(rows, current)
        self._jump_to(rows[index % len(rows)])

    @Slot(int)
    def _jump_to(self, row: int) -> None:
        if self.result is None or not 0 <= row < len(self.result.rows):
            return
        self.tabs.setCurrentIndex(0)
        index = self.left_table.model().index(row, 0)
        self.left_table.setCurrentIndex(index)
        self._select_comparison_row(self.left_table, index)
        self.left_table.scrollTo(index, QAbstractItemView.PositionAtCenter)

    def _show_frequency_details(self, index: QModelIndex) -> None:
        if not index.isValid():
            return
        model = self.frequency_table.model()
        self.details.setPlainText("\n\n".join(
            f"{header}: {value}" for header, value in zip(model.headers, model.rows[index.row()])))

    def _enable_controls(self) -> None:
        busy = self._job is not None or self._closed
        self.choices_loading.setVisible(self._loading_choices and not self._closed)
        self.busy_indicator.setVisible(self._job is not None and not self._closed)
        for control in self._controls:
            control.setEnabled(not busy)
        self.reorder_seconds.setEnabled(not busy and self.tolerate_order.isChecked())
        self.reload_button.setEnabled(not self._closed)
        self.compare_button.setEnabled(
            not busy and (self._selected_rows is not None or
                          (self.left_boot.currentIndex() >= 0 and self.right_boot.currentIndex() >= 0)))
        self.next_red_button.setEnabled(not busy and bool(self._differences["red"]))
        self.next_yellow_button.setEnabled(not busy and bool(self._differences["normalized"]))

    def _invalidate(self, *_args: object) -> None:
        self.result = None
        for table in (self.left_table, self.right_table, self.frequency_table):
            table.model().replace([])
        self._differences = {"red": (), "normalized": ()}
        self.difference_map.set_rows(())
        self.details.clear()
        self.status.setText(tr("Selected log positions ready to compare.") if self._selected_rows
                            else tr("Select two boots to compare."))
        self._enable_controls()

    def _start(self, operation: Callable[[], object], completion: Callable[[object], None],
               status: str) -> None:
        if self._closed or self._job is not None:
            return
        self._completion = completion
        self._job = _Job(operation)
        self._job.signals.finished.connect(self._finished)
        self.status.setText(tr(status))
        self._enable_controls()
        QThreadPool.globalInstance().start(self._job)

    @Slot(object, object)
    def _finished(self, result: object, error: object) -> None:
        completion = self._completion
        self._job = None
        self._completion = None
        if self._closed:
            return
        if self._pending_selection:
            self._pending_selection = False
            self._enable_controls()
            self.compare()
            return
        if self._refresh_pending:
            self._refresh_pending = False
            self.reload()
            return
        self._loading_choices = False
        try:
            if error is not None:
                raise RuntimeError(error)
            if completion is not None:
                completion(result)
        except Exception as exc:
            self._invalidate()
            self.status.setText(tr("Error: {error}", error=tr(str(exc)) or type(exc).__name__))
        self._enable_controls()

    @staticmethod
    def _fill(combo: QComboBox, choices: Sequence[Choice], selected: int = 0) -> None:
        combo.blockSignals(True)
        try:
            combo.clear()
            for choice in choices:
                combo.addItem(choice.label, choice)
            combo.setCurrentIndex(min(selected, len(choices) - 1))
        finally:
            combo.blockSignals(False)

    def reload(self) -> None:
        self.refresh()

    def _load_initial(self) -> None:
        if self._selected_rows is None and self._job is None:
            self.reload()

    def compare_selected(self, left: EventRow, right: EventRow) -> None:
        """Compare two selected log positions, superseding an outstanding job."""
        if self._closed:
            return
        self._selected_rows = (left, right)
        self._pending_selection = self._job is not None
        self._refresh_pending = False
        self._loading_choices = False
        self.selector_panel.hide()
        self.selected_positions.setText(
            tr("Selected log positions (0 seconds: until the end of each sender's data):") + "\n" +
            "\n".join(f"{tr(side)}: {format_ts(row.received_at)} · {row.source_ip} · "
                      f"{row.message.replace(chr(10), ' ')[:160]}"
                      for side, row in (("Left", left), ("Right", right))))
        self.selected_positions.show()
        self.reload_button.setText(tr("Choose system starts"))
        self.duration.setToolTip(tr(
            "Compare this many seconds from each selected message. 0 continues to the end of each sender's data."))
        self._invalidate()
        if self._pending_selection:
            self.status.setText(tr("Waiting for the previous operation…"))
        else:
            self.compare()

    def refresh(self, service: BootCompareService | None = None) -> None:
        """Reload after DB/marker changes, discarding outstanding results."""
        if self._closed:
            return
        if service is not None:
            self.service = service
        self._selected_rows = None
        self._pending_selection = False
        self.selected_positions.hide()
        self.selector_panel.show()
        self.reload_button.setText(tr("Reload devices and boots"))
        self.duration.setToolTip(tr(
            "Compare this many seconds from each start. 0 compares the entire available boot."))
        self._loading_choices = True
        self._invalidate()
        for combo in (self.left_device, self.right_device, self.left_boot, self.right_boot):
            self._fill(combo, [])
        self._enable_controls()
        if self._job is not None:
            self._refresh_pending = True
            self.status.setText(tr("Loading…"))
            return
        service = self.service
        self._start(lambda: _initial_choices(service), self._loaded, "Loading…")

    def _loaded(self, result: object) -> None:
        devices, boots = result
        for combo in (self.left_device, self.right_device):
            self._fill(combo, devices)
        self._fill(self.left_boot, boots)
        self._fill(self.right_boot, boots, 1)
        self._selection_status()

    def _selection_status(self) -> None:
        if self.left_device.count() == 0:
            text = "No devices available."
        elif self.left_boot.count() == 0 or self.right_boot.count() == 0:
            text = "No boots available for the selected device."
        else:
            text = "Select two boots to compare."
        self.status.setText(tr(text))

    def _device_changed(self, side: str) -> None:
        if self._job is not None or self._closed:
            return
        self._invalidate()
        device = getattr(self, f"{side}_device").currentData()
        boot = getattr(self, f"{side}_boot")
        self._fill(boot, [])
        if device is None:
            self._enable_controls()
            return
        service = self.service
        key = device.key
        def loaded(choices: object) -> None:
            self._fill(boot, choices)
            self._selection_status()
        self._loading_choices = True
        self._start(lambda: list(service.list_boots(key)), loaded, "Loading…")

    def compare(self) -> None:
        if self._closed or self._job is not None or not self.compare_button.isEnabled():
            return
        if self._selected_rows is not None:
            left, right = self._selected_rows
            request = CompareRequest(
                left.source_ip, left.id, right.source_ip, right.id,
                self.duration.value(), self.ignore_numbers.isChecked(),
                self.reorder_seconds.value() if self.tolerate_order.isChecked() else None,
                left.cursor, right.cursor)
        else:
            request = CompareRequest(
                self.left_device.currentData().key, self.left_boot.currentData().key,
                self.right_device.currentData().key, self.right_boot.currentData().key,
                self.duration.value(), self.ignore_numbers.isChecked(),
                self.reorder_seconds.value() if self.tolerate_order.isChecked() else None,
            )
        self._invalidate()
        service = self.service
        self._start(lambda: service.compare(request), self._display_result, "Comparing…")

    def _display_result(self, result: ComparisonResult) -> None:
        left_rows, right_rows, kinds, left_kinds, right_kinds = [], [], [], [], []
        left_counts: Counter[str] = Counter()
        right_counts: Counter[str] = Counter()
        examples: dict[str, str] = {}

        def count(counter: Counter[str], message: CompareMessage) -> None:
            key = message.text if message.signature is None else message.signature
            counter[key] += 1
            examples.setdefault(key, message.text)

        common_count = left_count = right_count = 0
        for row in result.rows:
            left, right = row.left, row.right
            if left is None and right is None:
                raise ValueError("A comparison row must contain at least one message")
            if left is None:
                kind, left_kind, right_kind = "red", "missing", "red"
                left_status, right_status = tr("Missing"), tr("Only right")
                right_count += 1
            elif right is None:
                kind, left_kind, right_kind = "red", "red", "missing"
                left_status, right_status = tr("Only left"), tr("Missing")
                left_count += 1
            else:
                kind = "" if left.text == right.text else "normalized"
                left_kind = right_kind = kind
                left_status = right_status = tr("Same") if not kind else tr("Match (normalized)")
                common_count += 1
            kinds.append(kind)
            left_kinds.append(left_kind)
            right_kinds.append(right_kind)
            for message, status, rows, counts in (
                (left, left_status, left_rows, left_counts),
                (right, right_status, right_rows, right_counts),
            ):
                if message is None:
                    rows.append((status, "", "—"))
                else:
                    rows.append((status, _relative(message.relative_ms), message.text))
                    count(counts, message)

        frequencies = [(examples[key], left_counts[key], right_counts[key], left_counts[key] - right_counts[key])
                       for key in sorted(left_counts.keys() | right_counts.keys())]
        self.left_table.model().replace(left_rows, left_kinds)
        self.right_table.model().replace(right_rows, right_kinds)
        self.frequency_table.model().replace(frequencies)
        self._differences = {
            "red": tuple(i for i, kind in enumerate(kinds) if kind == "red"),
            "normalized": tuple(i for i, kind in enumerate(kinds) if kind == "normalized"),
        }
        self.difference_map.set_rows(kinds)
        self.result = result
        self.tabs.setCurrentIndex(0)
        self.status.setText(tr("Common: {common} · Only left: {left} · Only right: {right}",
                                common=common_count, left=left_count, right=right_count))

    def shutdown(self, *, wait: bool = False) -> None:
        """Stop accepting work and optionally wait for the active database operation."""
        self._closed = True
        self._refresh_pending = False
        self._pending_selection = False
        self._enable_controls()
        if wait and self._job is not None:
            self._job.done.wait()

    def done(self, result: int) -> None:
        self.shutdown()
        super().done(result)

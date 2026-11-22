"""Message frequency analysis with deferred, model-backed presentation and bounded view sizing."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSize, Qt, QTimer
from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSpinBox,
    QStyle, QTableView, QVBoxLayout, QWidget,
)

from syslog_monitor.analysis import (
    DEFAULT_SIMILARITY, MIN_SIMILARITY, MODE_EXACT, MODE_NUMBERS, MODE_SIMILAR, FrequencyGroup, FrequencyReport,
)
from syslog_monitor.i18n import tr
from syslog_monitor.query import EventFilter, QueryRunner
from syslog_monitor.ui.formatting import format_count, format_ts
from syslog_monitor.ui.query_worker import QueryClient

COL_COUNT, COL_SHARE, COL_VARIANTS, COL_FIRST, COL_LAST, COL_MESSAGE = range(6)


class _FrequencyModel(QAbstractTableModel):
    """Formats analysis cells on demand instead of allocating an item for every cell."""

    def __init__(self, parent: QTableView) -> None:
        super().__init__(parent)
        self._view = parent
        self._report: FrequencyReport | None = None
        self._order: list[int] = []
        self._widths: dict[int, int] = {}
        self._hint_font = parent.font()

    def set_report(self, report: FrequencyReport, font: QFont | None = None,
                   widths: tuple[int, ...] = ()) -> None:
        self.beginResetModel()
        self._report = report
        self._order = list(range(len(report.groups)))
        self._widths = dict(enumerate(widths))
        self._hint_font = font if font is not None else self._view.font()
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._order)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else 6

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return tr(("Count", "Share", "Variants", "First", "Last", "Message")[section])
        if orientation == Qt.Horizontal and role == Qt.ToolTipRole and section == COL_VARIANTS:
            return tr("Number of different exact messages in this group")
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if role not in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.UserRole,
                        Qt.ItemDataRole.TextAlignmentRole, Qt.ItemDataRole.ToolTipRole,
                        Qt.ItemDataRole.SizeHintRole):
            return None
        report = self._report
        if not index.isValid() or report is None:
            return None
        group = report.groups[self._order[index.row()]]
        column = index.column()
        if role == Qt.ItemDataRole.SizeHintRole:
            return self._size_hint(column, report) if column < COL_MESSAGE else None
        if role == Qt.ItemDataRole.UserRole:
            return self._value(group, column, report.total)
        if role == Qt.ItemDataRole.DisplayRole:
            return self._display_value(group, column, report.total)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            alignment = Qt.AlignmentFlag.AlignRight if column < COL_FIRST else Qt.AlignmentFlag.AlignLeft
            return alignment | Qt.AlignmentFlag.AlignVCenter
        if role == Qt.ItemDataRole.ToolTipRole and column == COL_MESSAGE:
            tip = group.pattern if group.variants == 1 else tr(
                "{pattern}\n\nExample: {example}", pattern=group.pattern, example=group.example)
            if group.patterns > 1:
                tip = tr("Common: {common}", common=group.common) + "\n\n" + tip
                tip += "\n" + tr("{count} similar patterns", count=format_count(group.patterns))
            return tip
        return None

    @staticmethod
    def _display_value(group: FrequencyGroup, column: int, total: int) -> str:
        if column == COL_COUNT:
            return format_count(group.count)
        if column == COL_SHARE:
            share = group.count / total if total else 0.0
            return f"{share * 100:.1f} %"
        if column == COL_VARIANTS:
            return format_count(group.variants)
        if column in (COL_FIRST, COL_LAST):
            return format_ts(group.first_ms if column == COL_FIRST else group.last_ms)
        return group.label

    def _size_hint(self, column: int, report: FrequencyReport) -> QSize:
        font = self._view.font()
        if font != self._hint_font:
            self._widths.clear()
            self._hint_font = font
        metrics = self._view.fontMetrics()
        if column not in self._widths:
            self._widths[column] = self._column_width(report, column, metrics)
        padding = 2 * self._view.style().pixelMetric(QStyle.PixelMetric.PM_FocusFrameHMargin) + 2
        return QSize(self._widths[column] + padding, metrics.height())

    @classmethod
    def _column_width(cls, report: FrequencyReport, column: int, metrics: QFontMetrics,
                      yield_to_ui: bool = False) -> int:
        labels: set[str] = set()
        width = 0
        for row, group in enumerate(report.groups):
            label = cls._display_value(group, column, report.total)
            if label not in labels:
                labels.add(label)
                width = max(width, metrics.horizontalAdvance(label))
            if yield_to_ui and (row + 1) % 256 == 0:
                # Qt font calls repeatedly reacquire the GIL; let UI input run between batches.
                time.sleep(0.001)
        return width

    @classmethod
    def column_widths(cls, report: FrequencyReport, metrics: QFontMetrics) -> tuple[int, ...]:
        return tuple(cls._column_width(report, column, metrics, yield_to_ui=True)
                     for column in range(COL_MESSAGE))

    @staticmethod
    def _value(group: FrequencyGroup, column: int, total: int):
        share = group.count / total if total else 0.0
        return (group.count, share, group.variants, group.first_ms, group.last_ms, group.label)[column]

    def sort(self, column: int, order: Qt.SortOrder = Qt.AscendingOrder) -> None:
        report = self._report
        if report is None or column < 0:
            return
        self.layoutAboutToBeChanged.emit()
        persistent = self.persistentIndexList()
        source_rows = [self._order[index.row()] for index in persistent]
        self._order.sort(key=lambda row: self._value(report.groups[row], column, report.total),
                         reverse=order == Qt.DescendingOrder)
        positions = {row: position for position, row in enumerate(self._order)}
        self.changePersistentIndexList(
            persistent, [self.index(positions[row], index.column())
                         for row, index in zip(source_rows, persistent)])
        self.layoutChanged.emit()


class AnalysisPage(QWidget):
    def __init__(self, db_path: Path, filter_provider: Callable[[], EventFilter],
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Message analysis"))
        self._filter_provider = filter_provider
        self.queries = QueryClient(db_path, self)
        self.queries.error.connect(self._failed)
        self._request: int | None = None
        self.report: FrequencyReport | None = None
        self._render_pending = False
        self._report_font: QFont | None = None
        self._report_widths: tuple[int, ...] = ()

        self.mode = QComboBox()
        for label, value, tip in (
            (tr("Exact text"), MODE_EXACT, tr("Only identical messages are counted together.")),
            (tr("Ignore numbers"), MODE_NUMBERS,
             tr("Messages that differ only in numbers are counted together; numbers are shown as #.")),
            (tr("Similar texts"), MODE_SIMILAR,
             tr("Messages are counted together when their words match at least the chosen "
                "similarity.")),
        ):
            self.mode.addItem(label, value)
            self.mode.setItemData(self.mode.count() - 1, tip, Qt.ToolTipRole)
        self.mode.setCurrentIndex(self.mode.findData(MODE_NUMBERS))
        self.similarity = QSpinBox(minimum=round(MIN_SIMILARITY * 100), maximum=100,
                                   value=round(DEFAULT_SIMILARITY * 100), suffix=" %", singleStep=5)
        self.similarity.setToolTip(tr("Minimum share of matching words for similar texts"))
        self.similarity_label = QLabel(tr("Similarity:"))
        self.analyze_button = QPushButton(tr("Analyze"))
        self.analyze_button.setToolTip(tr("Count the messages again"))
        self.analyze_button.clicked.connect(self.analyze)
        self._debounce = QTimer(self, singleShot=True, interval=300)
        self._debounce.timeout.connect(self.analyze)
        self.mode.currentIndexChanged.connect(self._mode_changed)
        self.similarity.valueChanged.connect(lambda _value: self._debounce.start())

        controls = QHBoxLayout()
        controls.addWidget(QLabel(tr("Grouping:")))
        controls.addWidget(self.mode)
        controls.addWidget(self.similarity_label)
        controls.addWidget(self.similarity)
        controls.addWidget(self.analyze_button)
        controls.addStretch(1)

        hint = QLabel(tr("Uses the current filters and time range of the log view."))
        hint.setWordWrap(True)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.PlainText)

        self.table = QTableView()
        self._model = _FrequencyModel(self.table)
        self.table.setModel(self._model)
        self.table.setSortingEnabled(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setWordWrap(False)
        self.table.verticalHeader().hide()
        header = self.table.horizontalHeader()
        # The model supplies full-column widths; Qt only needs to inspect visible rows.
        header.setResizeContentsPrecision(0)
        for column in range(COL_MESSAGE):
            header.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(COL_MESSAGE, QHeaderView.Stretch)
        self.table.setMinimumHeight(240)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(controls)
        layout.addWidget(hint)
        layout.addWidget(self.summary)
        layout.addWidget(self.table, 1)
        self._mode_changed()
        self._debounce.stop()  # the owner starts the first analysis when the page is shown

    @property
    def busy(self) -> bool:
        return self.queries.is_pending(self._request)

    def _mode_changed(self) -> None:
        similar = self.mode.currentData() == MODE_SIMILAR
        self.similarity.setEnabled(similar)
        self.similarity_label.setEnabled(similar)
        self.table.setColumnHidden(COL_VARIANTS, self.mode.currentData() == MODE_EXACT)
        self._debounce.start()

    def analyze(self) -> None:
        self._debounce.stop()
        self.queries.new_generation()
        filters = self._filter_provider()
        mode = self.mode.currentData()
        similarity = self.similarity.value() / 100
        font = self.table.font()
        metrics = self.table.fontMetrics()

        def query(runner: QueryRunner) -> tuple[FrequencyReport, QFont, tuple[int, ...]]:
            report = runner.message_frequencies(filters, mode, similarity)
            return report, font, _FrequencyModel.column_widths(report, metrics)

        self.summary.setText(tr("Analyzing…"))
        self._request = self.queries.submit(query, self._show)

    def _show(self, result: tuple[FrequencyReport, QFont, tuple[int, ...]]) -> None:
        report, self._report_font, self._report_widths = result
        self._request = None
        self.report = report
        self._render_pending = True
        text = tr("{groups} groups from {total} messages",
                  groups=format_count(len(report.groups)), total=format_count(report.total))
        if report.truncated:
            text += " " + (tr("Similar texts were grouped from the {limit} most frequent patterns.",
                              limit=format_count(report.limit)) if report.mode == MODE_SIMILAR
                           else tr("Only the {limit} most frequent groups are shown.",
                                   limit=format_count(report.limit)))
        self.summary.setText(text)
        self._render_if_visible()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # Let the owner start its refresh before rendering a cached result.
        QTimer.singleShot(0, self._render_if_visible)

    def _render_if_visible(self) -> None:
        report = self.report
        if report is None or not self._render_pending or not self.isVisible() or self.busy:
            return
        self._render_pending = False
        self._model.set_report(report, self._report_font, self._report_widths)
        self.table.sortByColumn(COL_COUNT, Qt.DescendingOrder)

    def _failed(self, message: str) -> None:
        self._request = None
        self._render_if_visible()
        self.summary.setText(tr("Analysis failed: {error}", error=message))

    def shutdown(self) -> None:
        self._debounce.stop()
        self.queries.shutdown()

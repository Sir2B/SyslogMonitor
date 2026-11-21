"""Bounded sliding-window table model over the event list (oldest first).

The model never holds more than ``max_rows`` rows. Query batches arrive newest
first and are reversed for display; loading newer rows trims the oldest end.
"""

from __future__ import annotations

import csv
import io
from typing import Literal

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt
from PySide6.QtGui import QBrush, QColor

from syslog_monitor.events import SEVERITY_NAMES, SeverityClass, facility_name, severity_class, severity_name
from syslog_monitor.i18n import tr
from syslog_monitor.query import DEFAULT_HIGHLIGHT, Cursor, EventRow, HighlightRule, matching_highlight
from syslog_monitor.ui.formatting import format_ts
from syslog_monitor.ui.palette import highlight_text_color, is_dark

COLUMNS = ("Time", "Severity", "Facility", "Sender", "Host", "Application", "Message", "TimeDiff")
TIME_DIFF_COLUMN = 7
TIME_DIFF_TOOLTIP = (
    "Time since the immediately older loaded message in the filtered list, "
    "using the same timestamps as Time. Blank when no older comparison message is loaded."
)
TimeDiffFormat = Literal["duration", "milliseconds", "compact"]
MAX_MESSAGE_DISPLAY = 500
SEVERITY_CLASS_ROLE = Qt.UserRole + 1

ROW_BACKGROUND = {
    SeverityClass.ERROR: QColor(255, 220, 220),
    SeverityClass.WARNING: QColor(255, 240, 205),
    SeverityClass.UNKNOWN: QColor(236, 236, 240),
    SeverityClass.INFO: QColor(225, 239, 255),
    SeverityClass.DEBUG: QColor(242, 244, 246),
}
ROW_BACKGROUND_DARK = {
    SeverityClass.ERROR: QColor("#39232a"),
    SeverityClass.WARNING: QColor("#332c20"),
    SeverityClass.UNKNOWN: QColor("#25232c"),
    SeverityClass.INFO: QColor("#1c2733"),
    SeverityClass.DEBUG: QColor("#1e2228"),
}

_Index = QModelIndex | QPersistentModelIndex


class EventTableModel(QAbstractTableModel):
    def __init__(self, max_rows: int = 5000, parent=None) -> None:
        super().__init__(parent)
        self.max_rows = max_rows
        self._rows: list[EventRow] = []
        self.highlight_text = DEFAULT_HIGHLIGHT
        self.highlight_rules = (HighlightRule(DEFAULT_HIGHLIGHT),)
        self.has_older = False
        self.has_newer = False
        self.time_diff_format: TimeDiffFormat = "duration"
        self.newest_first = False

    # --- Qt model interface -------------------------------------------------
    def rowCount(self, parent: _Index = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: _Index = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(COLUMNS)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return tr(COLUMNS[section])
        if orientation == Qt.Horizontal and role == Qt.ToolTipRole and section == TIME_DIFF_COLUMN:
            return tr(TIME_DIFF_TOOLTIP)
        return None

    def data(self, index: _Index, role: int = Qt.DisplayRole):
        if not index.isValid():
            return None
        row = self._rows[index.row()]
        if role == Qt.DisplayRole:
            if index.column() == TIME_DIFF_COLUMN:
                return self._time_diff(index.row())
            return self._display(row, index.column())
        if role == Qt.TextAlignmentRole and index.column() == TIME_DIFF_COLUMN:
            return Qt.AlignRight | Qt.AlignVCenter
        if role == SEVERITY_CLASS_ROLE and index.column() == 1:
            severity = row.severity
            return int(severity_class(severity) if severity is not None and 0 <= severity < len(SEVERITY_NAMES)
                       else SeverityClass.UNKNOWN)
        if role in (Qt.BackgroundRole, Qt.ForegroundRole):
            rule = matching_highlight(row.message, self.highlight_rules)
            if rule:
                color = QColor(rule.color)
                return QBrush(color if role == Qt.BackgroundRole else highlight_text_color(color))
        if role in (Qt.BackgroundRole, Qt.ForegroundRole):
            dark = is_dark()
            if role == Qt.ForegroundRole and not dark:
                return None
            colors = ROW_BACKGROUND_DARK if dark else ROW_BACKGROUND
            color = colors[severity_class(row.severity)]
            return QBrush(color if role == Qt.BackgroundRole else highlight_text_color(color))
        if role == Qt.ToolTipRole:
            if index.column() == TIME_DIFF_COLUMN:
                value = self._time_diff(index.row())
                return f"{value}\n{tr(TIME_DIFF_TOOLTIP)}" if value else tr(TIME_DIFF_TOOLTIP)
            if index.column() == 1:
                return self._display(row, 1)
            if index.column() == 6:
                return row.message[:2000]
        return None

    @staticmethod
    def _display(row: EventRow, column: int) -> str:
        match column:
            case 0:
                return format_ts(row.received_at)
            case 1:
                return tr(severity_name(row.severity))
            case 2:
                return facility_name(row.facility)
            case 3:
                return row.source_ip
            case 4:
                return row.hostname or ""
            case 5:
                return f"{row.app_name}[{row.procid}]" if row.procid else (row.app_name or "")
            case _:
                text = row.message.replace("\r", " ").replace("\n", " ⏎ ")
                return text[:MAX_MESSAGE_DISPLAY]

    def set_highlight(self, text: str) -> None:
        self.set_highlight_rules((HighlightRule(text),))

    def set_highlight_rules(self, rules: tuple[HighlightRule, ...]) -> None:
        self.highlight_rules = rules
        self.highlight_text = ";".join(rule.text for rule in rules if rule.enabled)
        if self._rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self._rows) - 1, len(COLUMNS) - 1),
                                  [Qt.BackgroundRole, Qt.ForegroundRole])

    # --- window management --------------------------------------------------
    def copy_text(self, row_numbers: list[int], *, include_time_diff: bool = False) -> str:
        """TSV in table order, with full messages and quoted multiline fields."""
        output = io.StringIO(newline="")
        writer = csv.writer(output, delimiter="\t", lineterminator="\r\n")
        for i in sorted(set(row_numbers)):
            row = self.row_at(i)
            if row is not None:
                fields = [self._display(row, col) for col in range(6)] + [row.message]
                if include_time_diff:
                    fields.insert(1, self._time_diff(i))
                writer.writerow(fields)
        return output.getvalue()

    def _time_diff(self, row_number: int) -> str:
        older_index = row_number + 1 if self.newest_first else row_number - 1
        if not 0 <= older_index < len(self._rows):
            return ""
        milliseconds = self._rows[row_number].received_at - self._rows[older_index].received_at
        if self.time_diff_format == "milliseconds":
            return f"{milliseconds} ms"
        sign = "-" if milliseconds < 0 else ""
        remaining = abs(milliseconds)
        if self.time_diff_format == "compact":
            days, remaining = divmod(remaining, 86_400_000)
            hours, remaining = divmod(remaining, 3_600_000)
            minutes, remaining = divmod(remaining, 60_000)
            seconds, remaining = divmod(remaining, 1_000)
            clock = f"{minutes:02d}:{seconds:02d}.{remaining:03d}"
            if days:
                return f"{sign}{days} {hours:02d}:{clock}"
            if hours:
                return f"{sign}{hours}:{clock}"
            if minutes:
                return f"{sign}{minutes}:{seconds:02d}.{remaining:03d}"
            return f"{sign}{seconds}.{remaining:03d}"
        parts = []
        for unit, size in (("d", 86_400_000), ("h", 3_600_000), ("min", 60_000), ("s", 1_000)):
            value, remaining = divmod(remaining, size)
            if value:
                parts.append(f"{value} {unit}")
        if remaining or not parts:
            parts.append(f"{remaining} ms")
        return sign + " ".join(parts)

    def set_time_diff_format(self, value: TimeDiffFormat) -> None:
        if value not in ("duration", "milliseconds", "compact"):
            raise ValueError(f"Unknown TimeDiff format: {value}")
        if self.time_diff_format == value:
            return
        self.time_diff_format = value
        if self._rows:
            self.dataChanged.emit(self.index(0, TIME_DIFF_COLUMN),
                                  self.index(len(self._rows) - 1, TIME_DIFF_COLUMN),
                                  [Qt.DisplayRole, Qt.ToolTipRole])

    def row_at(self, i: int) -> EventRow | None:
        return self._rows[i] if 0 <= i < len(self._rows) else None

    def set_newest_first(self, newest_first: bool) -> None:
        if self.newest_first == newest_first:
            return
        self.beginResetModel()
        self.newest_first = newest_first
        self._rows.reverse()
        self.endResetModel()

    @property
    def top_cursor(self) -> Cursor | None:
        return self._rows[0].cursor if self._rows else None

    @property
    def bottom_cursor(self) -> Cursor | None:
        return self._rows[-1].cursor if self._rows else None

    def reset_rows(self, rows: list[EventRow], *, has_older: bool, has_newer: bool) -> None:
        self.beginResetModel()
        self._rows = list(rows[:self.max_rows] if self.newest_first else reversed(rows[:self.max_rows]))
        self.has_older = has_older or len(rows) > self.max_rows
        self.has_newer = has_newer
        self.endResetModel()

    def insert_newer(self, rows: list[EventRow]) -> int:
        """Insert a newest-first batch of newer rows at the bottom."""
        if not rows:
            return 0
        rows = rows[: self.max_rows]
        if self.newest_first:
            self.beginInsertRows(QModelIndex(), 0, len(rows) - 1)
            self._rows[:0] = rows
            self.endInsertRows()
            excess = len(self._rows) - self.max_rows
            if excess > 0:
                self.beginRemoveRows(QModelIndex(), self.max_rows, len(self._rows) - 1)
                del self._rows[self.max_rows:]
                self.endRemoveRows()
                self.has_older = True
                index = self.index(len(self._rows) - 1, TIME_DIFF_COLUMN)
                self.dataChanged.emit(index, index, [Qt.DisplayRole, Qt.ToolTipRole])
            return len(rows)
        start = len(self._rows)
        self.beginInsertRows(QModelIndex(), start, start + len(rows) - 1)
        self._rows.extend(reversed(rows))
        self.endInsertRows()
        excess = len(self._rows) - self.max_rows
        if excess > 0:
            self.beginRemoveRows(QModelIndex(), 0, excess - 1)
            del self._rows[:excess]
            self.endRemoveRows()
            self.has_older = True
            first = self.index(0, TIME_DIFF_COLUMN)
            self.dataChanged.emit(first, first, [Qt.DisplayRole, Qt.ToolTipRole])
        return len(rows)

    def insert_older(self, rows: list[EventRow]) -> int:
        """Insert a newest-first batch of older rows at the top; return newer rows trimmed."""
        if not rows:
            return 0
        rows = rows[: self.max_rows]
        if self.newest_first:
            start = len(self._rows)
            self.beginInsertRows(QModelIndex(), start, start + len(rows) - 1)
            self._rows.extend(rows)
            self.endInsertRows()
            excess = max(0, len(self._rows) - self.max_rows)
            if excess:
                self.beginRemoveRows(QModelIndex(), 0, excess - 1)
                del self._rows[:excess]
                self.endRemoveRows()
                self.has_newer = True
            previous = start - 1 - excess
            if previous >= 0:
                index = self.index(previous, TIME_DIFF_COLUMN)
                self.dataChanged.emit(index, index, [Qt.DisplayRole, Qt.ToolTipRole])
            return excess
        had_rows = bool(self._rows)
        self.beginInsertRows(QModelIndex(), 0, len(rows) - 1)
        self._rows[:0] = reversed(rows)
        self.endInsertRows()
        excess = max(0, len(self._rows) - self.max_rows)
        if excess > 0:
            self.beginRemoveRows(QModelIndex(), self.max_rows, len(self._rows) - 1)
            del self._rows[self.max_rows:]
            self.endRemoveRows()
            self.has_newer = True
        if had_rows and len(rows) < len(self._rows):
            index = self.index(len(rows), TIME_DIFF_COLUMN)
            self.dataChanged.emit(index, index, [Qt.DisplayRole, Qt.ToolTipRole])
        return excess

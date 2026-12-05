"""Rows shown in the message table: head reload, keyset paging, autoscroll and the newer banner."""

from __future__ import annotations

import time
from collections.abc import Callable

from PySide6.QtCore import QEvent, QItemSelectionModel, QObject, QTimer, Signal
from PySide6.QtWidgets import QAbstractItemView

from syslog_monitor.query import Cursor, EventFilter
from syslog_monitor.ui.event_model import EventTableModel
from syslog_monitor.ui.event_table import NEWER_COUNT_LIMIT, EventTable
from syslog_monitor.ui.query_worker import QueryClient

PAGE_SIZE = 500
MAX_ROWS = 5000
LIVE_FETCH_LIMIT = 1000
SCROLL_PREFETCH_ROWS = 50


def _now_ms() -> int:
    return time.time_ns() // 1_000_000


class LogView(QObject):
    """Keeps the table model in sync with storage.

    While following (autoscroll on), new rows appear at the selected end on every
    :meth:`tick`; otherwise the view stays put and the banner at that end counts
    what is newer. The owner reacts to :attr:`live_changed` (status, zoom, reload)
    and :attr:`reload_requested` (too far behind to catch up incrementally).
    """

    live_changed = Signal(bool)
    reload_requested = Signal()
    visible_range_changed = Signal()

    def __init__(self, table: EventTable, model: EventTableModel, queries: QueryClient,
                 list_filter: Callable[[], EventFilter], is_active: Callable[[], bool],
                 parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.table, self.model, self.queries = table, model, queries
        self._list_filter, self._is_active = list_filter, is_active
        self.live = True
        self._paused_at_ms = 0
        self._adjusting_scroll = False
        self._older_request: int | None = None
        self._newer_request: int | None = None
        self._live_request: int | None = None
        self._count_request: int | None = None
        self.banner = table.banner
        self._count_timer = QTimer(self, singleShot=True, interval=150)
        self._count_timer.timeout.connect(self._request_newer_count)
        self._visible_timer = QTimer(self, singleShot=True)
        self._visible_timer.timeout.connect(self.visible_range_changed)
        for signal in (model.modelReset, model.rowsInserted):
            signal.connect(lambda *_args: self._count_timer.start() if not self.live else None)
        for signal in (model.modelReset, model.rowsInserted, model.rowsRemoved,
                       table.verticalScrollBar().rangeChanged):
            signal.connect(lambda *_args: self._visible_timer.start(0))
        table.verticalScrollBar().valueChanged.connect(self._on_scroll)
        table.viewport().installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt naming
        if watched is self.table.viewport() and event.type() == QEvent.Resize:
            self._visible_timer.start(0)
        return super().eventFilter(watched, event)

    def shutdown(self) -> None:
        self._visible_timer.stop()
        self._count_timer.stop()

    # ------------------------------------------------------------- autoscroll
    def set_live(self, live: bool, *, notify: bool = True) -> None:
        if live == self.live:
            return
        self.live = live
        self.table.set_banner_visible(not live)
        if not live:
            self._paused_at_ms = _now_ms()
            self.banner.set_count(None)
            self._count_timer.start()
        if notify:
            self.live_changed.emit(live)

    def mark_seen(self) -> None:
        """Everything stored so far no longer counts as new in the banner."""
        self._paused_at_ms = _now_ms()

    def tick(self) -> None:
        if not self._is_active():
            return
        if not self.live:
            if not self.queries.is_pending(self._count_request):
                self._request_newer_count()
            return
        if self.queries.is_pending(self._live_request):
            return
        cursor = self.model.top_cursor if self.model.newest_first else self.model.bottom_cursor
        f = self._list_filter()
        if cursor is None:  # empty list: reload only once a matching row exists
            self._live_request = self.queries.submit(
                lambda r: r.count_newer(f, None, 1), self._reload_if_any)
            return
        self._live_request = self.queries.submit(
            lambda r: r.fetch_newer(f, cursor, LIVE_FETCH_LIMIT), self._apply_live)

    def _reload_if_any(self, count: int) -> None:
        if count and self.live and self.model.rowCount() == 0:  # the list may have been filled meanwhile
            self.reload_requested.emit()

    def _apply_live(self, rows) -> None:
        if not self.live:
            return
        if len(rows) >= LIVE_FETCH_LIMIT:
            self.reload_requested.emit()  # too far behind: start again from the newest rows
            return
        self._adjusting_scroll = True
        try:
            self.model.insert_newer(rows)
            self._scroll_to_latest()
        finally:
            self._adjusting_scroll = False
        self.visible_range_changed.emit()

    def _request_newer_count(self) -> None:
        if self.live:
            return
        if self.model.newest_first:
            row = self.model.row_at(self.table.rowAt(0))
            top = row.cursor if row else self.model.top_cursor
        else:
            last_index = self.table.rowAt(self.table.viewport().height() - 1)
            row = self.model.row_at(last_index if last_index >= 0 else self.model.rowCount() - 1)
            top = row.cursor if row else self.model.bottom_cursor
        since_pause: Cursor = (self._paused_at_ms, 0)
        new_cursor = since_pause if top is None else max(top, since_pause)
        f = self._list_filter()
        self._count_request = self.queries.submit(
            lambda r: (r.count_newer(f, top, NEWER_COUNT_LIMIT),
                       r.count_newer(f, new_cursor, NEWER_COUNT_LIMIT)),
            lambda counts: self.banner.set_count(*counts) if not self.live else None)

    # ---------------------------------------------------------------- loading
    def cancel(self) -> None:
        """Forget paging requests; call after ``queries.new_generation()``."""
        self._older_request = self._newer_request = self._live_request = None

    def load_head(self) -> None:
        f = self._list_filter()
        self.queries.submit(lambda r: r.fetch_older(f, None, PAGE_SIZE + 1), self._apply_head)

    def _apply_head(self, rows) -> None:
        self._adjusting_scroll = True
        try:
            self.model.reset_rows(rows[:PAGE_SIZE], has_older=len(rows) > PAGE_SIZE, has_newer=False)
            self._scroll_to_latest()
        finally:
            self._adjusting_scroll = False
        self.visible_range_changed.emit()

    def load_around(self, time_ms: int) -> None:
        f, before, after = self._list_filter(), PAGE_SIZE, PAGE_SIZE // 2
        self.queries.submit(lambda r: r.fetch_around(f, time_ms, before + 1, after + 1),
                            lambda result: self.show_context(result, before, after))

    def show_context(self, result, before: int = PAGE_SIZE, after: int = PAGE_SIZE // 2) -> None:
        """Show ``(newer, older)`` rows around an anchor and select it."""
        newer, older = result
        rows = newer[-after:] + older[:before]
        self._adjusting_scroll = True
        try:
            self.model.reset_rows(rows, has_older=len(older) > before, has_newer=len(newer) > after)
            anchor = len(newer[-after:]) if self.model.newest_first else max(0, len(rows) - 1 - len(newer[-after:]))
            if rows:
                self.table.selectRow(anchor)
                self.table.scrollTo(self.model.index(anchor, 0), QAbstractItemView.PositionAtCenter)
        finally:
            self._adjusting_scroll = False
        self.visible_range_changed.emit()

    def _on_scroll(self, value: int) -> None:
        if self._adjusting_scroll:
            return
        self.visible_range_changed.emit()
        if not self.live:
            self._count_timer.start()
        bar = self.table.verticalScrollBar()
        if self.live and (value > 0 if self.model.newest_first else value < bar.maximum()):
            self.set_live(False)  # user scrolled away: pause the live view
        near_older = (value >= bar.maximum() - SCROLL_PREFETCH_ROWS if self.model.newest_first
                      else value <= SCROLL_PREFETCH_ROWS)
        near_newer = (value <= SCROLL_PREFETCH_ROWS // 5 if self.model.newest_first
                      else value >= bar.maximum() - SCROLL_PREFETCH_ROWS // 5)
        if (near_older and self.model.has_older
                and not self.queries.is_pending(self._older_request)):
            self._request_older()
        if (near_newer and self.model.has_newer and not self.live
                and not self.queries.is_pending(self._newer_request)):
            self._request_newer()

    def _request_older(self) -> None:
        cursor = self.model.bottom_cursor if self.model.newest_first else self.model.top_cursor
        f = self._list_filter()
        if cursor is None:
            return
        self._older_request = self.queries.submit(
            lambda r: r.fetch_older(f, cursor, PAGE_SIZE + 1), self._apply_older)

    def _apply_older(self, rows) -> None:
        value = self.table.verticalScrollBar().value()
        self._adjusting_scroll = True
        try:
            removed = self.model.insert_older(rows[:PAGE_SIZE])
            self.model.has_older = len(rows) > PAGE_SIZE
            target = value - removed if self.model.newest_first else value + min(len(rows), PAGE_SIZE)
            self.table.verticalScrollBar().setValue(max(0, target))
        finally:
            self._adjusting_scroll = False
        self.visible_range_changed.emit()

    def _request_newer(self) -> None:
        cursor = self.model.top_cursor if self.model.newest_first else self.model.bottom_cursor
        f = self._list_filter()
        if cursor is None:
            return
        self._newer_request = self.queries.submit(
            lambda r: r.fetch_newer(f, cursor, PAGE_SIZE + 1), self._apply_newer)

    def _apply_newer(self, rows) -> None:
        has_more = len(rows) > PAGE_SIZE
        value = self.table.verticalScrollBar().value()
        before = self.model.rowCount()
        self._adjusting_scroll = True
        try:
            inserted = self.model.insert_newer(rows[-PAGE_SIZE:])  # the rows closest to the cursor
            self.model.has_newer = has_more
            removed = max(0, before + inserted - self.model.max_rows)
            target = value + inserted if self.model.newest_first else value - removed
            self.table.verticalScrollBar().setValue(max(0, target))
        finally:
            self._adjusting_scroll = False
        self.visible_range_changed.emit()

    def _scroll_to_latest(self) -> None:
        if self.model.newest_first:
            self.table.scrollToTop()
        else:
            self.table.scrollToBottom()

    def set_newest_first(self, value: bool) -> None:
        if value == self.model.newest_first:
            return
        selection = self.table.selectionModel()
        selected = {row.cursor for index in selection.selectedRows()
                    if (row := self.model.row_at(index.row())) is not None}
        current = self.model.row_at(selection.currentIndex().row())
        visible = self.model.row_at(self.table.rowAt(0))
        current_cursor = current.cursor if current else None
        visible_cursor = visible.cursor if visible else None
        self._adjusting_scroll = True
        try:
            self.model.set_newest_first(value)
            self.table.set_newest_first(value)
            for index in range(self.model.rowCount()):
                row = self.model.row_at(index)
                if row is None:
                    continue
                model_index = self.model.index(index, 0)
                if row.cursor in selected:
                    selection.select(model_index, QItemSelectionModel.Select | QItemSelectionModel.Rows)
                if row.cursor == current_cursor:
                    selection.setCurrentIndex(model_index, QItemSelectionModel.NoUpdate)
                if not self.live and row.cursor == visible_cursor:
                    self.table.scrollTo(model_index, QAbstractItemView.PositionAtTop)
            if self.live:
                self._scroll_to_latest()
        finally:
            self._adjusting_scroll = False
        self.visible_range_changed.emit()
        if not self.live:
            self._count_timer.start()

    def _scroll_to(self, value: int) -> None:
        self._adjusting_scroll = True
        try:
            self.table.verticalScrollBar().setValue(max(0, value))
        finally:
            self._adjusting_scroll = False
        self.visible_range_changed.emit()

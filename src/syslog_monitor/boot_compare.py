"""Read-only, snapshot-based comparison of boot logs or selected log positions.

Each operation sees its own SQLite snapshot. Boot IDs are event IDs; compare
revalidates them against the configured marker in its snapshot. Windows start
at the marker (inclusive) and end at the next marker (exclusive), ordered by
``(received_at, id)``. A duration limit is also exclusive.
Selected log positions instead continue through subsequent boots to the end of
each sender's data, unless a duration limit is given.
"""

from __future__ import annotations

import math
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Iterator

from syslog_monitor.config import DEFAULT_BOOT_MARKER
from syslog_monitor.matching import number_split
from syslog_monitor.query import Cursor, EventRow, highlight_sql, parse_highlights

_COLUMNS = "id, received_at, source_ip, facility, severity, hostname, app_name, procid, message, issues"
_TIMESTAMP = re.compile(
    r"(?<![\w])(?:"
    r"\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?"
    r"(?:[Zz]|[+-]\d{2}:?\d{2})?"
    r"|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}(?:[.,]\d+)?"
    r")(?![\w])",
    re.IGNORECASE,
)
_BATCH = 512
_MATCH_WORK_LIMIT = 10_000_000
_WORK_LIMIT_MESSAGE = (
    "Comparison is too complex for the current time range. "
    "Limit the duration and try again."
)


def normalize_message(message: str, *, ignore_numbers: bool = False) -> str:
    """Ignore embedded ISO 8601 and RFC 3164 timestamps, optionally numbers."""
    def literal(text: str) -> str:
        parts = number_split(text) if ignore_numbers else [text]
        return r"\N".join(part.replace("\\", "\\\\") for part in parts)

    result = []
    start = 0
    for match in _TIMESTAMP.finditer(message):
        before = message[start:match.start()]
        end = match.end()
        if match.start() == 0 or (match.start() > 0 and message[match.start() - 1].isspace()):
            while end < len(message) and message[end].isspace():
                end += 1
            if end == len(message):
                before = before.rstrip()
        result.append(literal(before))
        start = end
    result.append(literal(message[start:]))
    return "".join(result)


@dataclass(frozen=True, slots=True)
class Page:
    items: tuple
    next_cursor: object | None


@dataclass(frozen=True, slots=True)
class Boot:
    id: int
    received_at: int
    source_ip: str
    hostname: str | None
    message: str

    @property
    def cursor(self) -> tuple[int, int]:
        return self.received_at, self.id


@dataclass(frozen=True, slots=True)
class BootEvent:
    row: EventRow
    relative_ms: int


@dataclass(frozen=True, slots=True)
class ComparisonEntry:
    status: str  # gleich, links, rechts
    left: BootEvent | None
    right: BootEvent | None


@dataclass(frozen=True, slots=True)
class ComparisonSummary:
    equal: int
    left_only: int
    right_only: int


@dataclass(frozen=True, slots=True)
class Comparison:
    left_boot: Boot
    right_boot: Boot
    entries: tuple[ComparisonEntry, ...]
    summary: ComparisonSummary


def _boot(row: tuple) -> Boot:
    return Boot(*row)


def _seconds(value: float | None, name: str, *, positive: bool = False) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number of seconds")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite or value < 0 or (positive and value == 0):
        raise ValueError(f"{name} must be {'positive' if positive else 'non-negative'} and finite")
    try:
        milliseconds = value * 1000
    except OverflowError:
        raise ValueError(f"{name} is too large") from None
    if not math.isfinite(milliseconds):
        raise ValueError(f"{name} is too large")
    return milliseconds


class BootCompare:
    """Compare stored starts; source IP identifies a device exactly."""

    def __init__(self, db_path: Path, *, boot_marker: str = DEFAULT_BOOT_MARKER) -> None:
        if not isinstance(boot_marker, str) or not parse_highlights(boot_marker):
            raise ValueError("A non-empty boot marker is required")
        self.db_path = Path(db_path)
        self.boot_marker = boot_marker
        self._marker_sql, self._marker_params = highlight_sql(boot_marker)

    @contextmanager
    def _snapshot(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path.resolve().as_uri() + "?mode=ro", uri=True,
                               isolation_level=None)
        try:
            conn.execute("PRAGMA query_only=ON")
            conn.execute("BEGIN")
            yield conn
        finally:
            conn.close()

    def list_devices(self, *, cursor: str | None = None, limit: int = 100) -> Page:
        """Page all source IPs in ascending order; pass ``next_cursor`` to continue."""
        self._check_limit(limit)
        if cursor is not None and not isinstance(cursor, str):
            raise ValueError("device cursor must be a source IP string")
        with self._snapshot() as conn:
            rows = conn.execute(
                "SELECT DISTINCT source_ip FROM events WHERE (? IS NULL OR source_ip > ?) "
                "ORDER BY source_ip LIMIT ?", (cursor, cursor, limit + 1)).fetchall()
        items = tuple(row[0] for row in rows[:limit])
        return Page(items, items[-1] if len(rows) > limit else None)

    def list_boots(self, source_ip: str, *, cursor: tuple[int, int] | None = None,
                   limit: int = 100) -> Page:
        """Page a device's markers newest first using the preceding page's cursor."""
        self._check_limit(limit)
        if not isinstance(source_ip, str) or not source_ip:
            raise ValueError("source_ip must not be empty")
        if cursor is not None and (not isinstance(cursor, tuple) or len(cursor) != 2 or
                                   any(type(v) is not int for v in cursor)):
            raise ValueError("boot cursor must be a (received_at, id) tuple")
        clause = " AND (received_at, id) < (?, ?)" if cursor is not None else ""
        params = [source_ip, *self._marker_params, *(cursor or ()), limit + 1]
        with self._snapshot() as conn:
            rows = conn.execute(
                "SELECT id, received_at, source_ip, hostname, message FROM events "
                f"WHERE source_ip = ? AND {self._marker_sql}{clause} "
                "ORDER BY received_at DESC, id DESC LIMIT ?", params).fetchall()
        items = tuple(_boot(row) for row in rows[:limit])
        return Page(items, items[-1].cursor if len(rows) > limit else None)

    @staticmethod
    def _check_limit(limit: int) -> None:
        if type(limit) is not int or limit < 1:
            raise ValueError("limit must be a positive integer")

    def _selected_boot(self, conn: sqlite3.Connection, event_id: int) -> Boot:
        if type(event_id) is not int or event_id < 1:
            raise ValueError("boot ID must be a positive integer")
        row = conn.execute(
            "SELECT id, received_at, source_ip, hostname, message FROM events "
            f"WHERE id = ? AND {self._marker_sql}",
            [event_id, *self._marker_params]).fetchone()
        if row is None:
            raise ValueError(f"Boot marker event {event_id} not found")
        return _boot(row)

    def _events(self, conn: sqlite3.Connection, boot: Boot,
                duration_ms: float | None) -> list[BootEvent]:
        return self._read_events(conn, boot, duration_ms, stop_at_next_boot=True)

    def _events_from(self, conn: sqlite3.Connection, start: Boot,
                     duration_ms: float | None) -> list[BootEvent]:
        return self._read_events(conn, start, duration_ms, stop_at_next_boot=False)

    def _read_events(self, conn: sqlite3.Connection, boot: Boot, duration_ms: float | None,
                     *, stop_at_next_boot: bool) -> list[BootEvent]:
        next_marker = None
        if stop_at_next_boot:
            next_marker = conn.execute(
                "SELECT received_at, id FROM events WHERE source_ip = ? AND received_at >= ? "
                f"AND (received_at, id) > (?, ?) AND {self._marker_sql} "
                "ORDER BY received_at, id LIMIT 1",
                [boot.source_ip, boot.received_at, *boot.cursor, *self._marker_params]).fetchone()
        where = "source_ip = ? AND received_at >= ? AND (received_at, id) >= (?, ?)"
        params: list = [boot.source_ip, boot.received_at, *boot.cursor]
        if next_marker is not None:
            where += " AND received_at <= ? AND (received_at, id) < (?, ?)"
            params.extend([next_marker[0], *next_marker])
        if duration_ms is not None:
            end_ms = boot.received_at + math.ceil(duration_ms)
            if end_ms <= 2**63 - 1:
                where += " AND received_at < ?"
                params.append(end_ms)
        cursor = conn.execute(f"SELECT {_COLUMNS} FROM events WHERE {where} "
                              "ORDER BY received_at, id", params)
        events = []
        while batch := cursor.fetchmany(_BATCH):
            events.extend(BootEvent(EventRow(*row), row[1] - boot.received_at) for row in batch)
        return events

    def compare(self, left_id: int, right_id: int, *, duration_seconds: float | None = None,
                ignore_numbers: bool = False, reorder_seconds: float | None = None) -> Comparison:
        """Compare two marker IDs in one snapshot, with no row or message truncation.

        None for reorder_seconds preserves sequence order. Otherwise, crossing
        pairs must be at most that many seconds apart within each boot. Matching
        is deterministic and greedy, not a globally minimal edit script. With
        reordering, entries follow the left boot; unmatched right entries are
        placed before their next matched right-side message where possible.
        """
        return self._compare(left_id, right_id, duration_seconds, ignore_numbers, reorder_seconds)

    def compare_from(self, left: Cursor, right: Cursor, *, duration_seconds: float | None = None,
                     ignore_numbers: bool = False, reorder_seconds: float | None = None) -> Comparison:
        """Compare from two exact events through each sender's remaining messages."""
        for cursor in (left, right):
            if (not isinstance(cursor, tuple) or len(cursor) != 2 or
                    any(type(value) is not int for value in cursor) or cursor[1] < 1):
                raise ValueError("event cursor must be a (received_at, id) tuple")
        return self._compare(left, right, duration_seconds, ignore_numbers, reorder_seconds)

    @staticmethod
    def _selected_event(conn: sqlite3.Connection, cursor: Cursor) -> Boot:
        row = conn.execute(
            "SELECT id, received_at, source_ip, hostname, message FROM events "
            "WHERE (received_at, id) = (?, ?)", cursor).fetchone()
        if row is None:
            raise ValueError("Selected log message no longer exists")
        return _boot(row)

    def _compare(self, left_start: int | Cursor, right_start: int | Cursor,
                 duration_seconds: float | None, ignore_numbers: bool,
                 reorder_seconds: float | None) -> Comparison:
        duration_ms = _seconds(duration_seconds, "duration_seconds", positive=True)
        window_ms = _seconds(reorder_seconds, "reorder_seconds")
        if not isinstance(ignore_numbers, bool):
            raise ValueError("ignore_numbers must be a boolean")
        with self._snapshot() as conn:
            if isinstance(left_start, tuple) and isinstance(right_start, tuple):
                left_boot = self._selected_event(conn, left_start)
                right_boot = self._selected_event(conn, right_start)
                left = self._events_from(conn, left_boot, duration_ms)
                right = self._events_from(conn, right_boot, duration_ms)
            elif isinstance(left_start, int) and isinstance(right_start, int):
                left_boot = self._selected_boot(conn, left_start)
                right_boot = self._selected_boot(conn, right_start)
                left = self._events(conn, left_boot, duration_ms)
                right = self._events(conn, right_boot, duration_ms)
            else:
                raise ValueError("Both comparison starts must have the same type")
        left_keys = [normalize_message(e.row.message, ignore_numbers=ignore_numbers) for e in left]
        right_keys = [normalize_message(e.row.message, ignore_numbers=ignore_numbers) for e in right]
        if window_ms is None:
            entries = _ordered(left, right, left_keys, right_keys)
        else:
            entries = _reordered(left, right, left_keys, right_keys, window_ms)
        counts = [sum(e.status == status for e in entries) for status in ("gleich", "links", "rechts")]
        return Comparison(left_boot, right_boot, tuple(entries), ComparisonSummary(*counts))


def _ordered(left: list[BootEvent], right: list[BootEvent], left_keys: list[str],
             right_keys: list[str]) -> list[ComparisonEntry]:
    result = []
    i1 = j1 = 0
    for i, j in _matching_pairs(left_keys, right_keys):
        result.extend(ComparisonEntry("links", e, None) for e in left[i1:i])
        result.extend(ComparisonEntry("rechts", None, e) for e in right[j1:j])
        result.append(ComparisonEntry("gleich", left[i], right[j]))
        i1, j1 = i + 1, j + 1
    result.extend(ComparisonEntry("links", e, None) for e in left[i1:])
    result.extend(ComparisonEntry("rechts", None, e) for e in right[j1:])
    return result


def _matching_pairs(left: list[str], right: list[str]) -> Iterator[tuple[int, int]]:
    prefix = 0
    while prefix < min(len(left), len(right)) and left[prefix] == right[prefix]:
        yield prefix, prefix
        prefix += 1
    left_end, right_end = len(left), len(right)
    while left_end > prefix and right_end > prefix and left[left_end - 1] == right[right_end - 1]:
        left_end -= 1
        right_end -= 1
    left_middle = left[prefix:left_end]
    right_middle = right[prefix:right_end]
    left_counts, right_counts = Counter(left_middle), Counter(right_middle)
    if sum(count * right_counts[key] for key, count in left_counts.items()) > _MATCH_WORK_LIMIT:
        raise ValueError(_WORK_LIMIT_MESSAGE)
    matcher = SequenceMatcher(None, left_middle, right_middle, autojunk=False)
    for i, j, size in matcher.get_matching_blocks():
        for offset in range(size):
            yield prefix + i + offset, prefix + j + offset
    for offset in range(len(left) - left_end):
        yield left_end + offset, right_end + offset


def _reordered(left: list[BootEvent], right: list[BootEvent], left_keys: list[str],
               right_keys: list[str], window_ms: float) -> list[ComparisonEntry]:
    pairs = dict(_matching_pairs(left_keys, right_keys))
    used = set(pairs.values())
    candidates: dict[str, list[int]] = defaultdict(list)
    for index, key in enumerate(right_keys):
        candidates[key].append(index)
    work = 0
    for i, (event, key) in enumerate(zip(left, left_keys)):
        if i in pairs:
            continue
        for j in candidates[key]:
            work += 1
            if work > _MATCH_WORK_LIMIT:
                raise ValueError(_WORK_LIMIT_MESSAGE)
            if j in used:
                continue
            work += len(pairs)
            if work > _MATCH_WORK_LIMIT:
                raise ValueError(_WORK_LIMIT_MESSAGE)
            crossings = [(li, rj) for li, rj in pairs.items()
                         if (li < i and rj > j) or (li > i and rj < j)]
            if any(abs(event.relative_ms - left[li].relative_ms) > window_ms or
                   abs(right[j].relative_ms - right[rj].relative_ms) > window_ms
                   for li, rj in crossings):
                continue
            pairs[i] = j
            used.add(j)
            break
    reverse_pairs = {j: i for i, j in pairs.items()}
    before: dict[int, list[int]] = defaultdict(list)
    tail = []
    next_left = None
    for j in range(len(right) - 1, -1, -1):
        if j in reverse_pairs:
            next_left = reverse_pairs[j]
        elif next_left is None:
            tail.append(j)
        else:
            before[next_left].append(j)
    result = []
    for i, event in enumerate(left):
        result.extend(ComparisonEntry("rechts", None, right[j])
                      for j in reversed(before.get(i, [])))
        if i in pairs:
            result.append(ComparisonEntry("gleich", event, right[pairs[i]]))
        else:
            result.append(ComparisonEntry("links", event, None))
    result.extend(ComparisonEntry("rechts", None, right[j]) for j in reversed(tail))
    return result

import sqlite3

import pytest
from conftest import BASE_MS, make_event

from syslog_monitor import boot_compare
from syslog_monitor.boot_compare import BootCompare, normalize_message
from syslog_monitor.storage import EventStore


@pytest.fixture
def db(tmp_path):
    store = EventStore(tmp_path)
    try:
        yield store
    finally:
        store.close()


def insert(store, events):
    store.insert([make_event(time, source_ip=ip, message=message)
                  for time, ip, message in events])


def statuses(comparison):
    return [entry.status for entry in comparison.entries]


def test_normalization():
    assert normalize_message("at 2025-01-02T03:04:05.123Z pid 12") == \
        normalize_message("at 2026-02-03 04:05:06+01:00 pid 12")
    assert normalize_message("at Jan  2 03:04:05 pid 12") == \
        normalize_message("at Dec 31 23:59:59 pid 12")
    assert normalize_message("2025-01-02T03:04:05Z started") == normalize_message("started")
    assert normalize_message("pid 12 at Jan  2 03:04:05 ready") == normalize_message("pid 12 at ready")
    assert normalize_message("finished 2025-01-02T03:04:05Z") == normalize_message("finished")
    assert normalize_message("value 12") != normalize_message("value 13")
    assert normalize_message("value 12", ignore_numbers=True) == \
        normalize_message("value 13", ignore_numbers=True)
    assert normalize_message("value -12.5", ignore_numbers=True) == \
        normalize_message("value 13.7", ignore_numbers=True)
    assert normalize_message("value #", ignore_numbers=True) != \
        normalize_message("value 13", ignore_numbers=True)
    assert normalize_message(r"value \N", ignore_numbers=True) != \
        normalize_message("value 13", ignore_numbers=True)
    assert normalize_message(r"at \T") != normalize_message("at Jan  2 03:04:05")
    assert normalize_message("version 2025-01-02 and 12:34:56") == \
        "version 2025-01-02 and 12:34:56"


def test_paging_and_exact_boot_windows_with_tied_timestamps(db):
    a, b = "192.0.2.1", "192.0.2.10"
    insert(db, [(0, a, "before"), (0, a, "START"),
                (0, a, "old"), (0, b, "START"), (0, b, "other"),
                (0, a, "start"), (0, a, "new"), (1000, a, "later")])
    core = BootCompare(db.path, boot_marker="START")
    devices = core.list_devices(limit=1)
    assert devices.items == (a,) and devices.next_cursor == a
    assert core.list_devices(cursor=devices.next_cursor, limit=1).items == (b,)
    page = core.list_boots(a, limit=1)
    first = page.items[0]
    second = core.list_boots(a, cursor=page.next_cursor, limit=1).items[0]
    assert first.id > second.id
    result = core.compare(second.id, first.id)
    assert [e.left.row.message for e in result.entries if e.left] == ["START", "old"]
    assert [e.right.row.message for e in result.entries if e.right] == ["start", "new", "later"]
    assert [e.right.relative_ms for e in result.entries if e.right] == [0, 0, 1000]
    limited = core.compare(second.id, first.id, duration_seconds=1)
    assert [e.right.row.message for e in limited.entries if e.right] == ["start", "new"]
    tiny = core.compare(first.id, first.id, duration_seconds=0.000001)
    assert [e.left.row.message for e in tiny.entries] == ["start", "new"]
    assert core.list_boots(b).items[0].source_ip == b


def test_adjacent_boot_markers_with_equal_time_use_id_boundaries(db):
    insert(db, [(0, "a", "pre-marker"), (0, "a", "boot one"),
                (0, "a", "between one"), (0, "a", "between two"),
                (0, "a", "boot two"), (0, "a", "after")])
    core = BootCompare(db.path, boot_marker="boot")
    newer, older = core.list_boots("a").items
    result = core.compare(older.id, newer.id)
    assert [entry.left.row.message for entry in result.entries if entry.left] == [
        "boot one", "between one", "between two"]
    assert [entry.right.row.message for entry in result.entries if entry.right] == [
        "boot two", "after"]


def test_compare_from_any_events_uses_exact_cursor_and_continues_past_boots(db):
    insert(db, [(0, "a", "before"), (0, "a", "start A"), (0, "a", "same"),
                (1000, "a", "boot"), (2000, "a", "after boot"),
                (5000, "b", "start B"), (5000, "b", "same"),
                (6000, "b", "boot"), (7000, "b", "after boot")])
    core = BootCompare(db.path, boot_marker="boot")
    result = core.compare_from((BASE_MS, 2), (BASE_MS + 5000, 6), ignore_numbers=True)
    assert [entry.left.row.message for entry in result.entries if entry.left] == [
        "start A", "same", "boot", "after boot"]
    assert [entry.right.row.message for entry in result.entries if entry.right] == [
        "start B", "same", "boot", "after boot"]
    assert [entry.left.relative_ms for entry in result.entries if entry.left] == [0, 0, 1000, 2000]
    limited = core.compare_from((BASE_MS, 2), (BASE_MS + 5000, 6), duration_seconds=1)
    assert [entry.left.row.message for entry in limited.entries if entry.left] == ["start A", "same"]
    assert [entry.right.row.message for entry in limited.entries if entry.right] == ["start B", "same"]
    with pytest.raises(ValueError, match="no longer exists"):
        core.compare_from((BASE_MS + 1, 2), (BASE_MS + 5000, 6))
    with pytest.raises(ValueError, match="cursor"):
        core.compare_from((BASE_MS, True), (BASE_MS + 5000, 6))


def test_sequence_diff_insertions_deletions_and_duplicates(db):
    insert(db, [(0, "a", "boot"), (100, "a", "same"), (200, "a", "same"),
                (300, "a", "left"), (400, "a", "tail"),
                (1000, "b", "boot"), (1100, "b", "added"),
                (1200, "b", "same"), (1300, "b", "same"),
                (1400, "b", "tail"), (1500, "b", "same")])
    core = BootCompare(db.path, boot_marker="boot")
    result = core.compare(core.list_boots("a").items[0].id, core.list_boots("b").items[0].id)
    assert statuses(result) == ["gleich", "rechts", "gleich", "gleich", "links", "gleich", "rechts"]
    assert (result.summary.equal, result.summary.left_only, result.summary.right_only) == (4, 1, 2)
    equal_pairs = [(e.left.row.id, e.right.row.id) for e in result.entries if e.status == "gleich"]
    assert len({p[0] for p in equal_pairs}) == len({p[1] for p in equal_pairs}) == 4


def test_reorder_window_uses_only_relative_time_and_pairs_duplicates_once(db):
    insert(db, [(0, "a", "boot"), (1000, "a", "x"), (2000, "a", "x"),
                (3000, "a", "y"), (4000, "a", "z"),
                (100_000, "b", "boot"), (101_000, "b", "y"),
                (102_000, "b", "x"), (103_000, "b", "x"),
                (104_001, "b", "z")])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    ordered = core.compare(a, b)
    assert ordered.summary.equal < 5
    reordered = core.compare(a, b, reorder_seconds=2)
    assert reordered.summary.equal == 5
    assert (reordered.summary.left_only, reordered.summary.right_only) == (0, 0)
    exact = core.compare(a, b, reorder_seconds=0)
    assert (exact.summary.equal, exact.summary.left_only, exact.summary.right_only) == (4, 1, 1)
    pairs = [(e.left.row.id, e.right.row.id) for e in reordered.entries if e.status == "gleich"]
    assert len({p[0] for p in pairs}) == len({p[1] for p in pairs}) == 5


def test_time_window_never_excludes_in_order_messages(db):
    insert(db, [(0, "a", "boot"), (10, "a", "x"), (20, "a", "y"),
                (100_000, "b", "boot"), (150_000, "b", "x"), (300_000, "b", "y")])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    for window in (None, 0, 1):
        assert core.compare(a, b, reorder_seconds=window).summary.equal == 3


def test_crossing_requires_window_in_each_boot(db):
    insert(db, [(0, "a", "boot"), (1000, "a", "x"), (2000, "a", "y"),
                (100_000, "b", "boot"), (101_000, "b", "y"), (200_000, "b", "x")])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    assert core.compare(a, b, reorder_seconds=1).summary.equal == 2
    assert core.compare(a, b, reorder_seconds=100).summary.equal == 3


def test_reorder_window_ignores_different_boot_speeds(db):
    insert(db, [(0, "a", "boot"), (1000, "a", "x"), (2000, "a", "y"),
                (100_000, "b", "boot"), (200_000, "b", "y"), (201_000, "b", "x")])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    assert core.compare(a, b, reorder_seconds=1).summary.equal == 3
    assert core.compare(a, b, reorder_seconds=0.999).summary.equal == 2


def test_reorder_window_checks_left_boot(db):
    insert(db, [(0, "a", "boot"), (1000, "a", "x"), (10_000, "a", "y"),
                (100_000, "b", "boot"), (101_000, "b", "y"), (102_000, "b", "x")])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    assert core.compare(a, b, reorder_seconds=1).summary.equal == 2
    assert core.compare(a, b, reorder_seconds=9).summary.equal == 3


def test_reorder_keeps_unmatched_messages_in_context_with_tied_times(db):
    insert(db, [(0, "a", "boot"), (0, "a", "before"), (0, "a", "left only"), (0, "a", "after"),
                (100, "b", "boot"), (100, "b", "before"),
                (100, "b", "right only"), (100, "b", "after")])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    result = core.compare(a, b, reorder_seconds=3)
    assert statuses(result) == ["gleich", "gleich", "links", "rechts", "gleich"]
    assert [entry.left.row.message for entry in result.entries if entry.left] == [
        "boot", "before", "left only", "after"]
    assert [entry.right.row.message for entry in result.entries if entry.right] == [
        "boot", "before", "right only", "after"]


def test_reorder_preserves_duplicate_counts(db):
    insert(db, [(0, "a", "boot"), (1000, "a", "x"), (10_000, "a", "y"),
                (11_000, "a", "x"), (100_000, "b", "boot"),
                (101_000, "b", "y"), (102_000, "b", "x")])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    result = core.compare(a, b, reorder_seconds=1)
    assert (result.summary.equal, result.summary.left_only, result.summary.right_only) == (3, 1, 0)
    matched_x = [e for e in result.entries if e.status == "gleich" and e.left.row.message == "x"]
    assert len(matched_x) == 1 and matched_x[0].left.relative_ms == 11_000


def test_normalized_originals_and_complete_large_boot(db):
    insert(db, [(0, "a", "boot"), (10, "a", "2025-01-02T03:04:05Z count 1")]
           + [(20 + i, "a", "repeated") for i in range(520)]
           + [(1000, "b", "boot"), (1010, "b", "2026-01-02T03:04:05Z count 2")]
           + [(1020 + i, "b", "repeated") for i in range(520)])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    result = core.compare(a, b, ignore_numbers=True)
    assert result.summary.equal == 522
    assert result.entries[1].left.row.message.endswith("count 1")
    assert result.entries[1].right.row.message.endswith("count 2")
    assert core.compare(a, b).summary.left_only == 1


def test_snapshot_is_shared_by_both_windows(db, monkeypatch):
    insert(db, [(0, "a", "boot"), (1000, "b", "boot")])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    original = core._events
    calls = 0

    def during_read(conn, boot, duration):
        nonlocal calls
        rows = original(conn, boot, duration)
        calls += 1
        if calls == 1:
            insert(db, [(1100, "b", "new after snapshot")])
        return rows

    monkeypatch.setattr(core, "_events", during_read)
    assert core.compare(a, b).summary.right_only == 0
    assert core.compare(a, b).summary.right_only == 1


def test_failures_are_visible(db):
    insert(db, [(0, "a", "boot"), (1, "a", "not a marker")])
    core = BootCompare(db.path, boot_marker="boot")
    marker = core.list_boots("a").items[0].id
    with pytest.raises(ValueError, match="not found"):
        core.compare(marker, marker + 1)
    with pytest.raises(ValueError, match="marker"):
        BootCompare(db.path, boot_marker=" ; ")
    for kwargs in ({"duration_seconds": 0}, {"duration_seconds": float("inf")},
                   {"reorder_seconds": -1}, {"reorder_seconds": float("nan")},
                   {"ignore_numbers": 1}):
        with pytest.raises(ValueError):
            core.compare(marker, marker, **kwargs)
    with pytest.raises(ValueError):
        core.list_boots("a", cursor=(1,))
    with pytest.raises(ValueError):
        core.list_devices(limit=0)
    with pytest.raises(sqlite3.OperationalError):
        BootCompare(db.path.parent / "missing.sqlite").list_devices()


def test_complex_comparison_fails_explicitly_instead_of_truncating(db, monkeypatch):
    insert(db, [(0, "a", "boot"), *[(i, "a", "x") for i in range(1, 5)], (5, "a", "y"),
                (100, "b", "boot"), (101, "b", "y"), *[(i, "b", "x") for i in range(102, 106)]])
    core = BootCompare(db.path, boot_marker="boot")
    a, b = core.list_boots("a").items[0].id, core.list_boots("b").items[0].id
    monkeypatch.setattr(boot_compare, "_MATCH_WORK_LIMIT", 10)
    with pytest.raises(ValueError, match="too complex"):
        core.compare(a, b)

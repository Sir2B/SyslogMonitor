import pytest

from conftest import BASE_MS
from syslog_monitor.query import EventRow, HighlightRule
from syslog_monitor.ui.event_model import TIME_DIFF_COLUMN, EventTableModel
from syslog_monitor.ui.palette import HIGHLIGHT_COLOR, HIGHLIGHT_TEXT_COLOR
from PySide6.QtCore import Qt


def test_severity_colors_and_highlight_without_filtering(qtbot):
    model = EventTableModel()
    base = rows([4])[0]
    model.reset_rows([
        base._replace(severity=6, message="info"),
        base._replace(severity=7, message="debug"),
        base._replace(severity=3, message="INITIALIZING SYSTEM now"),
    ], has_older=False, has_newer=False)
    color = lambda row: model.data(model.index(row, 0), Qt.BackgroundRole).color()
    foreground = lambda row: model.data(model.index(row, 0), Qt.ForegroundRole)
    assert color(1) != color(2)
    assert color(0) == HIGHLIGHT_COLOR
    assert foreground(0).color() == HIGHLIGHT_TEXT_COLOR
    assert foreground(2) is None
    with qtbot.waitSignal(model.dataChanged):
        model.set_highlight("debug")
    assert color(1) == HIGHLIGHT_COLOR
    assert color(0) != HIGHLIGHT_COLOR
    model.set_highlight("info ; Initializing system")
    assert [color(i) == HIGHLIGHT_COLOR for i in range(3)] == [True, False, True]
    model.set_highlight(" ; ")
    assert all(color(i) != HIGHLIGHT_COLOR for i in range(3))
    model.set_highlight("")
    assert color(1) != HIGHLIGHT_COLOR
    assert model.rowCount() == 3


def rows(ids):
    """Rows newest first; id doubles as timestamp."""
    return [EventRow(i, i, "192.0.2.1", 1, 3 if i % 2 else 6, "h", "app", "7", f"m{i}\nx", "")
            for i in ids]


def test_custom_highlight_color_priority_and_readable_text(qtbot):
    from PySide6.QtGui import QColor

    model = EventTableModel()
    model.reset_rows([rows([1])[0]._replace(message="boot ready")],
                     has_older=False, has_newer=False)
    yellow = HighlightRule("ready", "#ffff00")
    blue = HighlightRule("boot", "#000080")
    def color(role):
        return model.data(model.index(0, 0), role).color()
    model.set_highlight_rules((yellow, blue))
    assert color(Qt.BackgroundRole) == QColor("#ffff00")
    assert color(Qt.ForegroundRole) == QColor("#000000")
    model.set_highlight_rules((blue, yellow))
    assert color(Qt.BackgroundRole) == QColor("#000080")
    assert color(Qt.ForegroundRole) == QColor("#ffffff")
    model.set_highlight_rules((HighlightRule("boot", "#000080", False), yellow))
    assert color(Qt.BackgroundRole) == QColor("#ffff00")
    model.set_highlight_rules(())
    assert model.data(model.index(0, 0), Qt.ForegroundRole) is None


def ids(model):
    return [model.row_at(i).id for i in range(model.rowCount())]


def test_reset_and_display(qtbot):
    model = EventTableModel(max_rows=10)
    model.reset_rows(rows([5, 4, 3]), has_older=True, has_newer=False)
    assert model.rowCount() == 3 and model.columnCount() == 8
    assert model.data(model.index(0, 1)) == "Error"
    assert model.data(model.index(0, 5)) == "app[7]"
    assert model.data(model.index(0, 6)) == "m3 ⏎ x"
    assert model.data(model.index(1, 1)) == "Info"
    assert model.top_cursor == (3, 3) and model.bottom_cursor == (5, 5)
    assert model.has_older and not model.has_newer


def test_insert_newer_trims_oldest(qtbot):
    model = EventTableModel(max_rows=5)
    model.reset_rows(rows([5, 4, 3, 2]), has_older=False, has_newer=False)
    assert model.insert_newer(rows([8, 7, 6])) == 3
    assert ids(model) == [4, 5, 6, 7, 8]
    assert model.has_older


def test_insert_older_trims_newest(qtbot):
    model = EventTableModel(max_rows=5)
    model.reset_rows(rows([9, 8, 7, 6]), has_older=True, has_newer=False)
    assert model.insert_older(rows([5, 4, 3])) == 2
    assert ids(model) == [3, 4, 5, 6, 7]
    assert model.has_newer


def test_bounded_memory_under_many_pages(qtbot):
    model = EventTableModel(max_rows=100)
    model.reset_rows([], has_older=False, has_newer=False)
    for start in range(0, 10_000, 50):
        model.insert_newer(rows(range(start + 49, start - 1, -1)))
    assert model.rowCount() == 100
    assert model.bottom_cursor == (9999, 9999)


def test_copy_thousands_of_rows_in_table_order(qtbot):
    model = EventTableModel()
    model.reset_rows(rows(range(5000, 0, -1)), has_older=False, has_newer=False)
    text = model.copy_text(list(reversed(range(5000))))
    copied = list(csv.reader(io.StringIO(text), delimiter="\t"))
    assert len(copied) == 5000
    assert copied[0][-1] == "m1\nx"
    assert copied[-1][-1] == "m5000\nx"
    assert model.copy_text([2, 0, 2]) == model.copy_text([0, 2])
    assert model.copy_text([]) == ""


def test_time_diff_uses_adjacent_loaded_times_and_optional_copy(qtbot):
    model = EventTableModel()
    model.reset_rows([
        rows([3])[0]._replace(received_at=2000),
        rows([2])[0]._replace(received_at=1250, source_ip="192.0.2.2"),
        rows([1])[0]._replace(received_at=1250),
    ], has_older=True, has_newer=False)
    assert [model.index(i, TIME_DIFF_COLUMN).data() for i in range(3)] == ["", "0 ms", "750 ms"]
    original = list(csv.reader(io.StringIO(model.copy_text([0, 2])), delimiter="\t"))
    copied = list(csv.reader(io.StringIO(model.copy_text([0, 2], include_time_diff=True)), delimiter="\t"))
    assert [row[1] for row in copied] == ["", "750 ms"]
    assert [row[:1] + row[2:] for row in copied] == original
    assert copied[1][-1] == "m3\nx"


def test_time_diff_formats_durations_and_switches_existing_rows(qtbot):
    model = EventTableModel()
    model.reset_rows([rows([2])[0]._replace(received_at=93_784_005),
                      rows([1])[0]._replace(received_at=0)],
                     has_older=False, has_newer=False)
    index = model.index(1, TIME_DIFF_COLUMN)
    assert index.data() == "1 d 2 h 3 min 4 s 5 ms"
    assert index.data(Qt.ToolTipRole).startswith(index.data())
    with qtbot.waitSignal(model.dataChanged) as signal:
        model.set_time_diff_format("milliseconds")
    assert signal.args[0].row() == 0 and signal.args[1] == index and Qt.DisplayRole in signal.args[2]
    assert index.data() == "93784005 ms"
    assert model.index(0, TIME_DIFF_COLUMN).data() == ""
    copied = next(csv.reader(io.StringIO(model.copy_text([1], include_time_diff=True)), delimiter="\t"))
    assert copied[1] == "93784005 ms"
    model.set_time_diff_format("duration")
    for value, expected in ((0, "0 ms"), (999, "999 ms"), (1000, "1 s"),
                            (60_001, "1 min 1 ms"), (3_600_000, "1 h"),
                            (86_400_000, "1 d"), (-1001, "-1 s 1 ms")):
        model.reset_rows([rows([2])[0]._replace(received_at=value),
                          rows([1])[0]._replace(received_at=0)], has_older=False, has_newer=False)
        assert model.index(1, TIME_DIFF_COLUMN).data() == expected


def test_time_diff_updates_page_boundaries_on_load_and_trim(qtbot):
    model = EventTableModel(max_rows=3)
    model.reset_rows(rows([50, 30]), has_older=True, has_newer=False)
    assert model.index(0, TIME_DIFF_COLUMN).data() == ""
    with qtbot.waitSignal(model.dataChanged) as signal:
        model.insert_older(rows([20]))
    assert signal.args[0].row() == 1 and signal.args[0].column() == TIME_DIFF_COLUMN
    assert [model.index(i, TIME_DIFF_COLUMN).data() for i in range(3)] == ["", "10 ms", "20 ms"]
    with qtbot.waitSignal(model.dataChanged) as signal:
        model.insert_newer(rows([80]))
    assert signal.args[0].row() == 0
    assert ids(model) == [30, 50, 80]
    assert [model.index(i, TIME_DIFF_COLUMN).data() for i in range(3)] == ["", "20 ms", "30 ms"]
    with qtbot.waitSignal(model.dataChanged) as signal:
        assert model.insert_older(rows([20, 10])) == 2
    assert signal.args[0].row() == 2
    assert ids(model) == [10, 20, 30]
    assert [model.index(i, TIME_DIFF_COLUMN).data() for i in range(3)] == ["", "10 ms", "10 ms"]
    model.reset_rows(rows([100]), has_older=False, has_newer=False)
    assert model.index(0, TIME_DIFF_COLUMN).data() == ""


@pytest.mark.parametrize("milliseconds, expected", [
    (0, "0.000"), (999, "0.999"), (1000, "1.000"), (-1, "-0.001"),
    (60_000, "1:00.000"), (61_001, "1:01.001"), (3_600_000, "1:00:00.000"),
    (32_397_123, "8:59:57.123"), (86_400_000, "1 00:00:00.000"),
    (118_797_123, "1 08:59:57.123"), (-1001, "-1.001"),
    (8_640_000_999, "100 00:00:00.999"),
])
def test_compact_time_diff_keeps_days_sign_and_milliseconds(qtbot, milliseconds, expected):
    model = EventTableModel()
    model.reset_rows([rows([2])[0]._replace(received_at=BASE_MS + milliseconds),
                      rows([1])[0]._replace(received_at=BASE_MS)], has_older=False, has_newer=False)
    model.set_time_diff_format("compact")
    assert model.index(1, TIME_DIFF_COLUMN).data() == expected
    assert model.index(0, TIME_DIFF_COLUMN).data() == ""
    assert model.index(1, TIME_DIFF_COLUMN).data(Qt.ToolTipRole).startswith(expected)
    copied = next(csv.reader(io.StringIO(model.copy_text([1], include_time_diff=True)), delimiter="\t"))
    assert copied[1] == expected
    model.set_newest_first(True)
    assert model.index(0, TIME_DIFF_COLUMN).data() == expected


def test_reverse_order_preserves_time_diff_and_handles_page_boundaries(qtbot):
    model = EventTableModel(max_rows=3)
    model.reset_rows(rows([50, 30]), has_older=True, has_newer=False)
    model.set_newest_first(True)
    assert ids(model) == [50, 30]
    assert [model.index(i, TIME_DIFF_COLUMN).data() for i in range(2)] == ["20 ms", ""]
    with qtbot.waitSignal(model.dataChanged) as signal:
        model.insert_older(rows([20]))
    assert signal.args[0].row() == 1
    assert ids(model) == [50, 30, 20]
    assert [model.index(i, TIME_DIFF_COLUMN).data() for i in range(3)] == ["20 ms", "10 ms", ""]
    with qtbot.waitSignal(model.dataChanged) as signal:
        model.insert_newer(rows([80]))
    assert signal.args[0].row() == 2
    assert ids(model) == [80, 50, 30]
    assert [model.index(i, TIME_DIFF_COLUMN).data() for i in range(3)] == ["30 ms", "20 ms", ""]
    assert model.insert_older(rows([20, 10])) == 2
    assert ids(model) == [30, 20, 10]
    model.set_newest_first(False)
    assert ids(model) == [10, 20, 30]
    assert [model.index(i, TIME_DIFF_COLUMN).data() for i in range(3)] == ["", "10 ms", "10 ms"]
import csv
import io

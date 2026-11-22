import threading

import pytest
from PySide6.QtCore import QPersistentModelIndex, Qt
from PySide6.QtWidgets import QApplication, QTableView

from conftest import BASE_MS, make_event

from syslog_monitor.analysis import (
    MAX_SIMILAR_INPUT, MODE_EXACT, MODE_NUMBERS, MODE_SIMILAR, FrequencyGroup, FrequencyReport,
    cluster_similar, similarity,
)
from syslog_monitor.matching import number_template
from syslog_monitor.query import EventFilter, FilterRule, QueryRunner
from syslog_monitor.ui.analysis_page import _FrequencyModel
from ui_test_helpers import send


def group(pattern, count=1, variants=1, first=0, last=0):
    return FrequencyGroup(pattern, count, variants, first, last, pattern)


def test_number_template_replaces_numbers_like_the_statistics_regex():
    assert number_template("port 22 up after 1.5s, delta -3") == "port # up after #s, delta #"
    assert number_template("range 1-5 ok") == "range #-# ok"
    assert number_template(None) == ""


def test_similarity_compares_words_and_ignores_whitespace():
    assert similarity("a b c d e", "a  b c d e") == 1.0
    assert similarity("a b c d e", "a b c d x") == pytest.approx(0.8)
    assert similarity("", "") == 1.0
    assert similarity("a", "") == 0.0


def test_cluster_similar_merges_at_threshold_and_keeps_leader():
    groups = [
        group("link up on port # speed # mbit", 5, 2, first=10, last=50),
        group("link down on port # speed # mbit", 3, 1, first=5, last=40),
        group("disk full on volume #", 7, 3, first=20, last=30),
        group("user # logged in", 1),
    ]
    merged = cluster_similar(groups, 0.8)
    assert [g.pattern for g in merged] == [
        "link up on port # speed # mbit", "disk full on volume #", "user # logged in"]
    link = merged[0]
    assert (link.count, link.variants, link.first_ms, link.last_ms, link.patterns) == (8, 3, 5, 50, 2)
    assert link.common == link.label == "link … on port # speed # mbit"
    assert merged[1].common == "" and merged[1].label == "disk full on volume #"
    assert sum(g.count for g in merged) == sum(g.count for g in groups)
    # A stricter threshold keeps the two link messages apart.
    assert len(cluster_similar(groups, 0.95)) == 4


def test_cluster_similar_compares_with_leader_to_avoid_chaining():
    chain = [group("a b c d e f g h i j", 9), group("a b c d e f g h x y", 5),
             group("a b c d e f x y z w", 1)]
    merged = cluster_similar(chain, 0.8)
    assert [g.count for g in merged] == [14, 1]


def test_cluster_similar_rejects_invalid_thresholds():
    with pytest.raises(ValueError):
        cluster_similar([], -0.1)
    with pytest.raises(ValueError):
        cluster_similar([], 1.1)


def test_cluster_similar_stops_like_an_interrupted_query():
    import sqlite3

    calls = []

    def stop_on_second():
        calls.append(1)
        return len(calls) > 1

    with pytest.raises(sqlite3.OperationalError, match="interrupt"):
        cluster_similar([group("a b"), group("c d"), group("e f")], 0.8, stop_on_second)


def test_runner_interrupt_cancels_similar_grouping(store, monkeypatch):
    import sqlite3

    from syslog_monitor import query

    q = fill(store, [make_event(i, message=f"msg {chr(97 + i)} x") for i in range(3)])
    original = query.cluster_similar

    def interrupted_meanwhile(groups, threshold, should_stop):
        q.interrupt()  # simulates the GUI starting a new generation during grouping
        return original(groups, threshold, should_stop)

    monkeypatch.setattr(query, "cluster_similar", interrupted_meanwhile)
    try:
        with pytest.raises(sqlite3.OperationalError, match="interrupt"):
            q.message_frequencies(EventFilter(), MODE_SIMILAR)
        monkeypatch.setattr(query, "cluster_similar", original)
        assert q.message_frequencies(EventFilter(), MODE_SIMILAR).total == 3
    finally:
        q.close()


def fill(store, events):
    store.insert(events)
    return QueryRunner(store.path)


def test_message_frequencies_exact_numbers_and_similar(store):
    q = fill(store, [
        make_event(0, message="temp 21 C"),
        make_event(1, message="temp 21 C"),
        make_event(2, message="temp 22 C"),
        make_event(3, message="temp # C"),  # literal "#" must not merge with numbers
        make_event(4, message="fan on at level 3 now"),
        make_event(5, message="fan off at level 3 now"),
        make_event(6, message="other", app_name="db"),
    ])
    try:
        exact = q.message_frequencies(EventFilter(), MODE_EXACT)
        assert exact.total == 7 and not exact.truncated
        assert [(g.pattern, g.count) for g in exact.groups][0] == ("temp 21 C", 2)
        assert {g.pattern for g in exact.groups} >= {"temp 22 C", "temp # C"}

        numbers = q.message_frequencies(EventFilter(), MODE_NUMBERS)
        top = numbers.groups[0]
        assert (top.pattern, top.count, top.variants) == ("temp # C", 3, 2)
        assert (top.first_ms, top.last_ms) == (BASE_MS, BASE_MS + 2)
        assert sum(g.count for g in numbers.groups) == 7
        assert [g.count for g in numbers.groups if g.pattern == "temp # C"] == [3, 1]

        similar = q.message_frequencies(EventFilter(), MODE_SIMILAR, 0.8)
        fan = [g for g in similar.groups if g.pattern.startswith("fan")]
        assert len(fan) == 1 and fan[0].count == 2 and fan[0].patterns == 2
        assert sum(g.count for g in similar.groups) == 7

        filtered = q.message_frequencies(
            EventFilter(rules=(FilterRule("app", "equals", "db"),)), MODE_NUMBERS)
        assert filtered.total == 1 and [g.pattern for g in filtered.groups] == ["other"]
        timed = q.message_frequencies(EventFilter().with_time(BASE_MS + 4, None), MODE_EXACT)
        assert timed.total == 3
        with pytest.raises(ValueError):
            q.message_frequencies(EventFilter(), "bogus")
        with pytest.raises(ValueError):
            q.message_frequencies(EventFilter(), MODE_SIMILAR, -0.2)
        assert len(q.message_frequencies(EventFilter(), MODE_SIMILAR, 0.0).groups) <= 1
    finally:
        q.close()


def test_message_frequencies_reports_truncation(store, monkeypatch):
    from syslog_monitor import query

    q = fill(store, [make_event(i, message=f"msg {chr(97 + i)}") for i in range(5)])
    try:
        monkeypatch.setattr(query, "group_limit", lambda mode: 3)
        report = q.message_frequencies(EventFilter(), MODE_EXACT)
        assert report.truncated and len(report.groups) == 3 and report.total == 5
    finally:
        q.close()
    assert MAX_SIMILAR_INPUT <= 5000


def test_analysis_page_uses_current_filter_and_switches_modes(qtbot, window):
    send(window, "<134>Nov  6 00:00:00 host app: job 1 done",
         "<134>Nov  6 00:00:00 host app: job 2 done",
         "<134>Nov  6 00:00:00 host app: job 2 done",
         "<134>Nov  6 00:00:00 host other: unrelated")
    qtbot.waitUntil(lambda: window.model.rowCount() == 4)
    window.analysis_action.trigger()
    page = window._analysis_page
    assert window.current_page == "analysis"
    qtbot.waitUntil(lambda: page.report is not None and not page.busy)
    assert page.report.mode == MODE_NUMBERS
    model = page.table.model()
    assert model.index(0, 5).data() == "job # done"
    assert model.index(0, 0).data() == "3"
    assert "2 groups from 4 messages" in page.summary.text()
    assert not page.similarity.isEnabled()

    page.mode.setCurrentIndex(page.mode.findData(MODE_EXACT))
    qtbot.waitUntil(lambda: page.report.mode == MODE_EXACT and not page.busy)
    assert page.table.isColumnHidden(2)
    assert model.index(0, 5).data() == "job 2 done"

    page.mode.setCurrentIndex(page.mode.findData(MODE_SIMILAR))
    qtbot.waitUntil(lambda: page.report.mode == MODE_SIMILAR and not page.busy)
    assert page.similarity.isEnabled() and page.similarity.value() == 80

    page.table.sortByColumn(0, Qt.AscendingOrder)
    counts = [model.index(row, 0).data(Qt.UserRole) for row in range(model.rowCount())]
    assert counts == sorted(counts)
    assert QApplication.activeModalWidget() is None


def test_analysis_page_reanalyses_with_log_view_filter_when_shown(qtbot, window, monkeypatch):
    send(window, "<134>Nov  6 00:00:00 host app: job 1 done",
         "<134>Nov  6 00:00:00 host other: unrelated")
    qtbot.waitUntil(lambda: window.model.rowCount() == 2)
    window.show_page("analysis")
    page = window._analysis_page
    qtbot.waitUntil(lambda: page.report is not None and not page.busy)
    assert page.report.total == 2

    only_other = FilterRule("app", "equals", "other")
    monkeypatch.setattr(window.filter_bar, "current_filter", lambda: EventFilter(rules=(only_other,)))
    window.show_page("logs")
    window.show_page("analysis")
    qtbot.waitUntil(lambda: page.report.total == 1 and not page.busy)
    model = page.table.model()
    assert [model.index(row, 5).data() for row in range(model.rowCount())] == ["unrelated"]


@pytest.mark.parametrize("hidden_by", ["page", "window", "window_after_error"])
def test_analysis_defers_hidden_table_until_visible(qtbot, window, monkeypatch, hidden_by):
    started = threading.Event()
    release = threading.Event()
    report = FrequencyReport(MODE_NUMBERS, 2, (group("first"), group("second")), False, 5000)
    calls = []

    def delayed_analysis(_runner, _filters, _mode, _similarity):
        calls.append(1)
        started.set()
        if not release.wait(5):
            raise TimeoutError("Test did not release the analysis query")
        return report

    monkeypatch.setattr(QueryRunner, "message_frequencies", delayed_analysis)
    try:
        window.show_page("analysis")
        page = window._analysis_page
        qtbot.waitUntil(started.is_set)
        if hidden_by == "page":
            window.show_page("logs")
        else:
            window.hide()
        release.set()
        qtbot.waitUntil(lambda: not page.busy)
        assert page.report is report
        model = page.table.model()
        assert model.rowCount() == 0
        if hidden_by == "window_after_error":
            page._failed("refresh failed")

        if hidden_by == "page":
            window.show_page("analysis")
        else:
            window.show()
        qtbot.waitUntil(lambda: not page.busy and model.rowCount() == 2)
        assert {model.index(row, 5).data() for row in range(2)} == {"first", "second"}
        assert ("Analysis failed: refresh failed" if hidden_by == "window_after_error"
                else "2 groups from 2 messages") in page.summary.text()
        assert len(calls) == (2 if hidden_by == "page" else 1)
    finally:
        release.set()


@pytest.mark.parametrize("column, expected", [
    (0, ["alpha", "zeta", "beta"]),
    (1, ["alpha", "zeta", "beta"]),
    (2, ["alpha", "zeta", "beta"]),
    (3, ["beta", "zeta", "alpha"]),
    (4, ["alpha", "beta", "zeta"]),
    (5, ["alpha", "beta", "zeta"]),
])
def test_frequency_model_sorts_without_losing_selection(qtbot, column, expected):
    table = QTableView()
    qtbot.addWidget(table)
    model = _FrequencyModel(table)
    table.setModel(model)
    groups = (group("zeta", 20, 7, BASE_MS + 20, BASE_MS + 400),
              group("alpha", 3, 1, BASE_MS + 400, BASE_MS + 10),
              group("beta", 1000, 12, BASE_MS + 10, BASE_MS + 20))
    model.set_report(FrequencyReport(MODE_NUMBERS, 1023, groups, False, 5000))
    selected = QPersistentModelIndex(model.index(0, 5))
    table.selectRow(0)

    for order, labels in ((Qt.AscendingOrder, expected), (Qt.DescendingOrder, expected[::-1])):
        model.sort(column, order)
        assert [model.index(row, 5).data() for row in range(3)] == labels
        assert selected.data() == "zeta"
        assert [model.index(index.row(), 5).data()
                for index in table.selectionModel().selectedRows()] == ["zeta"]


def test_frequency_model_retains_group_tooltips(qtbot):
    table = QTableView()
    qtbot.addWidget(table)
    model = _FrequencyModel(table)
    similar = FrequencyGroup("job # finished", 4, 2, BASE_MS, BASE_MS, "job 1 finished",
                             common="job … finished", patterns=3)
    model.set_report(FrequencyReport(MODE_SIMILAR, 4, (similar,), False, 2000))
    assert model.index(0, 5).data() == "job … finished"
    assert model.index(0, 5).data(Qt.ToolTipRole) == (
        "Common: job … finished\n\njob # finished\n\nExample: job 1 finished\n3 similar patterns")


def test_repeated_large_analysis_bounds_view_work_and_keeps_columns_wide(qtbot, window, monkeypatch):
    groups = tuple(group(f"device {i}: " + "message words " * 15, 99_999_999,
                         first=BASE_MS + i, last=BASE_MS + i + 10_000) for i in range(4999))
    groups += (group("wide variants", 8_888_888, 8_888_888, BASE_MS, BASE_MS),)
    report = FrequencyReport(MODE_NUMBERS, sum(g.count for g in groups), groups, False, 5000)
    monkeypatch.setattr(QueryRunner, "message_frequencies",
                        lambda _runner, _filters, _mode, _similarity: report)
    calls = []
    measurement_threads = []
    ui_thread = threading.get_ident()
    original_data = _FrequencyModel.data
    original_widths = _FrequencyModel.column_widths.__func__

    def counted_data(self, index, role=Qt.DisplayRole):
        calls.append(1)
        return original_data(self, index, role)

    def measured_widths(cls, result, metrics):
        measurement_threads.append(threading.get_ident())
        return original_widths(cls, result, metrics)

    monkeypatch.setattr(_FrequencyModel, "data", counted_data)
    monkeypatch.setattr(_FrequencyModel, "column_widths", classmethod(measured_widths))
    for _ in range(4):
        window.sidebar.buttons["analysis"].click()
        page = window._analysis_page
        qtbot.waitUntil(lambda: not page.busy and page.table.model().rowCount() == 5000)
        qtbot.wait(30)
    model = page.table.model()
    hint = model.index(4999, 2).data(Qt.SizeHintRole)
    assert page.table.columnWidth(2) >= hint.width()
    assert calls and len(calls) < len(groups) * 4
    assert len(measurement_threads) == 4 and ui_thread not in measurement_threads
    window.sidebar.buttons["logs"].click()
    assert window.current_page == "logs"

    font = page.table.font()
    font.setPointSize(font.pointSize() + 5)
    page.table.setFont(font)
    assert model.index(4999, 2).data(Qt.SizeHintRole).width() > hint.width()

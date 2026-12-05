"""Main window: filters, minimap, paged live/history event list and details."""

from __future__ import annotations

import html
import json
import logging
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from PySide6.QtCore import QDateTime, QEvent, QItemSelectionModel, QPoint, QSettings, QSignalBlocker, QSize, Qt, QTimer, QUrl, Slot
from PySide6.QtGui import QAction, QActionGroup, QCloseEvent, QColor, QDesktopServices, QKeySequence, QPalette
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDateTimeEdit, QGroupBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QMainWindow,
    QLineEdit, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSplitter,
    QMenu, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
)

from syslog_monitor import APP_DISPLAY_NAME
from syslog_monitor.analysis import DEFAULT_SIMILARITY
from syslog_monitor.config import Settings, save_settings
from syslog_monitor.events import SEVERITY_CLASS_LABELS, SeverityClass, facility_name, severity_class
from syslog_monitor.firewall import FirewallCheck, Level, check_firewalls, current_programs, remedy
from syslog_monitor.i18n import language, tr
from syslog_monitor.matching import MatchOptions, match_error
from syslog_monitor.mcp_server import McpService, client_config
from syslog_monitor.query import (
    DEFAULT_HIGHLIGHT, TEXT_MODE_SUBSTRING, Cursor, EventFilter, EventRow, HighlightBatch, Histogram,
    HighlightRule, QueryRunner, fts_query,
)
from syslog_monitor.service import CaptureService
from syslog_monitor.stats import RateTracker, StatsSnapshot
from syslog_monitor.ui import status_text
from syslog_monitor.ui.event_model import TIME_DIFF_COLUMN, EventTableModel, TimeDiffFormat
from syslog_monitor.ui.event_table import EventTable
from syslog_monitor.ui.icons import navigation_icon
from syslog_monitor.ui.window_chrome import TitleBar, enable_native_frame, handle_native_event
from syslog_monitor.ui.info_button import InfoButton
from syslog_monitor.ui.collapsible_panel import ExpandableTool
from syslog_monitor.ui.about_dialog import AboutDialog
from syslog_monitor.ui.analysis_page import AnalysisPage
from syslog_monitor.ui.boot_compare_dialog import BootCompareDialog, DatabaseBootCompareService
from syslog_monitor.ui.diagnostics_dialog import DiagnosticsDialog
from syslog_monitor.ui.export_dialog import ExportDialog
from syslog_monitor.ui.import_dialog import ImportDialog
from syslog_monitor.ui.filter_bar import ALL_SEVERITIES, FilterBar
from syslog_monitor.ui.global_search import GlobalSearchDialog
from syslog_monitor.ui.firewall_status import Checker, FirewallMonitor
from syslog_monitor.ui.formatting import format_count, format_ts
from syslog_monitor.ui.guide import HELP_STORAGE, SETTINGS_ARCHIVE, SETTINGS_BUDGET
from syslog_monitor.ui.highlight_alerts import MAX_LISTED, HighlightAlerter
from syslog_monitor.ui.highlight_panel import HighlightPanel
from syslog_monitor.ui.match_options import MatchOptionsBar
from syslog_monitor.ui.icons import app_icon
from syslog_monitor.ui.inspector_controller import InspectorController
from syslog_monitor.ui.log_view import MAX_ROWS, PAGE_SIZE, LogView
from syslog_monitor.ui.minimap import CLASS_COLORS, MinimapWidget
from syslog_monitor.ui.message_inspector import MessageInspector
from syslog_monitor.ui.navigation import NavigationRail
from syslog_monitor.ui.palette import apply_theme, is_dark
from syslog_monitor.ui.quick_filter import QuickFilterRow
from syslog_monitor.ui.query_worker import QueryClient
from syslog_monitor.ui.archive_source import SourceSelector
from syslog_monitor.ui.settings_dialog import SETTING_SEARCH_TARGETS, SettingsDialog
from syslog_monitor.ui.tray import TrayController
from syslog_monitor.ui.update_check import DOWNLOAD_URL, UpdateChecker
from syslog_monitor.ui.zoom import MAX_ZOOM, MIN_ZOOM, ZoomController, ZoomIndicator

log = logging.getLogger(__name__)

MINUTE = 60_000
HOUR = 60 * MINUTE
DAY = 24 * HOUR
IDLE_HISTOGRAM_MS = MINUTE
RANGE_PRESETS: tuple[tuple[str, int | None], ...] = (
    ("15 minutes", 15 * MINUTE), ("1 hour", HOUR), ("6 hours", 6 * HOUR),
    ("24 hours", DAY), ("7 days", 7 * DAY), ("30 days", 30 * DAY), ("All", None),
)
DEFAULT_RANGE_INDEX = 3
CUSTOM_RANGE_INDEX = len(RANGE_PRESETS)  # extra combo entry "From / To"
DATETIME_FORMAT = "yyyy-MM-dd HH:mm:ss"
# Mid tones that stay readable on light and dark backgrounds.
SECTION_COLORS = {"filter": "#1e88e5", "highlight": "#9c4dcc", "search": "#00897b"}
PAGES = ("logs", "analysis", "compare", "import", "export", "validation", "settings", "about")


@dataclass(frozen=True, slots=True)
class Timings:
    live_ms: int = 1000
    histogram_ms: int = 5000
    status_ms: int = 1000
    firewall_ms: int = 5 * 60_000


def _now_ms() -> int:
    return time.time_ns() // 1_000_000


Bounds = tuple[int | None, int | None]  # (inclusive start, exclusive end), None = open


def _range_bounds(now_ms: int, duration: int | None, custom: Bounds | None) -> Bounds:
    """Time limits of the selected range: a preset relative to now or fixed From/To values."""
    if custom is not None:
        return custom
    return (None if duration is None else now_ms - duration), None


class MainWindow(QMainWindow):
    def __init__(self, service: CaptureService, *, settings_path: Path, ui_state: QSettings,
                 tray_enabled: bool, timings: Timings = Timings(),
                 firewall_checker: Checker = check_firewalls, mcp: McpService | None = None) -> None:
        super().__init__()
        apply_theme(service.settings.theme)
        self.service = service
        self.mcp = mcp
        self._settings_path = settings_path
        self._ui_state = ui_state
        self._quitting = False
        self._zoom: tuple[int, int] | None = None
        self._range_index = DEFAULT_RANGE_INDEX
        self._hist_request: int | None = None
        self._hist_version: tuple[int, int] | None = None
        self._hist_at_ms = 0
        self._search_cursor: Cursor | None = None
        self._search_revision = 0
        self._highlight_cursor: Cursor | None = None
        self._highlight_revision = 0
        self._watch_after_id: int | None = None
        self._watch_request: int | None = None
        self._rate_tracker = RateTracker()
        self._export_dialog: ExportDialog | None = None
        self._import_dialog: ImportDialog | None = None
        self._diagnostics_dialog: DiagnosticsDialog | None = None
        self._analysis_page: AnalysisPage | None = None
        self._compare_page: BootCompareDialog | None = None
        self._compare_markers: list[EventRow] = []
        self._settings_page: SettingsDialog | None = None
        self._pages: dict[str, QWidget] = {}
        self.current_page = "logs"
        app = QApplication.instance()
        if not isinstance(app, QApplication):
            raise RuntimeError("A QApplication is required to create the main window.")
        self.zoom_controller = ZoomController(app, self)
        self.zoom_controller.zoom_changed.connect(self._zoom_changed)

        self.setWindowFlags(
            Qt.Window | Qt.FramelessWindowHint | Qt.WindowSystemMenuHint
            | Qt.WindowMinimizeButtonHint | Qt.WindowMaximizeButtonHint | Qt.WindowCloseButtonHint)
        self.setWindowTitle(APP_DISPLAY_NAME)
        self.setWindowIcon(app_icon())
        self.queries = QueryClient(service.db_path, self)
        self.queries.error.connect(self._on_query_error)
        self.statistics_queries = QueryClient(service.db_path, self)
        self.value_queries = QueryClient(service.db_path, self)
        self.facet_queries = QueryClient(service.db_path, self)
        self.facet_queries.error.connect(self._on_query_error)
        self._facet_request: int | None = None
        self._facet_signature: object = None
        # Highlight alerts always watch the live database, also while an archive is shown.
        self.watch_queries = QueryClient(service.db_path, self)
        self._db_path = service.db_path
        self._source_label = ""
        self._live_range_index = DEFAULT_RANGE_INDEX

        self._build_ui()
        self.update_checker = UpdateChecker(self)
        self.update_checker.available.connect(self._show_update)
        self.update_checker.set_enabled(service.settings.update_check_enabled)
        self._install_zoom_shortcuts()
        self._install_global_search()
        self.tray = TrayController(self) if tray_enabled else None
        if self.tray:
            self.tray.open_requested.connect(self.show_and_raise)
            self.tray.quit_requested.connect(self.quit_application)
        self.highlight_alerts = HighlightAlerter(self._show_highlight_alert)
        self.firewall = FirewallMonitor(firewall_checker, self)
        self.firewall.checked.connect(self._apply_firewall)
        self._firewall_check: FirewallCheck | None = None
        self._firewall_warned_level = Level.OK

        self._timers = []
        for interval, slot in ((timings.live_ms, self.log_view.tick),
                               (timings.live_ms, self._highlight_watch_tick),
                               (timings.histogram_ms, self._histogram_tick),
                               (timings.status_ms, self._update_status),
                               (timings.firewall_ms, self.check_firewall)):
            timer = QTimer(self, interval=interval)
            timer.timeout.connect(slot)
            timer.start()
            self._timers.append(timer)

        self._restore_ui_state()
        self._update_status()
        self.refresh_all()
        self.check_firewall()

    # ------------------------------------------------------------------ UI setup
    def _build_ui(self) -> None:
        self.listen_action = QAction(tr("Receive"), self, checkable=True)
        self.listen_action.setToolTip(tr("Start/stop the enabled UDP, TCP and TLS listeners"))
        self.listen_action.triggered.connect(self._toggle_listener)
        self.live_action = QAction(tr("Autoscroll to newest"), self, checkable=True, checked=True)
        self.live_action.setToolTip(tr("Follow new messages. Scrolling into history turns autoscroll off.\n"
                                      "Receiving and storage continue when autoscroll is off."))
        self.live_action.toggled.connect(self.set_live)
        self.range_combo = QComboBox()
        for label, _ in RANGE_PRESETS:
            self.range_combo.addItem(tr(label))
        self.range_combo.addItem(tr("From / To…"))
        self.range_combo.setCurrentIndex(DEFAULT_RANGE_INDEX)
        self.range_combo.currentIndexChanged.connect(self._range_index_changed)
        self.range_from_check = QCheckBox(tr("From"))
        self.range_to_check = QCheckBox(tr("To"))
        self.range_from = QDateTimeEdit(calendarPopup=True, displayFormat=DATETIME_FORMAT)
        self.range_to = QDateTimeEdit(calendarPopup=True, displayFormat=DATETIME_FORMAT)
        self.range_from_check.setToolTip(tr("Optional start time (inclusive). Unchecked: from the oldest message."))
        self.range_to_check.setToolTip(tr("Optional end time (includes the displayed second).\n"
                                          "Unchecked: until now; new messages appear live."))
        self._custom_timer = QTimer(self, singleShot=True, interval=400)  # wait until typing pauses
        self._custom_timer.timeout.connect(self._range_changed)
        for widget in (self.range_from_check, self.range_to_check):
            widget.toggled.connect(self._custom_edited)
        for widget in (self.range_from, self.range_to):
            widget.dateTimeChanged.connect(self._custom_edited)
        self.reset_zoom_action = QAction(tr("Reset zoom"), self, enabled=False)
        self.reset_zoom_action.triggered.connect(self.reset_zoom)
        self.clear_view_action = QAction(tr("🧹 Clear view"), self, shortcut=QKeySequence("Ctrl+L"))
        self.clear_view_action.setToolTip(
            tr("Show only messages from now on (Ctrl+L) by setting “From” to the current time.\n"
               "Nothing is deleted. Choose another range or uncheck “From” to show older messages again."))
        self.clear_view_action.triggered.connect(self.clear_view)
        self.settings_action = QAction(tr("Settings"), self)
        self.settings_action.triggered.connect(self.open_settings)
        self.about_action = QAction(tr("About"), self)
        self.about_action.triggered.connect(self.show_about)
        self.diagnostics_action = QAction(tr("Client validation"), self)
        self.diagnostics_action.triggered.connect(self.open_diagnostics)
        self.import_action = QAction(tr("Import"), self)
        self.import_action.setToolTip(tr("Import messages from a file"))
        self.import_action.triggered.connect(lambda: self.show_page("import"))
        self.export_action = QAction(tr("Export"), self)
        self.export_action.triggered.connect(self.open_export)
        self.analysis_action = QAction(tr("Analysis"), self)
        self.analysis_action.setToolTip(tr("How often each message occurred"))
        self.analysis_action.triggered.connect(lambda: self.show_page("analysis"))
        self.compare_action = QAction(tr("Compare logs"), self)
        self.compare_action.setToolTip(tr("Compare system starts or selected log positions"))
        self.compare_action.triggered.connect(lambda: self.show_page("compare"))
        self.quit_action = QAction(tr("Quit"), self, shortcut=QKeySequence("Ctrl+Q"))
        self.quit_action.setToolTip(tr("Choose minimize or quit (Ctrl+Q)"))
        self.quit_action.triggered.connect(self.show_quit_popup)
        self.latest_action = QAction(tr("Go to latest"), self, shortcut=QKeySequence.Refresh)
        self.latest_action.setToolTip(tr("Jump to the newest matching messages once (F5). Autoscroll stays unchanged."))
        self.latest_action.triggered.connect(self.go_to_latest)
        self.addActions([self.quit_action, self.latest_action, self.clear_view_action])
        self.mode_label = QLabel()
        self.mode_label.setTextFormat(Qt.RichText)

        self.filter_bar = FilterBar()
        self.filter_bar.changed.connect(self.refresh_all)
        self.filter_bar.values_requested.connect(self._load_quick_values)
        self.search_text = QLineEdit(placeholderText=tr("Find matches while keeping context…"),
                                     clearButtonEnabled=True)
        self.search_text.setToolTip(
            tr("Navigate matches within the active filters without hiding other messages.\n"
               "Ctrl+F: focus this field. Enter/F3: next (older) match; "
               "Shift+F3: previous (newer) match."))
        self.search_options = MatchOptionsBar(line_edit=self.search_text)
        self.search_previous = QPushButton(tr("▲ Newer"))
        self.search_previous.setToolTip(tr("Previous (newer) match – Shift+F3"))
        self.search_next = QPushButton(tr("▼ Older"))
        self.search_next.setToolTip(tr("Next (older) match – Enter/F3"))
        self.search_result = QLabel()
        self.search_result.setTextFormat(Qt.PlainText)
        self.search_previous.clicked.connect(lambda: self.find_text(newer=True))
        self.search_next.clicked.connect(self.find_text)
        self.search_text.returnPressed.connect(self.find_text)
        self.search_text.textChanged.connect(self._reset_search)
        self.search_options.changed.connect(self._reset_search)
        self._reset_search()
        search_fields = QWidget()
        search_fields_layout = QHBoxLayout(search_fields)
        search_fields_layout.setContentsMargins(0, 0, 0, 0)
        for widget in (self.search_options, self.search_previous, self.search_next, self.search_result):
            search_fields_layout.addWidget(widget)
        self.focus_search_action = QAction(tr("Search logs"), self, shortcut=QKeySequence.Find)
        self.focus_search_action.triggered.connect(self.focus_search)
        self.addAction(self.focus_search_action)
        self.search_match_actions: list[QAction] = []
        for shortcut, newer, title in (("F3", False, tr("Next (older) match")),
                                       ("Shift+F3", True, tr("Previous (newer) match"))):
            action = QAction(title, self, shortcut=QKeySequence(shortcut))
            action.triggered.connect(lambda _checked=False, n=newer: self.find_text(newer=n))
            self.addAction(action)
            self.search_match_actions.append(action)

        self.minimap = MinimapWidget()
        self.minimap.time_clicked.connect(self.jump_to_time)
        self.minimap.range_selected.connect(self.zoom_to)
        self.minimap_range_label = QLabel()
        # may be clipped on narrow windows; start/end are also on the minimap axis
        self.minimap_range_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        minimap_section = QGroupBox()
        minimap_layout = QVBoxLayout(minimap_section)
        minimap_layout.setContentsMargins(6, 4, 6, 4)
        minimap_layout.setSpacing(2)
        time_controls = QHBoxLayout()
        self.source_selector = SourceSelector(self.service.db_path, self.service.data_dir, self)
        dropdown_height = self.source_selector.sizeHint().height()
        self.source_selector.setMinimumHeight(dropdown_height)
        self.range_combo.setMinimumHeight(dropdown_height)
        self.source_selector.source_changed.connect(self._source_changed)
        time_controls.addWidget(self.source_selector)
        range_label = QLabel(tr("Time range:"))
        range_label.setBuddy(self.range_combo)
        time_controls.addWidget(range_label)
        time_controls.addWidget(self.range_combo)
        self.custom_range = QWidget()
        custom_layout = QHBoxLayout(self.custom_range)
        custom_layout.setContentsMargins(0, 0, 0, 0)
        for widget in (self.range_from_check, self.range_from, self.range_to_check, self.range_to):
            custom_layout.addWidget(widget)
        custom_layout.addStretch()
        self.custom_range.setVisible(False)
        self.clear_view_button = QToolButton()
        self.clear_view_button.setDefaultAction(self.clear_view_action)
        self.clear_view_button.setMinimumHeight(dropdown_height)
        time_controls.addWidget(self.clear_view_button)
        self.reset_zoom_button = QToolButton()
        self.reset_zoom_button.setDefaultAction(self.reset_zoom_action)
        self.reset_zoom_button.setMinimumHeight(dropdown_height)
        time_controls.addWidget(self.reset_zoom_button)
        self.compare_selected_action = QAction(tr("Compare selected logs"), self, enabled=False)
        self.compare_selected_action.setToolTip(tr(
            "Select two log messages, or mark two positions using the context menu."))
        self.compare_selected_action.triggered.connect(self.compare_log_positions)
        self.compare_selected_button = QToolButton()
        self.compare_selected_button.setDefaultAction(self.compare_selected_action)
        self.compare_selected_button.setMinimumHeight(dropdown_height)
        self.clear_compare_marks_action = QAction(tr("Clear comparison marks"), self, enabled=False)
        self.clear_compare_marks_action.triggered.connect(lambda: self._clear_compare_marks())
        self.clear_compare_marks_button = QToolButton()
        self.clear_compare_marks_button.setDefaultAction(self.clear_compare_marks_action)
        self.clear_compare_marks_button.setMinimumHeight(dropdown_height)
        self.clear_compare_marks_button.hide()
        self.compare_selection_bar = QWidget()
        compare_layout = QHBoxLayout(self.compare_selection_bar)
        compare_layout.setContentsMargins(0, 0, 0, 0)
        compare_layout.addWidget(self.compare_selected_button)
        compare_layout.addWidget(self.clear_compare_marks_button)
        compare_layout.addStretch()
        self.compare_selection_bar.hide()
        time_controls.addWidget(self.compare_selection_bar)
        time_controls.addWidget(self.minimap_range_label, 1)
        minimap_layout.addLayout(time_controls)
        minimap_layout.addWidget(self.custom_range)  # own row: it would not fit next to the other controls
        minimap_layout.addWidget(self.minimap)
        self.legend = QWidget()
        legend_layout = QHBoxLayout(self.legend)
        legend_layout.setContentsMargins(0, 0, 0, 0)
        legend_layout.setSpacing(3)
        legend_tip = (
            tr("Click: show only this severity group; click again: show all.\n"
               "Ctrl+click: add/remove groups. All: reset the severity filter.\n"
               "Counts apply to the active filters."))
        self.legend_buttons: dict[str, QToolButton] = {}
        for key in ("all", *(str(int(cls)) for cls in SeverityClass)):
            button = QToolButton()
            button.setCursor(Qt.PointingHandCursor)
            button.setToolTip(legend_tip)
            button.clicked.connect(lambda checked=False, value=key: self._filter_severity(value))
            legend_layout.addWidget(button)
            self.legend_buttons[key] = button
        self.legend_highlights = QLabel()
        self.legend_highlights.setTextFormat(Qt.RichText)
        self.legend_highlights.setCursor(Qt.PointingHandCursor)
        self.legend_highlights.setFocusPolicy(Qt.StrongFocus)
        self.legend_highlights.setAccessibleName(tr("Filter highlighted messages"))
        self.legend_highlights.setToolTip(tr("Toggle filtering to messages matching enabled highlight rules."))
        self.legend_highlights.setStyleSheet(
            "QLabel { border: 1px solid palette(mid); border-radius: 3px; padding: 3px 5px; }"
            "QLabel:hover { background: palette(midlight); }"
            "QLabel:focus { border-color: palette(highlight); }")
        self.legend_highlights.hide()
        legend_layout.addWidget(self.legend_highlights)
        time_controls.addWidget(self.legend)
        self.quick_rows: dict[str, QuickFilterRow] = {}
        for key, title in (("facility", tr("Facility:")), ("source_ip", tr("Sender:")),
                           ("app_name", tr("Application:"))):
            row = QuickFilterRow(title)
            row.chosen.connect(lambda value, column=key: self._choose_quick_value(column, value))
            row.reset_requested.connect(lambda column=key: self._reset_quick_row(column))
            minimap_layout.addWidget(row)
            self.quick_rows[key] = row

        self.model = EventTableModel(MAX_ROWS, self)
        self.highlights = HighlightPanel()
        self.filter_bar.set_highlight_rules(self.highlights.rules())
        self.highlights.find_requested.connect(self.find_highlight)
        self.highlights.selected_rule_changed.connect(self._reset_highlight_navigation)
        self.highlight_label = self.highlights.summary
        self._highlight_timer = QTimer(self, singleShot=True, interval=300)
        self._highlight_timer.timeout.connect(self._request_histogram)
        self.highlights.changed.connect(self._highlight_changed)
        self.table = EventTable()
        self.table.setModel(self.model)
        self.newer_banner = self.table.banner
        self.newer_banner.latest_requested.connect(self.go_to_latest)
        self.newer_banner.autoscroll_requested.connect(lambda: self.set_live(True))
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setStyleSheet(
            "QTableView::item { padding-left: 6px; padding-right: 6px; }"
            "QTableView::item:selected { background-color: #505050; color: #ffffff; }"
        )
        self.table.setToolTip(tr("Ctrl/Shift: select multiple rows. Ctrl+C: copy selection."))
        self.copy_action = QAction(tr("Copy selected rows"), self.table,
                                   shortcut=QKeySequence.Copy, enabled=False)
        self.copy_action.setShortcutContext(Qt.WidgetWithChildrenShortcut)
        self.copy_action.triggered.connect(self.copy_selected_rows)
        self.select_all_action = QAction(tr("Select all loaded rows"), self.table,
                                         shortcut=QKeySequence.SelectAll)
        self.select_all_action.setShortcutContext(Qt.WidgetWithChildrenShortcut)
        self.select_all_action.triggered.connect(self.select_all_loaded_rows)
        self.quick_actions: dict[str, QAction] = {}
        for column, text in (("source_ip", tr("Only this sender")), ("hostname", tr("Only this host")),
                             ("app_name", tr("Only this application"))):
            action = QAction(text, self.table)
            action.triggered.connect(lambda _=False, c=column: self._quick_filter_current(c))
            self.quick_actions[column] = action
        separator = QAction(self.table)
        separator.setSeparator(True)
        self.mark_compare_action = QAction(tr("Mark position for comparison"), self.table, enabled=False)
        self.mark_compare_action.triggered.connect(self._mark_compare_position)
        self.table.addActions([self.copy_action, self.select_all_action, self.compare_selected_action,
                               self.mark_compare_action, self.clear_compare_marks_action,
                               separator, *self.quick_actions.values()])
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_message_menu)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollPerItem)
        self.table.setWordWrap(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(26)
        header = self.table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setContextMenuPolicy(Qt.CustomContextMenu)
        self.column_menu = QMenu(self.table)
        self.table.header_settings.setMenu(self.column_menu)
        self.column_menu.aboutToShow.connect(self._populate_column_menu)
        header.customContextMenuRequested.connect(self._show_column_menu)
        for column, width in enumerate((170, 105, 70, 110, 120, 130)):
            self.table.setColumnWidth(column, width)
        self.table.setColumnWidth(TIME_DIFF_COLUMN, 220)
        header.moveSection(header.visualIndex(TIME_DIFF_COLUMN), 1)
        self.table.setColumnHidden(TIME_DIFF_COLUMN, True)
        self.log_view = LogView(self.table, self.model, self.queries, self.list_filter,
                                self.isVisible, self)
        self.log_view.live_changed.connect(self._live_changed)
        self.log_view.reload_requested.connect(self.refresh_all)
        self.log_view.visible_range_changed.connect(self._update_marker)
        self.table.selectionModel().selectionChanged.connect(self._selection_changed)

        self.inspector = MessageInspector()
        self.inspector_controller = InspectorController(
            self.inspector, self.model, self.queries, self.statistics_queries, self.list_filter, self)
        self.inspector_controller.error.connect(self._on_query_error)
        self.table.selectionModel().currentRowChanged.connect(self.inspector_controller.select_row)
        self.details = self.inspector.details
        self.statistics = self.inspector.statistics
        self.splitter = QSplitter(Qt.Vertical)
        self.splitter.addWidget(self.table)
        self.splitter.addWidget(self.inspector)
        self.splitter.setStretchFactor(0, 4)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([600, 240])
        self._inspector_position = "bottom"
        self._inspector_splitters = {}
        self.inspector_action = QAction(tr("Message inspector"), self, checkable=True, checked=True)
        self.inspector_action.toggled.connect(self._set_inspector_visible)
        self.show_inspector_action = QAction(tr("Show message inspector"), self.table, enabled=False)
        self.show_inspector_action.triggered.connect(lambda: self.inspector_action.setChecked(True))
        self.table.addAction(self.show_inspector_action)

        self.filters_scroll = QScrollArea(widgetResizable=True)
        self.highlights_scroll = QScrollArea(widgetResizable=True)
        self.filter_bar.layout().setAlignment(Qt.AlignTop)
        self.rules_splitter = QSplitter(Qt.Horizontal)
        self.rules_splitter.setHandleWidth(6)
        self.rules_splitter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._rules_height_timer = QTimer(self, singleShot=True)
        self._rules_height_timer.timeout.connect(self._update_rules_height)
        for name, scroll, panel in (("filter", self.filters_scroll, self.filter_bar),
                                    ("highlight", self.highlights_scroll, self.highlights)):
            scroll.setFrameShape(QScrollArea.NoFrame)
            scroll.setWidget(panel)
            panel.editor_opened.connect(lambda key=name: self._open_tool(key))
            panel.installEventFilter(self)
            scroll.viewport().installEventFilter(self)
        self.panel_buttons: dict[str, QToolButton] = {}
        self.tool_cards: dict[str, ExpandableTool] = {}
        for name, title in (("filter", tr("Filter")), ("highlight", tr("Highlights")),
                            ("search", tr("Search"))):
            button = QToolButton(checkable=True)
            button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            button.setProperty("panel_icon", name)
            button.installEventFilter(self)
            button.setToolTip(title)
            button.setAccessibleName(title)
            button.setStyleSheet(f"QToolButton {{ color: {SECTION_COLORS[name]}; }}")
            button.toggled.connect(self._update_panel_visibility)
            button.clicked.connect(lambda checked, key=name: self._open_tool(key) if checked else None)
            self.panel_buttons[name] = button
            self._color_panel_icon(button, name)
            content = {"filter": self.filters_scroll, "highlight": self.highlights_scroll,
                       "search": search_fields}[name]
            card = ExpandableTool(button, content, SECTION_COLORS[name],
                                  header_widget=self.search_text if name == "search" else None)
            self.tool_cards[name] = card
            self.rules_splitter.addWidget(card)
            self.rules_splitter.setCollapsible(self.rules_splitter.count() - 1, False)
        self.filter_section = self.tool_cards["filter"]
        self.highlight_section = self.tool_cards["highlight"]
        self.search_section = self.tool_cards["search"]
        self.tools_group = QWidget()
        group_layout = QHBoxLayout(self.tools_group)
        group_layout.setContentsMargins(0, 2, 0, 0)
        group_layout.addWidget(self.rules_splitter, 1, Qt.AlignLeft | Qt.AlignTop)
        self.tools_group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.tools_group.installEventFilter(self)
        self._tools_inspector_button = self._inspector_button()
        self.filter_bar.changed.connect(self._update_panel_counts)
        self.highlights.changed.connect(self._update_panel_counts)
        self._update_panel_counts()
        self._update_panel_visibility()

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setSpacing(4)
        margins = layout.contentsMargins()
        layout.setContentsMargins(margins.left(), 2, margins.right(), margins.bottom())
        layout.addWidget(minimap_section)
        layout.addWidget(self.splitter, 1)
        self.log_page = central
        self.pages = QStackedWidget()
        self.pages.addWidget(central)
        self._pages["logs"] = central
        self.sidebar = NavigationRail()
        self.global_search_action = QAction(tr("Search everywhere"), self)
        self.global_search_action.setShortcuts([QKeySequence("F1"), QKeySequence("Ctrl+K")])
        self.global_search_action.setShortcutContext(Qt.ApplicationShortcut)
        self.global_search_action.setToolTip(tr("Search pages, functions and settings..."))
        self.global_search_action.triggered.connect(lambda: self.global_search_dialog.open_search())
        self.addAction(self.global_search_action)
        self.sidebar.add_item("search", self.global_search_action, page=False)
        self.logs_action = QAction(tr("Logs"), self)
        self.logs_action.triggered.connect(lambda: self.show_page("logs"))
        for name, action in (
            ("logs", self.logs_action),
            ("analysis", self.analysis_action),
            ("compare", self.compare_action),
            ("import", self.import_action),
            ("export", self.export_action),
            ("validation", self.diagnostics_action),
        ):
            self.sidebar.add_item(name, action)
        self.sidebar.add_stretch()
        self.sidebar.add_item("receive", self.listen_action, page=False)
        self.sidebar.add_item("settings", self.settings_action)
        self.sidebar.add_item("about", self.about_action)
        self.sidebar.add_item("quit", self.quit_action, page=False)
        self.logs_action.setChecked(True)
        self.sidebar.expanded_changed.connect(
            lambda value: self._ui_state.setValue("sidebar_expanded", value))
        pages_column = QWidget()
        pages_layout = QVBoxLayout(pages_column)
        pages_layout.setContentsMargins(0, 0, 0, 0)
        pages_layout.setSpacing(0)
        self.title_bar = TitleBar(self)
        self.title_bar.add_tool(self._tools_inspector_button)
        self.title_bar.place_leading(self.tools_group)
        pages_layout.addWidget(self.title_bar)
        pages_layout.addWidget(self.pages, 1)
        shell = QWidget()
        shell_layout = QHBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        shell_layout.addWidget(self.sidebar)
        shell_layout.addWidget(pages_column, 1)
        self.setCentralWidget(shell)

        self.listener_label = QLabel()
        self.firewall_label = QLabel()
        self.firewall_label.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        self.counter_label = QLabel()
        self.storage_label = QLabel()
        self.storage_label.setCursor(Qt.PointingHandCursor)
        self.storage_label.setFocusPolicy(Qt.StrongFocus)
        self.storage_label.setAccessibleName(tr("Storage and archive"))
        self.storage_label.installEventFilter(self)
        self.storage_info = InfoButton("", self)
        self.storage_info.hide()
        self.storage_info.link_activated.connect(self.open_app_link)
        self.mcp_label = QLabel()
        self.mcp_label.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        self.update_label = QLabel()
        self.update_label.hide()
        self.update_label.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        self.statusBar().addWidget(self.mode_label)
        self.statusBar().setStyleSheet(
            "QStatusBar QLabel, QStatusBar QToolButton { border: 1px solid transparent; "
            "border-radius: 4px; padding: 0px 3px; }"
            "QStatusBar QLabel:hover, QStatusBar QToolButton:hover { background: palette(midlight); }"
            "QStatusBar QLabel:focus { border-color: palette(highlight); }")
        self.zoom_label = ZoomIndicator(self)
        self.statusBar().addPermanentWidget(self.zoom_label)
        for widget in (self.update_label, self.listener_label, self.firewall_label, self.mcp_label, self.counter_label,
                       self.storage_label):
            widget.setTextFormat(Qt.RichText)
            self.statusBar().addPermanentWidget(widget)
        self.status_popups: dict[QWidget, InfoButton] = {self.storage_label: self.storage_info}
        for widget in (self.mode_label, self.listener_label, self.firewall_label, self.mcp_label,
                       self.counter_label, self.update_label, self.zoom_label):
            popup = InfoButton("", self)
            popup.hide()
            popup.link_activated.connect(self._status_popup_link)
            self.status_popups[widget] = popup
            widget.setCursor(Qt.PointingHandCursor)
            widget.setFocusPolicy(Qt.StrongFocus)
            widget.installEventFilter(self)
            if isinstance(widget, QLabel):
                widget.setTextInteractionFlags(Qt.NoTextInteraction)
        self._show_mcp_state()
        self._update_mode_label()
        self.legend_highlights.installEventFilter(self)

    def _show_update(self, tag: str) -> None:
        if not self.service.settings.update_check_enabled:
            return
        self.update_label.setText(f"<a href='update'>{tr('Update available: {version}', version=tag)}</a>")
        self.update_label.setToolTip(tr("Open the latest release on GitHub. No automatic installation."))
        self.update_label.show()

    def _open_update(self, _link: str) -> None:
        if not QDesktopServices.openUrl(QUrl(DOWNLOAD_URL)):
            log.warning("Could not open the update release page")
            self.statusBar().showMessage(tr("Could not open the update release page."), 5000)

    def _install_zoom_shortcuts(self) -> None:
        self.zoom_in_action = QAction(tr("Zoom in"), self, shortcut=QKeySequence.ZoomIn)
        self.zoom_out_action = QAction(tr("Zoom out"), self, shortcut=QKeySequence.ZoomOut)
        self.zoom_reset_action = QAction(tr("Reset zoom"), self, shortcut=QKeySequence("Ctrl+0"))
        for action in (self.zoom_in_action, self.zoom_out_action, self.zoom_reset_action):
            action.setShortcutContext(Qt.ApplicationShortcut)
            self.addAction(action)
        self.zoom_in_action.triggered.connect(lambda: self.zoom_controller.adjust(1))
        self.zoom_out_action.triggered.connect(lambda: self.zoom_controller.adjust(-1))
        self.zoom_reset_action.triggered.connect(lambda: self.zoom_controller.set_zoom(1.0))

    def _install_global_search(self) -> None:
        actions = [self.logs_action, self.analysis_action, self.compare_action, self.import_action, self.export_action,
                   self.diagnostics_action, self.settings_action, self.about_action]
        self.focus_search_action.setIcon(self.panel_buttons["search"].icon())
        for name, title in (("filter", tr("Filter")), ("highlight", tr("Highlights"))):
            action = QAction(self.panel_buttons[name].icon(), title, self)
            action.triggered.connect(
                lambda checked=False, key=name: self._open_log_tool(key))
            actions.append(action)
        actions.extend([self.focus_search_action, *self.search_match_actions,
                        self.copy_action, self.select_all_action, self.global_search_action,
                        self.quit_action])
        for original in self.search_text.actions():
            if original.shortcut().isEmpty():
                continue
            action = QAction(original.text(), self, shortcut=original.shortcut())
            action.setToolTip(tr("Toggle this matching option in the log search field."))
            action.triggered.connect(lambda checked=False, target=original: self._toggle_search_option(target))
            actions.append(action)
        actions.extend([self.latest_action, self.clear_view_action, self.live_action,
                        self.listen_action, self.inspector_action, self.reset_zoom_action,
                        self.zoom_in_action, self.zoom_out_action, self.zoom_reset_action])
        for name, (label, keywords) in SETTING_SEARCH_TARGETS.items():
            title = f"{tr('Settings')} > {tr(label).rstrip(':')}"
            action = QAction(self.settings_action.icon(), title, self)
            action.setToolTip(f"{tr(label)} {keywords}")
            action.triggered.connect(lambda checked=False, key=name: self._open_setting(key))
            actions.append(action)
        self.global_search_dialog = GlobalSearchDialog(actions, self)

    def _toggle_search_option(self, action: QAction) -> None:
        self._open_log_tool("search")
        action.trigger()

    def _open_setting(self, name: str) -> None:
        self.show_page("settings")
        if self._settings_page is None:
            raise RuntimeError("Settings page was not created")
        self._settings_page.focus_setting(name)

    def _open_log_tool(self, name: str) -> None:
        self.show_page("logs")
        self._open_tool(name)
        if name == "search":
            self.search_text.setFocus()

    def _zoom_changed(self, factor: float) -> None:
        for card in self.tool_cards.values():
            card.panel.finish_transition()
            card.finish_transition()
        self.sidebar.finish_transition()
        self._rules_height_timer.start(0)
        self._ui_state.setValue("zoom", factor)
        self._ui_state.sync()
        self._update_status()
        self.zoom_label.set_factor(factor)
        if hasattr(self, "title_bar"):
            self.title_bar._refresh_buttons()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        enable_native_frame(self)
        if hasattr(self, "title_bar"):
            self.title_bar._refresh_buttons()

    def nativeEvent(self, eventType, message):
        handled, result = handle_native_event(self, eventType, message)
        if handled:
            return True, result
        return super().nativeEvent(eventType, message)

    def focus_search(self) -> None:
        self._open_log_tool("search")

    def _open_tool(self, name: str) -> None:
        for key, button in self.panel_buttons.items():
            button.blockSignals(True)
            button.setChecked(key == name)
            button.blockSignals(False)
        self._update_panel_visibility()

    def _update_panel_visibility(self) -> None:
        if getattr(self, "_ui_stopped", False):
            return
        self._update_rules_height()
        expanded = sum(button.isChecked() for button in self.panel_buttons.values())
        parent = self.rules_splitter.parentWidget()
        available = parent.width() if parent is not None else self.rules_splitter.width()
        available -= 2 * self.rules_splitter.handleWidth()
        available -= sum(card.collapsed_width() for name, card in self.tool_cards.items()
                         if not self.panel_buttons[name].isChecked())
        for index, (name, card) in enumerate(self.tool_cards.items()):
            checked = self.panel_buttons[name].isChecked()
            self.rules_splitter.setStretchFactor(index, 1 if checked else 0)
            card.animate_to(checked, max(card.collapsed_width(), available // max(1, expanded)))
        self._rules_height_timer.start(0)

    def _color_panel_icon(self, button: QToolButton, name: str) -> None:
        palette = QPalette(button.palette())
        color = QColor(SECTION_COLORS[name])
        palette.setColor(QPalette.WindowText, color)
        palette.setColor(QPalette.HighlightedText, color)
        button.setIcon(navigation_icon(name, palette))

    def _update_panel_counts(self) -> None:
        f = self.filter_bar.current_filter()
        active_filters = [
            rule for rule in f.rules if rule.enabled and bool(rule.value.strip()) and
            (match_error(rule.value, rule.options) is None if rule.uses_options
             else fts_query(rule.value) is not None)
        ]
        count = len(active_filters)
        count += len(f.quick) + (f.facility is not None or f.facilities is not None)
        count += (f.severities is not None) + (f.highlights is not None)
        filter_summaries = [("≠ " if rule.operator == "not_equals" else "") + rule.value.strip()
                            for rule in active_filters]
        filter_summaries.extend(self.filter_bar.quick_buttons[column].text() for column, _ in f.quick)
        if f.facility is not None or f.facilities is not None:
            filter_summaries.append(self.filter_bar.facility.currentText())
        if f.severities is not None:
            filter_summaries.append(self.filter_bar.severity_button.text())
        if f.highlights is not None:
            filter_summaries.append(self.filter_bar.highlight_only.text())
        active_highlights = self.highlights.active_rules()
        for name, total, summaries in (
            ("filter", count, filter_summaries),
            ("highlight", len(active_highlights), [rule.text.strip() for rule in active_highlights]),
        ):
            self.panel_buttons[name].setText(str(total) if total else "")
            self.tool_cards[name].set_summary(summaries)
        self._update_panel_visibility()

    def _inspector_button(self) -> QToolButton:
        button = QToolButton()
        side = max(18, button.fontMetrics().height() + 2)
        button.setIconSize(QSize(side, side))
        button.setIcon(navigation_icon("layout", button.palette()))
        button.setToolTip(tr("Layout"))
        button.setAccessibleName(tr("Layout"))
        button.installEventFilter(self)
        menu = QMenu(button)
        menu.addAction(self.inspector_action)
        self.minimap_action = QAction(tr("Minimap"), self, checkable=True, checked=True)
        self.minimap_action.toggled.connect(self.minimap.setVisible)
        self.minimap_action.toggled.connect(self.minimap_range_label.setVisible)
        menu.addAction(self.minimap_action)
        menu.addSeparator()
        self.quick_row_actions: dict[str, QAction] = {}
        for key, title, checked in (
            ("severity", tr("Severity quick filter"), True),
            ("facility", tr("Facility quick filter"), True),
            ("source_ip", tr("Sender quick filter"), False),
            ("app_name", tr("Application quick filter"), False),
        ):
            action = QAction(title, self, checkable=True, checked=checked)
            action.toggled.connect(lambda visible, column=key: self._set_quick_row_visible(column, visible))
            menu.addAction(action)
            self.quick_row_actions[key] = action
            self._set_quick_row_visible(key, checked, refresh=False)
        menu.addSeparator()
        group = QActionGroup(menu)
        group.setExclusive(True)
        self.inspector_position_actions = {}
        for position, title in (("bottom", tr("Inspector below")), ("right", tr("Inspector on the right"))):
            action = menu.addAction(title)
            action.setCheckable(True)
            action.setChecked(position == self._inspector_position)
            group.addAction(action)
            action.triggered.connect(lambda checked=False, choice=position: self._set_inspector_position(choice))
            self.inspector_position_actions[position] = action
        button.setMenu(menu)
        button.setPopupMode(QToolButton.InstantPopup)
        return button

    def _set_inspector_visible(self, visible: bool) -> None:
        if not visible and not self.inspector.isHidden():
            self._inspector_splitters[self._inspector_position] = self.splitter.saveState()
        self.inspector.setVisible(visible)

    def _show_message_menu(self, position) -> None:
        index = self.table.indexAt(position)
        if not index.isValid():
            return
        selection = self.table.selectionModel()
        if not selection.isRowSelected(index.row()):
            self.table.selectRow(index.row())
        selection.setCurrentIndex(index, QItemSelectionModel.NoUpdate)
        menu = QMenu(self.table)
        menu.addActions(self.table.actions())
        menu.exec(self.table.viewport().mapToGlobal(position))
        menu.deleteLater()

    def _set_inspector_position(self, position: str, *, restore: bool = False) -> None:
        if not restore and position == self._inspector_position:
            return
        if not restore and not self.inspector.isHidden():
            self._inspector_splitters[self._inspector_position] = self.splitter.saveState()
        self._inspector_position = position
        side = position == "right"
        self.splitter.setOrientation(Qt.Horizontal if side else Qt.Vertical)
        self.inspector.set_side_layout(side)
        self.inspector_position_actions[position].setChecked(True)
        state = self._inspector_splitters.get(position)
        if state is not None:
            if not self.splitter.restoreState(state):
                log.warning("Could not restore inspector splitter for %s", position)
                self.statusBar().showMessage(tr("Could not restore inspector layout"), 10000)
        else:
            self.splitter.setSizes([700, 420] if side else [600, 240])
        if not restore:
            self._ui_state.setValue("inspector_position", position)
            self._ui_state.sync()

    def _show_column_menu(self, position) -> None:
        header = self.table.horizontalHeader()
        self.column_menu.exec(header.mapToGlobal(position))

    def _populate_column_menu(self) -> None:
        self.column_menu.clear()
        for column in range(self.model.columnCount()):
            action = self.column_menu.addAction(str(self.model.headerData(column, Qt.Horizontal)))
            if tooltip := self.model.headerData(column, Qt.Horizontal, Qt.ToolTipRole):
                action.setToolTip(tooltip)
            action.setCheckable(True)
            action.setChecked(not self.table.isColumnHidden(column))
            action.toggled.connect(
                lambda visible, index=column, item=action:
                    self._set_column_visible(index, visible, item))
        self.column_menu.addSeparator()
        order_menu = self.column_menu.addMenu(tr("Message order"))
        order_group = QActionGroup(order_menu)
        order_group.setExclusive(True)
        for value, label in ((False, tr("Newest at bottom")), (True, tr("Newest at top"))):
            item = order_menu.addAction(label)
            item.setCheckable(True)
            item.setChecked(self.model.newest_first == value)
            order_group.addAction(item)
            item.triggered.connect(lambda checked=False, choice=value: self._set_message_order(choice))
        format_menu = self.column_menu.addMenu(tr("TimeDiff format"))
        group = QActionGroup(format_menu)
        group.setExclusive(True)
        formats: tuple[tuple[TimeDiffFormat, str], ...] = (
            ("duration", tr("Days, hours, minutes, seconds, milliseconds")),
            ("milliseconds", tr("Milliseconds only")),
            ("compact", tr("Compact time")),
        )
        for value, label in formats:
            item = format_menu.addAction(label)
            item.setCheckable(True)
            item.setChecked(self.model.time_diff_format == value)
            group.addAction(item)
            item.triggered.connect(lambda checked=False, choice=value: self._set_time_diff_format(choice))

    def _set_message_order(self, newest_first: bool) -> None:
        self.log_view.set_newest_first(newest_first)
        self._ui_state.setValue("newest_first", newest_first)
        self._ui_state.sync()

    def _set_time_diff_format(self, value: TimeDiffFormat) -> None:
        self.model.set_time_diff_format(value)
        self._ui_state.setValue("time_diff_format", value)
        self._ui_state.sync()

    def _set_column_visible(self, column: int, visible: bool, action: QAction) -> None:
        if not visible and sum(
                not self.table.isColumnHidden(index) for index in range(self.model.columnCount())
        ) == 1:
            action.setChecked(True)
            self.statusBar().showMessage(tr("At least one table column must remain visible."), 4000)
            return
        self.table.setColumnHidden(column, not visible)
        self._ui_state.setValue(
            "visible_columns",
            json.dumps([not self.table.isColumnHidden(index)
                        for index in range(self.model.columnCount())]))
        self._ui_state.sync()

    # ------------------------------------------------------------- time window
    def _range_duration(self) -> int | None:
        index = self.range_combo.currentIndex()
        return RANGE_PRESETS[index][1] if index < len(RANGE_PRESETS) else None

    def eventFilter(self, watched, event) -> bool:
        if getattr(self, "_ui_stopped", False):
            return super().eventFilter(watched, event)
        if event.type() == QEvent.Resize and watched is getattr(self, "tools_group", None):
            self._update_panel_visibility()
        if event.type() == QEvent.PaletteChange and isinstance(watched, QToolButton):
            if name := watched.property("panel_icon"):
                self._color_panel_icon(watched, name)
            elif watched is getattr(self, "_tools_inspector_button", None):
                watched.setIcon(navigation_icon("layout", watched.palette()))
        if event.type() == QEvent.FontChange and watched is getattr(self, "_tools_inspector_button", None):
            side = max(18, watched.fontMetrics().height() + 2)
            watched.setIconSize(QSize(side, side))
        if event.type() in (QEvent.Resize, QEvent.LayoutRequest):
            self._rules_height_timer.start(0)
        if watched in getattr(self, "status_popups", {}):
            mouse_click = event.type() == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton
            key_press = event.type() == QEvent.KeyPress and event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space)
            if mouse_click or key_press:
                if isinstance(watched, QToolButton):
                    watched.setDown(False)
                self._show_status_popup(watched)
                return True
        if watched is getattr(self, "legend_highlights", None):
            mouse_click = event.type() == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton
            key_press = event.type() == QEvent.KeyPress and event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space)
            if mouse_click or key_press:
                self.filter_bar.highlight_only.toggle()
                return True
        return super().eventFilter(watched, event)

    def _section(self, name: str, title: str, color: str, tip: str, content: QWidget) -> QFrame:
        """Framed area with a colored edge and caption so filter, highlights and search are distinct."""
        frame = QFrame(objectName=f"{name}Section")
        frame.setStyleSheet(
            f"QFrame#{name}Section {{ border: 1px solid palette(mid); border-left: 4px solid {color}; "
            "border-radius: 4px; }")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(6, 3, 4, 3)
        caption = QLabel(title, objectName="sectionCaption")
        caption.setStyleSheet(f"color: {color}; font-weight: bold;")
        caption.setMinimumWidth(caption.fontMetrics().horizontalAdvance(tr("Highlights")) + 12)
        caption.setAlignment(Qt.AlignLeft | Qt.AlignTop if name != "search" else Qt.AlignLeft | Qt.AlignVCenter)
        frame.setToolTip(tip)
        caption.setToolTip(tip)
        layout.addWidget(caption)
        layout.addWidget(content, 1)
        return frame

    def _update_rules_height(self) -> None:
        panels = ((self.filters_scroll, self.filter_bar), (self.highlights_scroll, self.highlights))
        row_height = max(
            (flow.itemAt(index).sizeHint().height()
             for flow in (panel._flow_layout for _, panel in panels) for index in range(flow.count())),
            default=0)
        max_height = 3 * row_height + 6

        def required_height(panel, width: int) -> int:
            required = panel._flow_layout.heightForWidth(max(1, width))
            if not panel._editors.isHidden():
                required += panel.layout().spacing() + panel._editors.sizeHint().height()
            return required

        for scroll, panel in panels:
            # Derive the width from the scroll area itself, not the viewport: the viewport shrinks
            # while the scrollbar is visible, which would feed back into the wrapping and make the
            # bar jump between row counts.
            width = scroll.contentsRect().width()
            required = required_height(panel, width)
            if required > max_height:
                required = required_height(panel, width - scroll.verticalScrollBar().sizeHint().width())
            panel.setMinimumHeight(required)
            horizontal_height = (scroll.horizontalScrollBar().sizeHint().height()
                                 if scroll.horizontalScrollBar().isVisible() else 0)
            scroll.setFixedHeight(min(required, max_height) + horizontal_height)
        self.rules_splitter.updateGeometry()

    def custom_bounds(self) -> Bounds | None:
        """From/To bounds of the custom range; To includes the whole displayed second."""
        if self.range_combo.currentIndex() != CUSTOM_RANGE_INDEX:
            return None
        start = self.range_from.dateTime().toMSecsSinceEpoch() if self.range_from_check.isChecked() else None
        end = None
        if self.range_to_check.isChecked():
            end = (self.range_to.dateTime().toMSecsSinceEpoch() // 1000 + 1) * 1000
        return start, end

    def _load_quick_values(self, column: str) -> None:
        f = self.list_filter()
        self.value_queries.submit(lambda runner: runner.field_values(column, f),
                                  lambda values: self.filter_bar.set_quick_values(column, values))

    def _set_quick_row_visible(self, column: str, visible: bool, *, refresh: bool = True) -> None:
        if column == "severity":
            for button in self.legend_buttons.values():
                button.setVisible(visible)
        else:
            self.quick_rows[column].setVisible(visible)
        if refresh:
            self._request_quick_rows()

    def _selected_quick_values(self, column: str) -> set[str]:
        if column == "facility":
            return {"" if value is None else str(value)
                    for value in (self.filter_bar.selected_facilities() or set())}
        return self.filter_bar.quick_buttons[column].selected()

    def _reset_quick_row(self, column: str) -> None:
        if column == "facility":
            self.filter_bar.set_facilities(None)
        else:
            self.filter_bar.set_quick(column, set())

    def _choose_quick_value(self, column: str, value: str) -> None:
        selected = self._selected_quick_values(column)
        if QApplication.keyboardModifiers() & Qt.ControlModifier:
            selected = selected - {value} if value in selected else selected | {value}
        else:
            selected = set() if selected == {value} else {value}
        if column == "facility":
            self.filter_bar.set_facilities({None if key == "" else int(key) for key in selected})
        else:
            self.filter_bar.set_quick(column, selected)

    def _request_quick_rows(self) -> None:
        visible = tuple(key for key in self.quick_rows if self.quick_row_actions[key].isChecked())
        signature = (self.filter_bar.current_filter(), self._zoom, self.range_combo.currentIndex(),
                     self.custom_bounds(), self._db_path, visible)
        if signature != self._facet_signature:
            for key, row in self.quick_rows.items():
                row.set_selection(self._selected_quick_values(key))
            self._facet_signature = signature
            self.facet_queries.new_generation()
            self._facet_request = None
        if not visible or self.facet_queries.is_pending(self._facet_request):
            return
        f = self.list_filter()

        def query(runner: QueryRunner) -> dict[str, list[tuple[str, int]]]:
            results: dict[str, list[tuple[str, int]]] = {}
            for column in visible:
                if column == "facility":
                    results[column] = [("" if value is None else str(value), count)
                                       for value, count in runner.facility_values(f)]
                else:
                    results[column] = runner.field_values(column, f, limit=301)
            return results

        def apply(results: dict[str, list[tuple[str, int]]]) -> None:
            for column, counts in results.items():
                selected = self._selected_quick_values(column)
                values = []
                self.quick_rows[column].more_label.setVisible(len(counts) > 300)
                for key, count in counts[:300]:
                    label = ((facility_name(int(key)) if key else tr("Unknown (no PRI)"))
                             if column == "facility" else (key or tr("(none)")))
                    values.append((key, label, count))
                present = {key for key, _, _ in values}
                for key in sorted(selected - present):
                    label = ((facility_name(int(key)) if key else tr("Unknown (no PRI)"))
                             if column == "facility" else (key or tr("(none)")))
                    values.append((key, label, None))
                self.quick_rows[column].set_values(values, selected)

        self._facet_request = self.facet_queries.submit(query, apply)

    def _quick_filter_current(self, column: str) -> None:
        index = self.table.currentIndex()
        if not index.isValid():
            return
        row = self.model.row_at(index.row())
        if row is not None:
            self.filter_bar.set_quick(column, {getattr(row, column) or ""})

    def list_filter(self) -> EventFilter:
        base = self.filter_bar.current_filter()
        if self._zoom:
            return base.with_time(*self._zoom)
        return base.with_time(*_range_bounds(_now_ms(), self._range_duration(), self.custom_bounds()))

    def _histogram_job(self, buckets: int):
        base = self.filter_bar.current_filter()
        zoom, duration, custom = self._zoom, self._range_duration(), self.custom_bounds()
        highlight = self.highlights.active_rules()

        def job(runner: QueryRunner) -> Histogram:
            if zoom:
                start, end = zoom
            else:
                now_end = _now_ms() + 1
                limit_start, limit_end = _range_bounds(now_end, duration, custom)
                limit_end = now_end if limit_end is None else min(limit_end, now_end)
                bounds = runner.time_bounds(base.with_time(limit_start, limit_end))
                if bounds:
                    first, last = bounds
                    span = last - first
                    padding = max(1000, span // 20, (10_000 - span) // 2)
                    start = first - padding
                    end = min(limit_end, last + padding + 1)
                else:
                    end = limit_end
                    start = end - min(duration or MINUTE, MINUTE)
                if limit_start is not None:
                    start = max(start, limit_start)
                end = max(end, start + 1000)  # empty, future, or inverted From/To range
            return runner.histogram(base, start, end, buckets, highlight)
        return job

    # ---------------------------------------------------------------- loading
    def _on_query_error(self, message: str) -> None:
        self.statusBar().showMessage(tr("Query error: {message}", message=message), 10000)
        if self.search_result.text() in (tr("Searching…"), tr("Opening original log message…")):
            self.search_result.setText(tr("Search failed: {message}", message=message))

    @Slot()
    def refresh_all(self) -> None:
        """Discard all in-flight queries and reload list and minimap."""
        self.queries.new_generation()
        self._reset_search()
        self._reset_highlight_navigation()
        self.log_view.cancel()
        self._hist_request = None
        self.log_view.load_head()
        self._request_histogram()

    def _data_version(self) -> tuple[int, int]:
        snap = self.service.snapshot()
        return snap.persisted, snap.retention_deleted

    def _request_histogram(self) -> None:
        self._hist_version, self._hist_at_ms = self._data_version(), _now_ms()
        job = self._histogram_job(self.minimap.preferred_buckets())
        highlight = self.highlights.active_rules()
        self._hist_request = self.queries.submit(
            job, lambda hist: self._apply_histogram(hist)
            if highlight == self.highlights.active_rules() else None)
        self._request_quick_rows()

    def _highlight_changed(self) -> None:
        self.model.set_highlight_rules(self.highlights.rules())
        self.filter_bar.set_highlight_rules(self.highlights.rules())
        self.highlights.invalidate_counts()
        self.highlight_label.setText(tr("Updating…") if self.highlights.active_rules() else tr("Off"))
        self.highlight_label.setToolTip("")
        if self.filter_bar.highlight_only.isChecked():
            self._highlight_timer.stop()
            self.refresh_all()
        else:
            self._highlight_timer.start()

    # ---------------------------------------------------------- highlight alerts
    @Slot()
    def _highlight_watch_tick(self) -> None:
        """Runs even while hidden in the tray: popups must not depend on the view."""
        self.highlight_alerts.flush()
        if self.watch_queries.is_pending(self._watch_request):
            return
        after = self._watch_after_id
        if after is None:  # first tick: only rows received from now on are "new"
            self._watch_request = self.watch_queries.submit(
                lambda r: r.max_id(), lambda last: self._apply_highlight_batch(HighlightBatch(last, 0, [])))
            return
        highlight = self.highlights.notification_rules()
        self._watch_request = self.watch_queries.submit(
            lambda r: r.new_highlights(after, highlight, MAX_LISTED), self._apply_highlight_batch)

    def _apply_highlight_batch(self, batch: HighlightBatch) -> None:
        self._watch_after_id = max(batch.last_id, self._watch_after_id or 0)
        if batch.count:
            self.highlight_alerts.add(batch)
            self.highlight_alerts.flush()

    def _show_highlight_alert(self, title: str, body: str) -> None:
        if self.tray:
            self.tray.show_highlight(title, body)
        else:
            self.statusBar().showMessage(f"{tr(title)} – {tr(body.splitlines()[0])}", 15000)

    def _apply_histogram(self, hist: Histogram) -> None:
        self.minimap.set_histogram(hist)
        self.highlights.set_counts(hist)
        total_highlights = sum(hist.highlights)
        self.highlight_label.setText(
            tr("{count} matches", count=format_count(total_highlights))
            if self.highlights.active_rules() else tr("Off"))
        self.highlight_label.setToolTip("\n".join(
            f"{rule.text}: {format_count(sum(bucket[i] for bucket in hist.highlight_counts))}"
            for i, rule in enumerate(hist.highlight_rules)))
        mode = tr("Zoom") if self._zoom else tr("automatic")
        start, end = format_ts(hist.start_ms)[:19], format_ts(hist.end_ms)[:19]
        if start[:10] == end[:10]:
            end = end[11:]
        self.minimap_range_label.setText(f"{tr('Minimap:')} {start} – {end} ({mode})")
        self.minimap_range_label.setToolTip(
            f"Minimap: {format_ts(hist.start_ms)} – {format_ts(hist.end_ms)}\n"
            + (tr("Zoom: exact selected range") if self._zoom
               else tr("Automatically fitted to the available data in the selected range")))
        selected = self.filter_bar.selected_severities()
        self.legend_buttons["all"].setText(f"{tr('All')} {format_count(hist.total)}")
        self.legend_buttons["all"].setStyleSheet(
            "QToolButton { border: 1px solid palette(mid); border-radius: 3px; padding: 3px 5px; }"
            "QToolButton:hover { background: palette(midlight); }")
        for cls in SeverityClass:
            color = (CLASS_COLORS[cls].lighter(150) if is_dark() else CLASS_COLORS[cls]).name()
            active = selected != set(ALL_SEVERITIES) and any(
                severity_class(sev) == cls for sev in selected)
            weight = "bold" if active else "normal"
            button = self.legend_buttons[str(int(cls))]
            button.setText(f"■ {tr(SEVERITY_CLASS_LABELS[cls])} {format_count(hist.class_total(cls))}")
            button.setStyleSheet(
                f"QToolButton {{ color: {color}; font-weight: {weight}; border: 1px solid palette(mid); "
                "border-radius: 3px; padding: 3px 5px; }"
                "QToolButton:hover { background: palette(midlight); }")
        if self.highlights.active_rules() or self.filter_bar.highlight_only.isChecked():
            swatches = " ".join(
                f"<span style='color:{rule.color}'>■</span>" for rule in hist.highlight_rules)
            text = f"{swatches} {tr('Highlight')} {format_count(total_highlights)}"
            self.legend_highlights.setText(f"<b>{text}</b>" if self.filter_bar.highlight_only.isChecked() else text)
            self.legend_highlights.show()
        else:
            self.legend_highlights.hide()

    def _filter_severity(self, link: str) -> None:
        if link == "all":
            with QSignalBlocker(self.filter_bar.highlight_only):
                self.filter_bar.highlight_only.setChecked(False)
            self.filter_bar.set_severities(set(ALL_SEVERITIES))
            return
        cls = SeverityClass(int(link))
        group = {sev for sev in ALL_SEVERITIES if severity_class(sev) == cls}
        selected = self.filter_bar.selected_severities()
        if QApplication.keyboardModifiers() & Qt.ControlModifier:
            values = selected - group if group <= selected else selected | group
        else:
            values = set(ALL_SEVERITIES) if selected == group else group
        self.filter_bar.set_severities(values)

    @Slot()
    def _histogram_tick(self) -> None:
        if self._zoom is None and not self.queries.is_pending(self._hist_request) and self.isVisible():
            # Without new or deleted rows only the sliding time window changes, so refresh it rarely.
            if self._data_version() != self._hist_version or _now_ms() - self._hist_at_ms >= IDLE_HISTOGRAM_MS:
                self._request_histogram()

    def _update_marker(self) -> None:
        top = self.model.row_at(self.table.rowAt(0))
        bottom_index = self.table.rowAt(self.table.viewport().height() - 1)
        bottom = self.model.row_at(bottom_index if bottom_index >= 0 else self.model.rowCount() - 1)
        self.minimap.set_visible_range(min(top.received_at, bottom.received_at) if top and bottom else None,
                                      max(top.received_at, bottom.received_at) if top and bottom else None)
        self._update_selection_marker()

    # ------------------------------------------------------------ navigation
    def _compare_log_status(self, text: str) -> None:
        self.search_result.setText(text)
        self.search_result.setToolTip(text)
        self.statusBar().showMessage(text, 15000)

    @Slot(object)
    def open_compare_log(self, message: object) -> None:
        """Open a comparison's exact source cursor, keeping paging and UI filters aligned."""
        self.show_page("logs")
        self.set_live(False)
        cursor = getattr(message, "cursor", None)
        source = getattr(message, "source_path", None)
        if (not isinstance(cursor, tuple) or len(cursor) != 2
                or not all(type(value) is int for value in cursor) or not isinstance(source, Path)):
            self._compare_log_status(tr("Original log message is unavailable"))
            return
        source = source.resolve()
        if source != self._db_path.resolve():
            self._compare_log_status(tr("Original log message belongs to another database"))
            return
        self._custom_timer.stop()
        self.filter_bar._debounce.stop()
        self.queries.new_generation()
        generation = self.queries.generation
        self.log_view.cancel()
        self._reset_search()
        self._reset_highlight_navigation()
        state = self.filter_bar.state()
        zoom, range_index, custom = self._zoom, self.range_combo.currentIndex(), self.custom_bounds()
        f = self.list_filter()
        range_bounds = _range_bounds(_now_ms(), self._range_duration(), custom)

        def contains(bounds: Bounds) -> bool:
            start, end = bounds
            return (start is None or cursor[0] >= start) and (end is None or cursor[0] < end)

        reset_zoom = zoom is not None and not contains(zoom)
        reset_range = not contains(range_bounds) and (zoom is None or reset_zoom)
        bounds = (None, None) if reset_range else (range_bounds if reset_zoom else (f.start_ms, f.end_ms))
        self._compare_log_status(tr("Opening original log message…"))

        def has_anchor(context) -> bool:
            # fetch_context can return the preceding neighbour when the anchor is absent.
            return bool(context[1] and context[1][0].cursor == cursor)

        def job(runner: QueryRunner):
            context = runner.fetch_context(f, cursor, PAGE_SIZE + 1, PAGE_SIZE // 2 + 1)
            if has_anchor(context):
                return context, False
            event = runner.get_event(cursor[1])
            if event is None or event.received_at != cursor[0]:
                return None, False
            base = f.with_time(None, None)
            reset_filters = not has_anchor(runner.fetch_context(base, cursor, 1, 0))
            target_filter = (EventFilter() if reset_filters else base).with_time(*bounds)
            context = runner.fetch_context(target_filter, cursor, PAGE_SIZE + 1, PAGE_SIZE // 2 + 1)
            return (context if has_anchor(context) else None), reset_filters

        def is_current() -> bool:
            return (generation == self.queries.generation and source == self._db_path.resolve()
                    and state == self.filter_bar.state() and zoom == self._zoom
                    and range_index == self.range_combo.currentIndex() and custom == self.custom_bounds())

        def apply(result) -> None:
            if not is_current():
                return
            context, reset_filters = result
            if context is None:
                self._compare_log_status(tr("Original log message no longer exists"))
                return
            changes = []
            if reset_filters:
                answer = QMessageBox.question(
                    self, tr("Open original log message"),
                    tr("The original message is excluded by the active filters. Opening it will "
                       "disable filter rules (their definitions are retained), select all severities "
                       "and facilities, clear quick filters, and turn off highlight-only filtering. "
                       "These changes also apply to subsequent paging. Continue?"),
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                # The modal dialog runs an event loop: the source or filters may change meanwhile.
                if not is_current():
                    return
                if answer != QMessageBox.Yes:
                    self._compare_log_status(tr("Opening original log message cancelled; filters unchanged"))
                    return
                # Retain rule definitions: users can re-enable them after inspecting the source.
                with QSignalBlocker(self.filter_bar):
                    for row in self.filter_bar.rule_rows:
                        row.enabled.setChecked(False)
                    self.filter_bar.set_severities(set(ALL_SEVERITIES))
                    self.filter_bar.set_facilities(None)
                    self.filter_bar.highlight_only.setChecked(False)
                    for column in self.filter_bar.quick_buttons:
                        self.filter_bar.set_quick(column, set())
                self.filter_bar._debounce.stop()
                changes.append(tr("filters disabled (rules retained; severity, facility, quick filters and highlight-only cleared)"))
                self._update_panel_counts()
            if reset_zoom:
                self._zoom = None
                self.reset_zoom_action.setEnabled(False)
                changes.append(tr("zoom reset"))
            if reset_range:
                with QSignalBlocker(self.range_combo):
                    self.range_combo.setCurrentIndex(len(RANGE_PRESETS) - 1)
                self._range_index = self.range_combo.currentIndex()
                self.custom_range.hide()
                changes.append(tr("time range changed to All"))
            self._update_mode_label()
            self.log_view.show_context(context)
            text = tr("Original log message selected")
            if changes:
                text += " · " + "; ".join(changes)
            self._compare_log_status(text)
            self._request_histogram()

        self.queries.submit(job, apply)

    def _reset_search(self) -> None:
        self._search_revision += 1
        self._search_cursor = None
        self.search_result.clear()
        enabled = bool(self.search_text.text().strip())
        self.search_next.setEnabled(enabled)
        self.search_previous.setEnabled(enabled)

    def _reset_highlight_navigation(self, *_args) -> None:
        self._highlight_revision += 1
        self._highlight_cursor = None

    def find_highlight(self, rule: HighlightRule, newer: bool = False) -> None:
        if not rule.parts:
            return
        self.set_live(False)
        self.queries.new_generation()
        self.log_view.cancel()
        self._highlight_revision += 1
        revision = self._highlight_revision
        cursor = self._highlight_cursor
        f = self.list_filter()
        self.search_result.setText(tr("Searching highlight matches…"))

        def job(runner: QueryRunner):
            hit = runner.find_highlight_match(f, rule, cursor, newer=bool(cursor and newer))
            context = None if hit is None else runner.fetch_context(
                f, hit.cursor, PAGE_SIZE + 1, PAGE_SIZE // 2 + 1)
            return hit, context

        def apply(result) -> None:
            if revision != self._highlight_revision:
                return
            hit, context = result
            if hit is None:
                self.search_result.setText(tr("No more highlight matches") if cursor
                                           else tr("No highlight matches"))
                return
            self._highlight_cursor = hit.cursor
            self.log_view.show_context(context)
            self.search_result.setText(tr("Highlight match selected"))

        self.queries.submit(job, apply)
        self._request_histogram()

    def find_text(self, *, newer: bool = False) -> None:
        self.show_page("logs")
        text = self.search_text.text().strip()
        if not text:
            return
        self.set_live(False)
        self.queries.new_generation()
        self.log_view.cancel()
        revision = self._search_revision
        f, options, cursor = self.list_filter(), self.search_options.options(), self._search_cursor
        if self.search_options.error():
            self.search_result.setText(tr("Invalid regex"))
            return
        self.search_result.setText(tr("Searching…"))

        def job(runner: QueryRunner):
            hit = runner.find_match(f, text, TEXT_MODE_SUBSTRING, cursor,
                                    newer=newer if cursor else False, options=options)
            context = None if hit is None else runner.fetch_context(
                f, hit.cursor, PAGE_SIZE + 1, PAGE_SIZE // 2 + 1)
            return hit, context

        def apply(result) -> None:
            if revision != self._search_revision:
                return
            hit, context = result
            if hit is None:
                self.search_result.setText(tr("No more matches") if cursor else tr("No matches"))
                return
            self._search_cursor = hit.cursor
            self.log_view.show_context(context)
            self.search_result.setText(tr("Match selected"))

        self.queries.submit(job, apply)
        self._request_histogram()

    @property
    def _live(self) -> bool:
        return self.log_view.live

    @Slot(bool)
    def set_live(self, live: bool) -> None:
        self.log_view.set_live(live)

    def _live_changed(self, live: bool) -> None:
        self.live_action.setChecked(live)
        if live:
            self._zoom = None
            self.reset_zoom_action.setEnabled(False)
            self._update_mode_label()
            self.refresh_all()
        self._update_mode_label()

    @Slot("qlonglong")
    def jump_to_time(self, time_ms: int) -> None:
        self.set_live(False)
        self.queries.new_generation()
        self._reset_search()
        self.log_view.cancel()
        self.log_view.load_around(time_ms)
        self._request_histogram()

    @Slot("qlonglong", "qlonglong")
    def zoom_to(self, start_ms: int, end_ms: int) -> None:
        if end_ms <= start_ms:
            return
        self.set_live(False)
        self._zoom = (start_ms, end_ms)
        self.reset_zoom_action.setEnabled(True)
        self._update_mode_label()
        self.refresh_all()

    @Slot()
    def reset_zoom(self) -> None:
        self._zoom = None
        self.reset_zoom_action.setEnabled(False)
        self._update_mode_label()
        self.refresh_all()

    def _range_index_changed(self, index: int) -> None:
        if index == CUSTOM_RANGE_INDEX and self._range_index != CUSTOM_RANGE_INDEX:
            # continue from what was visible: preset start as Von, Bis open
            now = _now_ms()
            duration = RANGE_PRESETS[self._range_index][1]
            self._set_custom(None if duration is None else now - duration, None)
        self._range_changed()

    def _range_changed(self) -> None:
        self._custom_timer.stop()
        self._range_index = self.range_combo.currentIndex()
        self.custom_range.setVisible(self._range_index == CUSTOM_RANGE_INDEX)
        self._zoom = None
        self.reset_zoom_action.setEnabled(False)
        self._update_mode_label()
        self.refresh_all()

    def _set_custom(self, start_ms: int | None, end_ms: int | None) -> None:
        now = QDateTime.fromMSecsSinceEpoch(_now_ms())
        for check, edit, value in ((self.range_from_check, self.range_from, start_ms),
                                   (self.range_to_check, self.range_to, end_ms)):
            for widget in (check, edit):
                widget.blockSignals(True)
            check.setChecked(value is not None)
            edit.setDateTime(now if value is None else QDateTime.fromMSecsSinceEpoch(value))
            edit.setEnabled(value is not None)
            for widget in (check, edit):
                widget.blockSignals(False)

    def _custom_edited(self) -> None:
        self.range_from.setEnabled(self.range_from_check.isChecked())
        self.range_to.setEnabled(self.range_to_check.isChecked())
        if (self.range_from_check.isChecked() and self.range_to_check.isChecked()
                and self.range_to.dateTime() < self.range_from.dateTime()):
            sender = self.sender()
            moved, anchor = ((self.range_from, self.range_to) if sender is self.range_to
                             else (self.range_to, self.range_from))
            moved.blockSignals(True)
            moved.setDateTime(anchor.dateTime())
            moved.blockSignals(False)
        self._custom_timer.start()

    @Slot()
    def clear_view(self) -> None:
        """Show only rows received from now on; storage is untouched."""
        self.show_page("logs")
        self._set_custom(_now_ms(), None)
        self.range_combo.blockSignals(True)
        self.range_combo.setCurrentIndex(CUSTOM_RANGE_INDEX)
        self.range_combo.blockSignals(False)
        self.model.reset_rows([], has_older=False, has_newer=False)
        self.details.clear()
        if not self._live:
            self.log_view.set_live(True, notify=False)  # _range_changed reloads once
            self.live_action.setChecked(True)
        self._range_changed()

    def _source_changed(self, path: Path, label: str) -> None:
        """Show the live database or a loaded archive; receiving continues unchanged."""
        if path != self._db_path:
            self._clear_compare_marks(notify=False)
        was_archive = bool(self._source_label)
        self._db_path, self._source_label = path, label
        for client in (self.queries, self.statistics_queries, self.value_queries, self.facet_queries):
            client.set_db_file(path)
        if self._analysis_page is not None:
            self._analysis_page.queries.set_db_file(path)
        if self._compare_page is not None:
            self._compare_page.refresh(DatabaseBootCompareService(path, self.service.settings.boot_marker))
        if self._export_dialog is not None:
            self._export_dialog._db_path = path
        # Relative ranges ("last hour") would hide an archive: show all of it.
        if label and not was_archive:
            self._live_range_index = self.range_combo.currentIndex()
        index = len(RANGE_PRESETS) - 1 if label else self._live_range_index
        self.range_combo.blockSignals(True)
        self.range_combo.setCurrentIndex(index)
        self.range_combo.blockSignals(False)
        # Cursors of the old source must not reach the live tick of the new one.
        self.model.reset_rows([], has_older=False, has_newer=False)
        self.details.clear()
        self._range_changed()

    def _update_mode_label(self) -> None:
        text, tip = status_text.mode(self._live)
        if self._source_label:
            text = f"<b>{html.escape(self._source_label)}</b> · {text}"
            tip = tr("Showing an archive. New messages are still received and stored "
                     "in the live data.") + "\n" + tip
        if self._zoom:
            text += f" · Zoom {format_ts(self._zoom[0])[11:19]} – {format_ts(self._zoom[1])[11:19]}"
            tip += f"\nZoom: {format_ts(self._zoom[0])[:19]} – {format_ts(self._zoom[1])[:19]}"
        custom = self.custom_bounds()
        if custom and custom[0] is not None and custom[1] is None:
            text += f" · {tr('from')} {format_ts(custom[0])[11:19]}"
            tip += tr("\nRange from {time}; older messages are hidden but still stored.",
                      time=format_ts(custom[0])[:19])
        self.mode_label.setText(text)
        self.mode_label.setToolTip(tip)

    # ---------------------------------------------------------------- details
    def _selection_changed(self) -> None:
        selected = self.table.selectionModel().selectedRows()
        self.copy_action.setEnabled(bool(selected))
        self.show_inspector_action.setEnabled(bool(selected))
        self._update_compare_actions(len(selected))
        self._update_selection_marker()
        if len(selected) > 1:
            self.set_live(False)

    def _update_compare_actions(self, selected_count: int | None = None) -> None:
        if selected_count is None:
            selected_count = len(self.table.selectionModel().selectedRows())
        count = len(self._compare_markers)
        self.mark_compare_action.setEnabled(selected_count > 0)
        self.clear_compare_marks_action.setEnabled(count > 0)
        self.clear_compare_marks_button.setVisible(count > 0)
        self.compare_selection_bar.setVisible(count > 0 or selected_count == 2)
        if count == 2 or (count == 1 and selected_count != 2):
            self.compare_selected_action.setText(tr("Compare marked positions ({count}/2)", count=count))
        else:
            self.compare_selected_action.setText(tr("Compare selected logs"))
        self.compare_selected_action.setEnabled(count == 2 or selected_count == 2)

    def _mark_compare_position(self) -> None:
        row = self.model.row_at(self.table.currentIndex().row())
        if row is None:
            self.statusBar().showMessage(tr("Select a log message to mark."), 5000)
            return
        if len(self._compare_markers) == 2:
            self._compare_markers.clear()
        if any(mark.cursor == row.cursor for mark in self._compare_markers):
            self.statusBar().showMessage(tr("This log position is already marked."), 5000)
            return
        self._compare_markers.append(row)
        self._update_compare_actions()
        self.statusBar().showMessage(
            tr("Comparison position {count}/2 marked.", count=len(self._compare_markers)), 5000)

    def _clear_compare_marks(self, *, notify: bool = True) -> None:
        self._compare_markers.clear()
        self._update_compare_actions()
        if notify:
            self.statusBar().showMessage(tr("Comparison marks cleared."), 5000)

    def compare_log_positions(self) -> None:
        if len(self._compare_markers) == 2:
            rows = list(self._compare_markers)
        else:
            indexes = self.table.selectionModel().selectedRows()
            if len(indexes) != 2:
                self.statusBar().showMessage(tr("Select or mark two log messages to compare."), 5000)
                return
            first, second = (self.model.row_at(index.row()) for index in indexes)
            if first is None or second is None:
                self.statusBar().showMessage(tr("Selected log messages are no longer available."), 5000)
                return
            rows = sorted((first, second), key=lambda row: row.cursor)
        self.show_page("compare")
        page = self._compare_page
        if page is None:
            raise RuntimeError("Comparison page could not be opened")
        page.compare_selected(rows[0], rows[1])

    def _update_selection_marker(self) -> None:
        times = []
        for index in self.table.selectionModel().selectedRows():
            row = self.model.row_at(index.row())
            if row is not None:
                times.append(row.received_at)
        self.minimap.set_selected_times(tuple(times))

    def select_all_loaded_rows(self) -> None:
        self.show_page("logs")
        self.table.setFocus()
        self.table.selectAll()

    def copy_selected_rows(self) -> None:
        rows = [index.row() for index in self.table.selectionModel().selectedRows()]
        if not rows:
            return
        self.show_page("logs")
        self.table.setFocus()
        QApplication.clipboard().setText(self.model.copy_text(
            rows, include_time_diff=not self.table.isColumnHidden(TIME_DIFF_COLUMN)))
        self.statusBar().showMessage(tr("Copied {count} rows", count=len(rows)), 5000)

    # ----------------------------------------------------------------- status
    def _show_status_popup(self, widget: QWidget) -> None:
        popup = self.status_popups[widget]
        if widget is self.mode_label:
            action = tr("Disable autoscroll") if self._live else tr("Enable autoscroll")
            popup.set_text(
                f"<p>{html.escape(self.mode_label.toolTip()).replace(chr(10), '<br>')}</p>"
                f'<p><a href="status:autoscroll">{action}</a></p>')
        elif widget is self.listener_label:
            snap = self.service.snapshot()
            address = snap.listener_display_address or tr("Receiving stopped")
            error = f"<p>{html.escape(snap.listener_error)}</p>" if snap.listener_error else ""
            popup.set_text(
                f"<p>{html.escape(address)}</p>{error}<p>" + tr(
                    "Devices send syslog to the displayed listening address and port. UDP does not "
                    "confirm delivery and can lose messages. UDP and plain TCP are unencrypted; "
                    "TLS encrypts the connection. Reception continues independently of autoscroll.") +
                '</p><p><a href="status:receiving">' +
                (tr("Stop receiving") if self.service.listening else tr("Start receiving")) +
                '</a><br><a href="status:settings">' + tr("Settings") + '</a></p>')
        elif widget is self.firewall_label:
            popup.set_text(
                f"<p>{html.escape(self.firewall_label.toolTip()).replace(chr(10), '<br>')}</p>"
                f'<p><a href="status:firewall">{tr("Click for details")}</a><br>'
                f'<a href="status:recheck">{tr("Check again")}</a></p>')
        elif widget is self.mcp_label:
            popup.set_text(
                f"<p>{html.escape(self.mcp_label.toolTip()).replace(chr(10), '<br>')}</p>"
                "<p>" + tr(
                    "The MCP indicator is a read-only helper for AI assistants on this PC. Click it "
                    "to copy the connection settings, or turn the server off in Settings. There is no "
                    "password: other programs on this PC can read stored messages. Your AI tool may "
                    "send queried text to an external provider.") + "</p>"
                f'<p><a href="status:mcp">{tr("Copy configuration")}</a><br>'
                f'<a href="status:settings">{tr("Settings")}</a></p>')
        elif widget is self.update_label:
            popup.set_text(
                f"<p>{html.escape(self.update_label.toolTip())}</p>"
                f'<p><a href="status:update">{tr("Open the latest release")}</a></p>')
        elif widget is self.zoom_label:
            popup.set_text(
                f"<p>{html.escape(self.zoom_label.toolTip())}</p>"
                f'<p><a href="status:zoom">{tr("Reset zoom")}</a></p>')
        popup.show_for(widget)

    def _status_popup_link(self, link: str) -> None:
        if link == "status:autoscroll":
            self.live_action.setChecked(not self._live)
        elif link == "status:receiving":
            self.listen_action.trigger()
        elif link == "status:settings":
            self.open_settings()
        elif link == "status:firewall":
            self.show_firewall_details()
        elif link == "status:recheck":
            self.check_firewall()
        elif link == "status:mcp":
            self.show_mcp_details()
        elif link == "status:update":
            self._open_update("")
        elif link == "status:zoom":
            self.zoom_controller.set_zoom(1.0)

    @Slot()
    def _update_status(self) -> None:
        snap = self.service.snapshot()
        rates = self._rate_tracker.update(snap)
        self._show_listener_state(snap)
        self._show_mcp_state()
        text, tip = status_text.counters(snap, rates, compact=self.zoom_controller.factor > 1.0)
        self.counter_label.setText(text)
        self.counter_label.setToolTip(tip)
        self.status_popups[self.counter_label].set_text(status_text.counters_explanation(snap, rates))
        max_bytes = self.service.settings.max_storage_bytes
        archive_max = self.service.settings.archive_max_bytes
        self.storage_label.setText(status_text.storage(snap, max_bytes, archive_max))
        warning = status_text.storage_tooltip(snap)
        click = tr("Click for an explanation")
        self.storage_label.setToolTip(f"{warning}\n{click}" if warning else click)
        self.storage_info.set_text(status_text.storage_explanation(snap, max_bytes, archive_max))
        if self.tray:
            self.tray.update_status(snap)

    def _show_listener_state(self, snap: StatsSnapshot) -> None:
        listening = self.service.listening
        self.listen_action.setChecked(listening)
        self.listen_action.setText(tr("Stop receiving") if listening else tr("Start receiving"))
        self.listener_label.setText(status_text.listener(snap, listening))

    def _toggle_listener(self, checked: bool) -> None:
        if checked:
            if not self.service.start_listener():
                QMessageBox.warning(self, tr("Receiving"), self.service.snapshot().listener_error +
                                    "\n\n" + tr("Change the port in Settings or stop the process using it."))
        else:
            self.service.stop_listener()
        self._update_status()
        self.check_firewall()

    # --------------------------------------------------------------- firewall
    @Slot()
    def check_firewall(self) -> None:
        settings = self.service.settings
        self.firewall.request(*settings.firewall_scope)

    @Slot(object)
    def _apply_firewall(self, check: FirewallCheck) -> None:
        self._firewall_check = check
        html, tip = status_text.firewall(check)
        self.firewall_label.setText(html)
        self.firewall_label.setToolTip(tip)
        if check.level >= Level.WARNING and check.level > self._firewall_warned_level:
            log.warning("Firewall: %s – %s", check.summary, "; ".join(check.details))
            if self.tray:
                self.tray.show_warning(f"{APP_DISPLAY_NAME} – Firewall", check.summary)
        if check.level != Level.UNKNOWN:
            self._firewall_warned_level = check.level

    @Slot()
    def show_firewall_details(self, _link: str = "") -> None:
        check = self._firewall_check
        if check is None:
            return
        box = QMessageBox(self)
        box.setWindowTitle(tr("Firewall check"))
        box.setIcon({Level.OK: QMessageBox.Information, Level.WARNING: QMessageBox.Warning,
                     Level.ERROR: QMessageBox.Critical}.get(check.level, QMessageBox.Question))
        box.setText(check.summary)
        lines, command = remedy(check, self.service.settings.port, current_programs()[0])
        hints = [*check.details, *([""] if lines else []), *lines,
                 "", tr("Reading requires no administrator rights; nothing is changed.")]
        box.setInformativeText("\n".join(hints))
        box.setTextInteractionFlags(Qt.TextSelectableByMouse)
        copy_button = box.addButton(tr("Copy command"), QMessageBox.ActionRole) if command else None
        recheck_button = box.addButton(tr("Check again"), QMessageBox.ActionRole)
        box.addButton(QMessageBox.Close)
        box.exec()
        if copy_button is not None and box.clickedButton() is copy_button:
            QApplication.clipboard().setText(command)
        elif box.clickedButton() is recheck_button:
            self.check_firewall()

    # -------------------------------------------------------------------- MCP
    def _show_mcp_state(self) -> None:
        self.mcp_label.setVisible(self.mcp is not None)
        html, tip = status_text.mcp(self.mcp)
        if html != self.mcp_label.text():
            self.mcp_label.setText(html)
            self.mcp_label.setToolTip(tip)

    @Slot()
    def show_mcp_details(self, _link: str = "") -> None:
        mcp = self.mcp
        if mcp is None:
            return
        port = mcp.port or self.service.settings.mcp_port
        snippet = json.dumps(client_config(port, mcp.host), indent=2)
        box = QMessageBox(self)
        box.setWindowTitle(tr("MCP server"))
        box.setIcon(QMessageBox.Information if mcp.running or not mcp.enabled else QMessageBox.Warning)
        if mcp.running:
            box.setText(tr("MCP server is running: {url}", url=mcp.url))
        elif mcp.enabled:
            box.setText(tr("MCP server is not running: {error}", error=mcp.error))
        else:
            box.setText(tr("MCP server is disabled (Settings)."))
        intro = tr("AI assistants (e.g. GitHub Copilot in VS Code) can read stored syslog messages, "
                   "for example “show all messages since the last reboot.”\n\n"
                   "Only accessible locally (127.0.0.1), read-only, and unauthenticated: other local "
                   "programs can also retrieve messages. Depending on the AI integration, queried "
                   "messages may be sent to an external provider.\n\n"
                   "VS Code: run “MCP: Open User Configuration” and add:\n\n")
        if not mcp.host.startswith("127."):
            intro = intro.replace(
                tr("Only accessible locally (127.0.0.1), read-only, and unauthenticated: other local "
                   "programs can also retrieve messages."),
                tr("Listening on {address}: read-only and unauthenticated – every computer that can "
                   "reach this port can retrieve messages. Other computers use this computer's "
                   "IP address instead of 127.0.0.1 in the URL.", address=f"{mcp.host}:{port}"))
        box.setInformativeText(intro + snippet)
        box.setTextInteractionFlags(Qt.TextSelectableByMouse)
        copy_button = box.addButton(tr("Copy configuration"), QMessageBox.ActionRole)
        box.addButton(QMessageBox.Close)
        box.exec()
        if box.clickedButton() is copy_button:
            QApplication.clipboard().setText(snippet)

    # --------------------------------------------------------------- settings
    def show_quit_popup(self) -> None:
        if not hasattr(self, "quit_popup"):
            self.quit_popup = QFrame(self, Qt.Popup)
            self.quit_popup.setFrameShape(QFrame.StyledPanel)
            self.quit_popup.setAccessibleName(tr("Minimize or quit"))
            layout = QHBoxLayout(self.quit_popup)
            layout.setContentsMargins(12, 10, 12, 10)
            layout.setSpacing(10)
            self.minimize_button = QPushButton(
                tr("Minimize to tray") if self.tray else tr("Minimize window"))
            self.minimize_button.setToolTip(tr("Receiving, storage and running jobs continue."))
            self.exit_button = QPushButton(tr("Quit application"))
            self.exit_button.setToolTip(tr("Stops receiving and running jobs, then closes the application."))
            self.exit_button.setStyleSheet(
                "QPushButton { background: #b42318; color: white; border: 1px solid #b42318; "
                "border-radius: 4px; padding: 6px 10px; }"
                "QPushButton:hover { background: #912018; }"
                "QPushButton:pressed { background: #731912; }"
                "QPushButton:focus { border: 2px solid palette(highlight); }")
            for button in (self.minimize_button, self.exit_button):
                button.setMinimumHeight(32)
                button.clicked.connect(self.quit_popup.hide)
                layout.addWidget(button)
            self.minimize_button.clicked.connect(self.minimize_application)
            self.exit_button.clicked.connect(lambda: self.quit_application())
        anchor = self.sidebar.buttons["quit"]
        self.quit_popup.adjustSize()
        pos = anchor.mapToGlobal(QPoint(anchor.width() + 6, 0))
        area = anchor.screen().availableGeometry()
        pos.setX(max(area.left(), min(pos.x(), area.right() - self.quit_popup.width() + 1)))
        pos.setY(max(area.top(), min(pos.y(), area.bottom() - self.quit_popup.height() + 1)))
        self.quit_popup.move(pos)
        self.quit_popup.show()
        self.minimize_button.setFocus()

    def show_page(self, name: str) -> None:
        if name == "quit":
            self.show_quit_popup()
            return
        if name not in PAGES:
            raise ValueError(f"Unknown page: {name}")
        if name not in self._pages:
            if name == "analysis":
                dialog = AnalysisPage(self._db_path, self.list_filter, self)
                self._analysis_page = dialog
            elif name == "compare":
                dialog = BootCompareDialog(
                    DatabaseBootCompareService(self._db_path, self.service.settings.boot_marker),
                    self, embedded=True)
                dialog.open_log_requested.connect(self.open_compare_log)
                self._compare_page = dialog
            elif name == "import":
                dialog = ImportDialog(self.service.db_path, self, embedded=True)
                dialog.imported.connect(self.refresh_all)
                self._import_dialog = dialog
            elif name == "export":
                dialog = ExportDialog(self._db_path, self.service.settings.boot_marker,
                                      self.filter_bar.current_filter(), self, embedded=True)
                self._export_dialog = dialog
            elif name == "validation":
                dialog = DiagnosticsDialog(self, ui_state=self._ui_state, embedded=True)
                self._diagnostics_dialog = dialog
            elif name == "settings":
                dialog = SettingsDialog(self.service.settings, self, embedded=True)
                self._settings_page = dialog
                dialog.applied.connect(self.apply_settings)
                dialog.help_requested.connect(self.open_app_link)
            elif name == "about":
                dialog = AboutDialog(self, embedded=True)
            page = QWidget()
            page_layout = QVBoxLayout(page)
            title = QLabel(dialog.windowTitle())
            title.setTextFormat(Qt.PlainText)
            font = title.font()
            font.setPointSizeF(font.pointSizeF() * 1.4)
            font.setBold(True)
            title.setFont(font)
            page_layout.addWidget(title)
            scroll = QScrollArea(widgetResizable=True)
            scroll.setFrameShape(QScrollArea.NoFrame)
            content_widths = {"settings": 860, "import": 1000, "export": 1000, "validation": 1000}
            if name in content_widths:
                dialog.setMaximumWidth(content_widths[name])
                content = QWidget()
                content_layout = QVBoxLayout(content)
                content_layout.setContentsMargins(0, 0, 0, 0)
                content_layout.addWidget(dialog)
                content_layout.setAlignment(dialog, Qt.AlignTop)
                content_layout.addStretch(1)
                scroll.setWidget(content)
            else:
                scroll.setWidget(dialog)
            page_layout.addWidget(scroll, 1)
            self._pages[name] = page
            self.pages.addWidget(page)
        if name == "export" and self._export_dialog is not None and self._export_dialog.worker is None:
            self._export_dialog._filters = self.filter_bar.current_filter()
            self._export_dialog._boot_marker = self.service.settings.boot_marker
        self.current_page = name
        self.pages.setCurrentWidget(self._pages[name])
        if hasattr(self, "tools_group"):
            self.tools_group.setVisible(name == "logs")
        for key in PAGES:
            self.sidebar.buttons[key].defaultAction().setChecked(key == name)
        if name == "analysis":
            self._analysis_page.analyze()

    @Slot()
    def go_to_latest(self) -> None:
        self.show_page("logs")
        self.log_view.mark_seen()
        self._zoom = None
        self.reset_zoom_action.setEnabled(False)
        self.refresh_all()

    @Slot()
    def open_export(self) -> None:
        self.show_page("export")

    @Slot()
    def open_settings(self) -> None:
        self.show_page("settings")

    def apply_settings(self, new: Settings) -> None:
        old = self.service.settings
        try:
            save_settings(self._settings_path, new)
        except OSError as exc:
            QMessageBox.critical(self, tr("Settings"), tr("Could not save settings: {error}", error=exc))
            return
        if not self.service.apply_settings(new):
            QMessageBox.warning(self, tr("Receiving"), self.service.snapshot().listener_error)
        if self._compare_page is not None and new.boot_marker != old.boot_marker:
            self._compare_page.refresh(DatabaseBootCompareService(self._db_path, new.boot_marker))
        self.update_checker.set_enabled(new.update_check_enabled)
        if not new.update_check_enabled:
            self.update_label.hide()
        apply_theme(new.theme)
        if self.model.rowCount():
            self.model.dataChanged.emit(
                self.model.index(0, 0), self.model.index(self.model.rowCount() - 1, self.model.columnCount() - 1),
                [Qt.BackgroundRole, Qt.ForegroundRole])
        self.minimap.update()
        if self.minimap.histogram is not None:
            self._apply_histogram(self.minimap.histogram)
        self._update_mode_label()
        if self.mcp is not None and not self.mcp.apply(new):
            QMessageBox.warning(self, tr("MCP server"), self.mcp.error)
        self._show_mcp_state()
        if new.data_dir != old.data_dir:
            QMessageBox.information(self, tr("Data directory"),
                                    tr("The new data directory will be used after restarting the application."))
        if new.language != language():
            QMessageBox.information(
                self, tr("Language"),
                tr("The language will change after restarting the application."))
        self._update_status()
        self.check_firewall()

    @Slot()
    def show_about(self) -> None:
        self.show_page("about")

    @Slot()
    def show_storage_help(self) -> None:
        self.open_app_link(HELP_STORAGE)

    @Slot(str)
    def open_app_link(self, link: str) -> None:
        if link == SETTINGS_BUDGET:
            self._open_setting("budget")
            return
        if link == SETTINGS_ARCHIVE:
            self._open_setting("archive_budget")
            return
        if not link.startswith("help:"):
            return
        self.show_page("about")
        about = self._pages["about"].findChild(AboutDialog)
        about.follow_link(link)

    def open_diagnostics(self) -> None:
        self.show_page("validation")

    # -------------------------------------------------------------- lifecycle
    @Slot()
    def minimize_application(self) -> None:
        self._save_ui_state()
        if self.tray:
            self.hide()
            self.tray.notify_hidden_once()
        else:
            self.showMinimized()

    def show_and_raise(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.refresh_all()

    @Slot()
    def quit_application(self) -> None:
        self._quitting = True
        self.close()
        QApplication.quit()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._save_ui_state()
        if self.tray and not self._quitting:
            event.ignore()
            self.hide()
            self.tray.notify_hidden_once()
            return
        event.accept()

    def shutdown(self) -> None:
        """Stop timers and the query thread; the capture service is closed by the caller."""
        self._ui_stopped = True
        self._rules_height_timer.stop()
        for card in self.tool_cards.values():
            card.width_animation.stop()
            card.panel.animation.stop()
        self.sidebar.width_animation.stop()
        self.update_checker.shutdown()
        if self._analysis_page is not None:
            self._analysis_page.shutdown()
        if self._compare_page is not None:
            self._compare_page.shutdown(wait=True)
        if self._export_dialog is not None:
            self._export_dialog.shutdown()
        if self._import_dialog is not None:
            self._import_dialog.shutdown()
        if self._diagnostics_dialog is not None:
            self._diagnostics_dialog.shutdown()
        for timer in self._timers:
            timer.stop()
        self._highlight_timer.stop()
        self.log_view.shutdown()
        self.inspector_controller.shutdown()
        self.queries.shutdown()
        self.value_queries.shutdown()
        self.facet_queries.shutdown()
        self.watch_queries.shutdown()
        self.source_selector.shutdown()
        if self.tray:
            self.tray.hide()

    def _save_ui_state(self) -> None:
        s = self._ui_state
        s.setValue("geometry", self.saveGeometry())
        s.setValue("window_state", self.saveState())
        if not self.inspector.isHidden():
            self._inspector_splitters[self._inspector_position] = self.splitter.saveState()
        for position, state in self._inspector_splitters.items():
            s.setValue(f"{position}_inspector_splitter", state)
        s.setValue("inspector_position", self._inspector_position)
        s.setValue("inspector_visible", self.inspector_action.isChecked())
        s.setValue("minimap_visible", self.minimap_action.isChecked())
        for key, action in self.quick_row_actions.items():
            s.setValue(f"quick_row_{key}_visible", action.isChecked())
        s.setValue("statistics_mode", self.inspector.mode)
        s.setValue("statistics_similarity", self.inspector.similarity)
        s.setValue("search_options", json.dumps(asdict(self.search_options.options())))
        s.setValue("columns", self.table.horizontalHeader().saveState())
        s.setValue("visible_columns", json.dumps([
            not self.table.isColumnHidden(index) for index in range(self.model.columnCount())]))
        s.setValue("zoom", self.zoom_controller.factor)
        s.setValue("sidebar_expanded", self.sidebar.expanded)
        s.setValue("range_index", self.range_combo.currentIndex())
        custom = self.custom_bounds() or (None, None)
        s.setValue("range_from", "" if custom[0] is None else str(custom[0]))
        s.setValue("range_to", "" if custom[1] is None else str(custom[1] - 1))
        s.setValue("filters", json.dumps(self.filter_bar.state()))
        s.setValue("highlight_rules", json.dumps(self.highlights.state()))
        s.sync()

    def _restore_ui_state(self) -> None:
        s = self._ui_state
        newest_first = str(s.value("newest_first", True)).lower()
        if newest_first not in ("true", "false", "1", "0"):
            log.warning("Invalid stored message order: %r; using newest at top", newest_first)
            self.statusBar().showMessage(tr("Invalid message order — using newest at top"), 10000)
            newest_first = "true"
        self.log_view.set_newest_first(newest_first in ("true", "1"))
        time_diff_format = s.value("time_diff_format", "duration")
        if time_diff_format not in ("duration", "milliseconds", "compact"):
            log.warning("Invalid stored TimeDiff format: %r; using duration", time_diff_format)
            self.statusBar().showMessage(tr("Invalid TimeDiff format — using duration"), 10000)
            time_diff_format = "duration"
        self.model.set_time_diff_format(time_diff_format)
        self.sidebar.set_expanded(str(s.value("sidebar_expanded", False)).lower() == "true")
        stored_rules = s.value("highlight_rules")
        legacy_popup = str(s.value("highlight_popup", True)).lower() not in ("false", "0")
        try:
            if stored_rules is None:
                # Existing installations retain their texts and purple colour.
                legacy = str(s.value("highlight_text", DEFAULT_HIGHLIGHT))
                self.highlights.restore_state([
                    {"text": legacy, "color": HighlightRule().color, "enabled": True,
                     "popup": legacy_popup}])
            else:
                rules = json.loads(stored_rules)
                if isinstance(rules, list):
                    for rule in rules:
                        if isinstance(rule, dict):
                            rule.setdefault("popup", legacy_popup)
                self.highlights.restore_state(rules)
        except (TypeError, ValueError):
            log.warning("Could not read stored highlights; using defaults")
            self.statusBar().showMessage(tr("Could not read stored highlights — using defaults"), 10000)
            self.highlights.restore_state([{"text": DEFAULT_HIGHLIGHT,
                                           "color": HighlightRule().color, "enabled": True,
                                           "popup": legacy_popup}])
        self.model.set_highlight_rules(self.highlights.rules())
        for key, restore in (("geometry", self.restoreGeometry), ("window_state", self.restoreState),
                             ("columns", self.table.horizontalHeader().restoreState)):
            value = s.value(key)
            if value is not None:
                restore(value)
        self._inspector_splitters = {position: value for position in ("bottom", "right")
                                     if (value := s.value(f"{position}_inspector_splitter")) is not None}
        position = s.value("inspector_position", "bottom")
        if position not in ("bottom", "right"):
            log.warning("Invalid stored inspector position: %r; using bottom", position)
            self.statusBar().showMessage(tr("Invalid inspector layout — using bottom"), 10000)
            position = "bottom"
        self._set_inspector_position(position, restore=True)
        self.inspector_action.setChecked(str(s.value("inspector_visible", True)).lower() == "true")
        self.minimap_action.setChecked(str(s.value("minimap_visible", True)).lower() == "true")
        for key, action in self.quick_row_actions.items():
            default = key in ("severity", "facility")
            action.setChecked(str(s.value(f"quick_row_{key}_visible", default)).lower() == "true")
        self.inspector.set_mode(str(s.value("statistics_mode", "exact")))
        try:
            self.inspector.set_similarity(float(s.value("statistics_similarity", DEFAULT_SIMILARITY)))
        except (TypeError, ValueError):
            pass
        try:
            self.search_options.set_options(MatchOptions(**json.loads(s.value("search_options", "{}"))))
        except (TypeError, ValueError):
            log.warning("Invalid stored search options")
        stored_visibility = s.value("visible_columns")
        if stored_visibility is not None:
            try:
                visibility = json.loads(stored_visibility)
                if isinstance(visibility, list) and len(visibility) == TIME_DIFF_COLUMN:
                    visibility.append(False)
                    header = self.table.horizontalHeader()
                    source = header.visualIndex(TIME_DIFF_COLUMN)
                    time_column = header.visualIndex(0)
                    header.moveSection(source, time_column if source < time_column else time_column + 1)
                if (not isinstance(visibility, list)
                        or len(visibility) != self.model.columnCount()
                        or any(type(value) is not bool for value in visibility)
                        or not any(visibility)):
                    raise ValueError("invalid column visibility")
            except (TypeError, ValueError):
                log.warning("Could not read stored column visibility; showing all columns")
                self.statusBar().showMessage(
                    tr("Could not read stored column visibility — showing all columns"), 10000)
                visibility = [True] * TIME_DIFF_COLUMN + [False]
            for index, visible in enumerate(visibility):
                self.table.setColumnHidden(index, not visible)
        index = int(s.value("range_index", DEFAULT_RANGE_INDEX))
        if 0 <= index <= CUSTOM_RANGE_INDEX:
            if index == CUSTOM_RANGE_INDEX:
                stored = [str(s.value(key, "")) for key in ("range_from", "range_to")]
                self._set_custom(*(int(v) if v.lstrip("-").isdigit() else None for v in stored))
            self.range_combo.blockSignals(True)
            self.range_combo.setCurrentIndex(index)
            self.range_combo.blockSignals(False)
            self._range_index = index
            self.custom_range.setVisible(index == CUSTOM_RANGE_INDEX)
            self._update_mode_label()
        try:
            self.filter_bar.restore_state(json.loads(s.value("filters", "{}")))
            self._update_panel_counts()
        except (TypeError, ValueError):
            log.warning("Could not read stored filters; using defaults")
        try:
            zoom = float(s.value("zoom", 1.0))
            if not MIN_ZOOM <= zoom <= MAX_ZOOM:
                raise ValueError("stored zoom is outside the supported range")
        except (TypeError, ValueError):
            log.warning("Could not read stored zoom; using the default")
            self.statusBar().showMessage(tr("Could not read stored zoom — using 100%"), 10000)
            zoom = 1.0
        self.zoom_controller.set_zoom(zoom)

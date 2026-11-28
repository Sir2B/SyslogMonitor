"""Uniform filter rules with separate severity and facility controls."""

from __future__ import annotations

import logging
from dataclasses import asdict

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QStackedWidget,
    QToolButton, QVBoxLayout, QWidget,
)

from syslog_monitor.events import FACILITY_NAMES, SEVERITY_NAMES
from syslog_monitor.i18n import tr
from syslog_monitor.query import QUICK_FIELDS, TEXT_MODE_WORDS, EventFilter, FilterRule, HighlightRule
from syslog_monitor.ui.flow_layout import FlowLayout
from syslog_monitor.ui.match_options import MatchOptionsBar, options_label
from syslog_monitor.ui.quick_filter import QuickFilterButton

log = logging.getLogger(__name__)

DEBOUNCE_MS = 300
ALL_SEVERITIES: tuple[int | None, ...] = (*range(len(SEVERITY_NAMES)), None)


class RuleRow(QWidget):
    changed = Signal()
    remove_requested = Signal()
    edit_requested = Signal()

    def __init__(self, rule: FilterRule, parent: QWidget) -> None:
        super().__init__(parent)
        self.summary_button = QToolButton()
        self.summary_button.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.summary_button.setStyleSheet(
            "QToolButton { text-align: left; border: none; padding: 3px 5px; }"
        )
        self.edit_button = QToolButton(text="✎")
        self.edit_button.setFixedSize(20, 20)
        self.edit_button.setCheckable(True)
        self.edit_button.setToolTip(tr("Edit filter rule"))
        self.edit_button.setAccessibleName(tr("Edit filter rule"))
        self.remove_button = QToolButton(text="×")
        self.remove_button.setFixedSize(20, 20)
        self.remove_button.setToolTip(tr("Remove filter rule"))
        self.remove_button.setAccessibleName(tr("Remove filter rule"))
        self.chip = QWidget(self)
        self.chip.setObjectName("filter_chip")
        self.editing_label = QLabel(tr("Editing"))
        self.editing_label.setStyleSheet("font-weight: bold; color: palette(highlight);")
        self.editing_label.hide()
        chip_layout = QHBoxLayout(self.chip)
        chip_layout.setContentsMargins(3, 0, 3, 0)
        chip_layout.setSpacing(2)
        chip_layout.addWidget(self.summary_button, 1)
        chip_layout.addWidget(self.editing_label)
        chip_layout.addWidget(self.edit_button)
        chip_layout.addWidget(self.remove_button)
        self.field = QComboBox()
        for label, value in ((tr("Text (all fields)"), "text"), (tr("Message"), "message"),
                             (tr("Sender/IP or host"), "sender"), (tr("Host"), "hostname"),
                             (tr("Application"), "app")):
            self.field.addItem(label, value)
        self.operator = QComboBox()
        for label, value in ((tr("contains"), "contains"), (tr("does not contain"), "not_contains"),
                             (tr("equals"), "equals"), (tr("does not equal"), "not_equals")):
            self.operator.addItem(label, value)
        self.required = QCheckBox(tr("Always AND"))
        self.required.setToolTip(tr("This rule must always match, even when rules are combined with OR."))
        self.required.setChecked(rule.required)
        self.enabled = QCheckBox(tr("Enabled"), checked=rule.enabled)
        self.value = QLineEdit(placeholderText=tr("Filter value …"), clearButtonEnabled=True)
        self.match_options = MatchOptionsBar(rule.options, self.value)
        self.editor = QWidget()
        editor_layout = QHBoxLayout(self.editor)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        for widget in (self.enabled, self.field, self.operator, self.value, self.match_options, self.required):
            editor_layout.addWidget(widget)
        editor_layout.setStretch(3, 1)
        self.editor.hide()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.chip)
        self.field.setCurrentIndex(self.field.findData(rule.field))
        self._update_operators()
        self.operator.setCurrentIndex(self.operator.findData(rule.operator))
        self.value.setText(rule.value)
        self.field.currentIndexChanged.connect(self._field_changed)
        self.operator.currentIndexChanged.connect(self._rule_changed)
        self.value.textChanged.connect(self._rule_changed)
        self.required.toggled.connect(self._rule_changed)
        self.enabled.toggled.connect(self._rule_changed)
        self.match_options.changed.connect(self._rule_changed)
        self.remove_button.clicked.connect(self.remove_requested)
        self.summary_button.clicked.connect(self.edit_requested)
        self.edit_button.clicked.connect(self.edit_requested)
        self._update_options_enabled()
        self._update_summary()

    def rule(self) -> FilterRule:
        options = self.match_options.options()
        return FilterRule(self.field.currentData(), self.operator.currentData(), self.value.text(),
                          self.required.isChecked(), options.case_sensitive, options.whole_word,
                          options.regex, self.enabled.isChecked())

    def _update_options_enabled(self) -> None:
        words = self.operator.currentData() in ("words", "not_words")
        self.match_options.setEnabled(not words)
        self.match_options.setToolTip(
            tr("Word search is case-insensitive and ignores these options.") if words else "")

    def _update_operators(self) -> None:
        self.operator.blockSignals(True)
        try:
            if self.field.currentData() == "text":
                if self.operator.findData("words") < 0:
                    self.operator.addItem(tr("contains all words"), "words")
                    self.operator.addItem(tr("does not contain all words"), "not_words")
            else:
                for value in ("not_words", "words"):
                    index = self.operator.findData(value)
                    if index >= 0:
                        self.operator.removeItem(index)
        finally:
            self.operator.blockSignals(False)

    def _field_changed(self) -> None:
        self._update_operators()
        self._rule_changed()

    def _rule_changed(self, *_args) -> None:
        self._update_options_enabled()
        self._update_summary()
        self.changed.emit()

    def set_editing(self, editing: bool) -> None:
        self.edit_button.setChecked(editing)
        self.edit_button.setText("✓" if editing else "✎")
        label = tr("Close editor") if editing else tr("Edit filter rule")
        self.edit_button.setToolTip(label)
        self.edit_button.setAccessibleName(label)
        self.editing_label.setVisible(editing)
        self._update_summary()

    def _update_summary(self) -> None:
        value = self.value.text().strip() or "…"
        rule = self.rule()
        flags = options_label(rule.options) if rule.uses_options else ""
        required = f" · {tr('Always AND')}" if self.required.isChecked() else ""
        invalid = f" · ⚠ {tr('invalid regex')}" if self.match_options.error() else ""
        text = f"{self.field.currentText()} {self.operator.currentText()}: {value}{flags}{required}{invalid}"
        self.summary_button.setText(text)
        self.summary_button.setToolTip(f"{text}\n{tr('Edit filter rule')}")
        style = "solid" if self.enabled.isChecked() else "dashed"
        border = "2px" if self.edit_button.isChecked() else "1px"
        color = "palette(highlight)" if self.edit_button.isChecked() else "#9aa3ad"
        self.chip.setStyleSheet(
            f"QWidget#filter_chip {{ border: {border} {style} {color}; border-radius: 3px; }}"
        )

class FilterBar(QWidget):
    changed = Signal()
    editor_opened = Signal()
    values_requested = Signal(str)  # column whose quick filter values should be loaded

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._debounce = QTimer(self, singleShot=True, interval=DEBOUNCE_MS)
        self._debounce.timeout.connect(self.changed)

        self.severity_button = QToolButton(popupMode=QToolButton.InstantPopup)
        self._severity_actions: dict[int | None, QAction] = {}
        self.severity_button.setMenu(self._build_severity_menu())

        self.facility = QComboBox()
        self.facility.addItem(tr("All facilities"), None)
        for code, name in enumerate(FACILITY_NAMES):
            self.facility.addItem(f"{name} ({code})", code)
        self._facilities: set[int | None] | None = None
        self._highlight_rules: tuple[HighlightRule, ...] = ()
        self.highlight_only = QCheckBox(tr("Highlighted messages only"))
        self.highlight_only.setToolTip(tr("Match any enabled highlight rule, together with the other filters."))
        self.highlight_only.toggled.connect(self.changed)

        self.quick_buttons: dict[str, QuickFilterButton] = {}
        for column in QUICK_FIELDS:
            button = QuickFilterButton(column, self)
            button.changed.connect(self.changed)
            button.values_requested.connect(self.values_requested)
            self.quick_buttons[column] = button

        self.reset_button = QPushButton(tr("Reset filters"))

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.rule_rows: list[RuleRow] = []
        self._flow_layout = FlowLayout()
        outer.addLayout(self._flow_layout)
        self.other_rules_label = QLabel(self)
        self.add_rule_button = QPushButton(tr("+ Filter rule"))
        self.add_rule_button.setToolTip(tr("Add a filter rule. Empty rules are inactive."))
        self.rules_match = QComboBox()
        self.rules_match.addItem(tr("All rules (AND)"), "all")
        self.rules_match.addItem(tr("Any rule (OR)"), "any")
        dropdown_height = max(self.facility.sizeHint().height(), self.rules_match.sizeHint().height())
        for widget in (self.severity_button, self.facility, self.rules_match, *self.quick_buttons.values()):
            widget.setFixedHeight(dropdown_height)
        self._empty_editor = QWidget()
        self._editors = QStackedWidget()
        self._editors.addWidget(self._empty_editor)
        self._editors.hide()
        outer.addWidget(self._editors)
        self.add_rule_button.clicked.connect(lambda: self.add_rule(expand=True))
        self.rules_match.currentIndexChanged.connect(self.changed)

        self.facility.currentIndexChanged.connect(self._facility_changed)
        self.reset_button.clicked.connect(self.reset)
        self._update_severity_label()
        self._rebuild_flow()

    def add_rule(self, rule: FilterRule = FilterRule(), *, expand: bool = False) -> RuleRow:
        row = RuleRow(rule, self)
        self.rule_rows.append(row)
        self._editors.addWidget(row.editor)
        row.changed.connect(self._debounce.start)
        row.remove_requested.connect(lambda: self.remove_rule(row))
        row.edit_requested.connect(lambda: self.edit_rule(row))
        self._rebuild_flow()
        if expand:
            self.edit_rule(row)
            row.value.setFocus()
        self._debounce.start()
        return row

    def remove_rule(self, row: RuleRow) -> None:
        if self._editors.currentWidget() is row.editor:
            self._editors.setCurrentWidget(self._empty_editor)
            self._editors.hide()
        self._editors.removeWidget(row.editor)
        row.editor.deleteLater()
        self.rule_rows.remove(row)
        row.deleteLater()
        self._rebuild_flow()
        self._debounce.start()

    def edit_rule(self, row: RuleRow) -> None:
        if self._editors.currentWidget() is row.editor:
            self._editors.setCurrentWidget(self._empty_editor)
            self._editors.hide()
            row.set_editing(False)
            self._rebuild_flow()
            return
        for current in self.rule_rows:
            if self._editors.currentWidget() is current.editor:
                current.set_editing(False)
                break
        self._editors.setCurrentWidget(row.editor)
        self._editors.show()
        row.set_editing(True)
        self._rebuild_flow()
        self.editor_opened.emit()

    def _rebuild_flow(self) -> None:
        while self._flow_layout.count():
            self._flow_layout.takeAt(0)
        editing = next((row for row in self.rule_rows
                        if self._editors.currentWidget() is row.editor), None)
        controls = (self.add_rule_button, self.rules_match, self.severity_button,
                    *self.quick_buttons.values(), self.facility, self.highlight_only, self.reset_button)
        for row in self.rule_rows:
            row.setVisible(editing is None or row is editing)
        for widget in controls:
            widget.setVisible(editing is None)
        self.other_rules_label.setVisible(editing is not None and len(self.rule_rows) > 1)
        if editing is not None:
            count = len(self.rule_rows) - 1
            self.other_rules_label.setText(
                tr("1 other rule hidden") if count == 1 else tr("{count} other rules hidden", count=count))
            widgets = (editing, self.other_rules_label) if count else (editing,)
        else:
            widgets = (self.add_rule_button, *self.rule_rows, *controls[1:])
        for widget in widgets:
            self._flow_layout.addWidget(widget)

    def _build_severity_menu(self) -> QMenu:
        menu = QMenu(self)
        presets = ((tr("All"), ALL_SEVERITIES), (tr("Errors only (Emergency–Error)"), (0, 1, 2, 3)),
                   (tr("Warning and above"), (0, 1, 2, 3, 4)))
        for label, values in presets:
            menu.addAction(label, lambda v=values: self.set_severities(set(v)))
        menu.addSeparator()
        for sev in ALL_SEVERITIES:
            label = tr("Unknown (no PRI)") if sev is None else f"{sev} {tr(SEVERITY_NAMES[sev])}"
            action = menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(True)
            action.toggled.connect(self._severity_toggled)
            self._severity_actions[sev] = action
        return menu

    def _severity_toggled(self) -> None:
        self._update_severity_label()
        self.changed.emit()

    def selected_severities(self) -> set[int | None]:
        return {sev for sev, action in self._severity_actions.items() if action.isChecked()}

    def set_severities(self, values: set[int | None]) -> None:
        for sev, action in self._severity_actions.items():
            action.blockSignals(True)
            action.setChecked(sev in values)
            action.blockSignals(False)
        self._severity_toggled()

    def _update_severity_label(self) -> None:
        selected = self.selected_severities()
        if len(selected) == len(ALL_SEVERITIES):
            text = tr("Severity: all")
        elif not selected:
            text = tr("Severity: none")
        elif selected == {0, 1, 2, 3}:
            text = tr("Severity: errors")
        elif selected == {0, 1, 2, 3, 4}:
            text = tr("Severity: ≥ warning")
        else:
            text = tr("Severity: {count} selected", count=len(selected))
        self.severity_button.setText(text)

    def _facility_changed(self) -> None:
        value = self.facility.currentData()
        if value is None or isinstance(value, int):
            if self.facility.count() > len(FACILITY_NAMES) + 1:
                blocked = self.facility.blockSignals(True)
                self.facility.removeItem(self.facility.count() - 1)
                self.facility.blockSignals(blocked)
            self._facilities = None if value is None else {value}
            self.changed.emit()

    def selected_facilities(self) -> set[int | None] | None:
        return None if self._facilities is None else set(self._facilities)

    def set_facilities(self, values: set[int | None] | None, *, emit: bool = True) -> None:
        values = set(values) if values else None
        if values == self._facilities:
            return
        self._facilities = values
        blocked = self.facility.blockSignals(True)
        try:
            if self.facility.count() > len(FACILITY_NAMES) + 1:
                self.facility.removeItem(self.facility.count() - 1)
            if values is None:
                index = 0
            elif len(values) == 1 and None not in values:
                index = self.facility.findData(next(iter(values)))
            else:
                text = (tr("Facility: unknown") if values == {None}
                        else tr("Facilities: {count} selected", count=len(values)))
                self.facility.addItem(text, "__multiple__")
                index = self.facility.count() - 1
            self.facility.setCurrentIndex(index)
        finally:
            self.facility.blockSignals(blocked)
        if emit:
            self.changed.emit()

    def current_filter(self) -> EventFilter:
        selected = self.selected_severities()
        facilities = self._facilities
        single = next(iter(facilities)) if facilities and len(facilities) == 1 else None
        return EventFilter(
            severities=None if len(selected) == len(ALL_SEVERITIES) else frozenset(selected),
            facility=single,
            rules=tuple(row.rule() for row in self.rule_rows if row.value.text().strip()),
            rules_match=self.rules_match.currentData(),
            quick=tuple((column, tuple(sorted(button.selected())))
                        for column, button in self.quick_buttons.items() if button.selected()),
            highlights=self._highlight_rules if self.highlight_only.isChecked() else None,
            facilities=(frozenset(facilities) if facilities and (len(facilities) > 1 or None in facilities)
                        else None),
        )

    def set_highlight_rules(self, rules: tuple[HighlightRule, ...]) -> None:
        self._highlight_rules = rules

    def set_quick(self, column: str, values: set[str]) -> None:
        self.quick_buttons[column].set_selected(values)

    def set_quick_values(self, column: str, values: list[tuple[str, int]]) -> None:
        self.quick_buttons[column].set_values(values)

    def reset(self) -> None:
        self.restore_state({})
        self.changed.emit()

    def state(self) -> dict:
        current = self.current_filter()
        return {
            "severities": [-1 if s is None else s for s in self.selected_severities()],
            "facility": current.facility,
            "facilities": (None if current.facilities is None else
                           sorted(-1 if value is None else value for value in current.facilities)),
            "highlight_only": self.highlight_only.isChecked(),
            "rules": [asdict(row.rule()) for row in self.rule_rows],
            "rules_match": self.rules_match.currentData(),
            "quick": {column: sorted(button.selected())
                      for column, button in self.quick_buttons.items() if button.selected()},
        }

    def restore_state(self, state: dict) -> None:
        """Restore without emitting ``changed`` for every widget."""
        previous_highlight_only = self.highlight_only.isChecked()
        widgets = (self.facility, self.rules_match, self.highlight_only)
        for widget in widgets:
            widget.blockSignals(True)
        try:
            stored_facilities = state.get("facilities")
            if stored_facilities is not None:
                if (not isinstance(stored_facilities, list) or not all(
                        type(value) is int and -1 <= value < len(FACILITY_NAMES)
                        for value in stored_facilities)):
                    log.warning("Invalid stored facilities: %r; showing all", stored_facilities)
                    stored_facilities = []
                values = {None if value == -1 else value for value in stored_facilities}
            else:
                facility = state.get("facility")
                values = {facility} if type(facility) is int and 0 <= facility < len(FACILITY_NAMES) else None
            self.set_facilities(values, emit=False)
            highlight_only = state.get("highlight_only", False)
            if not isinstance(highlight_only, bool):
                log.warning("Invalid stored highlight-only filter: %r; disabling it", highlight_only)
                highlight_only = False
            self.highlight_only.setChecked(highlight_only)
            for row in list(self.rule_rows):
                self.remove_rule(row)
            for rule in state.get("rules", []):
                try:
                    self.add_rule(FilterRule(**rule))
                except (TypeError, ValueError):
                    log.warning("Invalid stored filter rule: %r", rule)
            # Legacy basic filters were always ANDed with the existing rule group.
            for key, field in (("text", "text"), ("sender", "sender"), ("app", "app")):
                value = state.get(key, "")
                if value.strip():
                    operator = ("words" if key == "text" and
                                state.get("mode", TEXT_MODE_WORDS) == TEXT_MODE_WORDS else "contains")
                    self.add_rule(FilterRule(field, operator, value,
                                             required=state.get("rules_match") == "any"))
            self.rules_match.setCurrentIndex(max(
                0, self.rules_match.findData(state.get("rules_match", "all"))))
            severities = state.get("severities")
            values = ALL_SEVERITIES if severities is None else [None if s == -1 else s for s in severities]
            for sev, action in self._severity_actions.items():
                action.blockSignals(True)
                action.setChecked(sev in values)
                action.blockSignals(False)
            self._update_severity_label()
            quick = state.get("quick", {})
            for column, button in self.quick_buttons.items():
                values = quick.get(column, []) if isinstance(quick, dict) else []
                button.set_selected({v for v in values if isinstance(v, str)}, emit=False)
        finally:
            for widget in widgets:
                widget.blockSignals(False)
        self._debounce.stop()
        if self.highlight_only.isChecked() or previous_highlight_only != self.highlight_only.isChecked():
            self.changed.emit()

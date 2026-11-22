"""Settings dialog for listener, retention, storage and the MCP server."""

from __future__ import annotations

from dataclasses import replace
from html import escape

from PySide6.QtCore import Qt, QTimer, Signal

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QGraphicsDropShadowEffect, QLineEdit, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

from syslog_monitor.config import MAX_RETENTION_DAYS, MIN_STORAGE_MB, Settings
from syslog_monitor.i18n import LANGUAGES, tr
from syslog_monitor.receiver import TlsConfigError, create_tls_context
from syslog_monitor.ui.guide import HELP_STORAGE as STORAGE_HELP_LINK
from syslog_monitor.ui.info_button import InfoButton
from syslog_monitor.ui.palette import status_color


def _with_info(parent: QWidget, field: QWidget, text: str, *, hug: bool = False) -> QHBoxLayout:
    """Field plus an (i) whose popup is ``text``. ``hug`` keeps the (i) next to a checkbox."""
    row = QHBoxLayout()
    row.addWidget(field, 0 if hug else 1)
    row.addWidget(InfoButton("<p>" + escape(text) + "</p>", parent))
    if hug:
        row.addStretch(1)
    return row


SETTING_SEARCH_TARGETS = {
    "host": ("Listen address (IPv4):", "IP IP-Adresse IPadresse Bind-Adresse bind address IPv4 Netzwerk"),
    "udp_enabled": ("Enable UDP reception", "UDP Empfang reception listener"),
    "port": ("UDP port:", "UDP Port Anschluss"),
    "tcp_enabled": ("Enable TCP reception (unencrypted)", "TCP Empfang reception listener"),
    "tcp_port": ("TCP port:", "TCP Port Anschluss"),
    "tls_enabled": ("Enable TLS reception (RFC 5425)", "TLS SSL Empfang encryption Verschlüsselung"),
    "tls_port": ("TLS port:", "TLS SSL Port Anschluss"),
    "tls_cert": ("TLS certificate:", "TLS SSL Zertifikat certificate PEM"),
    "tls_key": ("TLS private key:", "TLS SSL Schlüssel private key PEM"),
    "tls_ca": ("Client CA:", "TLS Client CA Zertifikat certificate authentication"),
    "retention": ("Retention:", "Aufbewahrung retention days Tage"),
    "budget": ("Storage budget:", "Speicherlimit Datenbank database storage limit budget"),
    "archive_budget": ("Archive budget:", "Archivlimit Archiv Speicherlimit archive storage budget"),
    "data_dir": ("Data directory:", "Datenverzeichnis Datenordner data directory folder path Pfad"),
    "autostart": ("Start receiving automatically when the application starts", "Autostart Empfang startup"),
    "theme": ("Appearance:", "Design Darstellung Theme Aussehen dark light dunkel hell"),
    "language": ("Language:", "Sprache language Deutsch English"),
    "update_check": ("Check for updates automatically", "Update Aktualisierung automatic automatisch"),
    "mcp_enabled": ("MCP server for AI assistants (read-only)", "MCP Server AI KI"),
    "mcp_host": ("MCP address:", "MCP IP IP-Adresse IPadresse Bind-Adresse bind address"),
    "mcp_port": ("MCP port:", "MCP Port Anschluss"),
    "boot_marker": ("Boot marker:", "Bootmarker Neustart reboot restart marker"),
}


class SettingsDialog(QDialog):
    applied = Signal(object)
    help_requested = Signal(str)  # link target, e.g. STORAGE_HELP_LINK

    def __init__(self, settings: Settings, parent: QWidget | None = None, *, embedded: bool = False) -> None:
        super().__init__(parent)
        self._embedded = embedded
        if embedded:
            self.setWindowFlags(Qt.Widget)
        self.setWindowTitle(tr("Settings"))
        self._original = settings
        self._search_highlight: QWidget | None = None
        self._search_highlight_timer = QTimer(self, singleShot=True, interval=2000)
        self._search_highlight_timer.timeout.connect(self._clear_search_highlight)

        self.host = QLineEdit(settings.bind_host)
        self.host.setToolTip(tr("0.0.0.0 = all network interfaces; 127.0.0.1 = local only"))
        self.udp_enabled = QCheckBox(tr(SETTING_SEARCH_TARGETS["udp_enabled"][0]))
        self.udp_enabled.setChecked(settings.udp_enabled)
        self.port = QSpinBox(minimum=1, maximum=65535, value=settings.port)
        self.port.setEnabled(settings.udp_enabled)
        self.udp_enabled.toggled.connect(self.port.setEnabled)
        self.tcp_enabled = QCheckBox(tr(SETTING_SEARCH_TARGETS["tcp_enabled"][0]))
        self.tcp_enabled.setChecked(settings.tcp_enabled)
        self.tcp_port = QSpinBox(minimum=1, maximum=65535, value=settings.tcp_port)
        self.tcp_port.setEnabled(settings.tcp_enabled)
        self.tcp_enabled.toggled.connect(self.tcp_port.setEnabled)
        self.tls_enabled = QCheckBox(tr(SETTING_SEARCH_TARGETS["tls_enabled"][0]))
        self.tls_enabled.setChecked(settings.tls_enabled)
        self.tls_port = QSpinBox(minimum=1, maximum=65535, value=settings.tls_port)
        self.tls_cert = QLineEdit(settings.tls_cert_file)
        self.tls_cert.setPlaceholderText(tr("PEM certificate (chain)"))
        self.tls_key = QLineEdit(settings.tls_key_file)
        self.tls_key.setPlaceholderText(tr("Optional: key is in the certificate file"))
        self.tls_key.setToolTip(tr("Unencrypted PEM private key"))
        self.tls_ca = QLineEdit(settings.tls_ca_file)
        self.tls_ca.setPlaceholderText(tr("Optional: no client certificate required"))
        self.tls_ca.setToolTip(tr("If set, devices must present a client certificate signed by this CA"))
        tls_rows = [self._file_row(edit, title) for edit, title in (
            (self.tls_cert, "Choose TLS certificate"),
            (self.tls_key, "Choose TLS private key"),
            (self.tls_ca, "Choose CA for client certificates"))]
        self.create_certificates_button = QPushButton(tr("Create certificates…"))
        self.create_certificates_button.setToolTip(
            tr("Create a CA, server certificate and optional client certificate (PEM, CRT, DER, "
               "PKCS#12) and enter them here"))
        self.create_certificates_button.clicked.connect(self.create_certificates)
        self._tls_widgets = (self.tls_port, self.tls_cert, self.tls_key, self.tls_ca,
                             self.create_certificates_button,
                             *(row.itemAt(1).widget() for row in tls_rows))
        self._set_tls_enabled(settings.tls_enabled)
        self.tls_enabled.toggled.connect(self._set_tls_enabled)
        self.retention = QSpinBox(minimum=1, maximum=MAX_RETENTION_DAYS, value=settings.retention_days,
                                  suffix=" " + tr("days"))
        self.budget = QSpinBox(minimum=MIN_STORAGE_MB, maximum=10_000_000, value=settings.max_storage_mb,
                               suffix=" MiB", singleStep=512)
        self.budget.setToolTip(tr("Maximum size of the live database that is shown and searched directly"))
        self.archive_budget = QSpinBox(minimum=0, maximum=10_000_000, value=settings.archive_max_mb,
                                       suffix=" MiB", singleStep=512)
        self.archive_budget.setSpecialValueText(tr("Off – delete old messages"))
        self.archive_budget.setToolTip(
            tr("Messages beyond the retention period or storage budget are compressed (xz, about "
               "35x smaller) into archive files instead of being deleted.\n"
               "The oldest archive file is deleted when this budget is exceeded. 0 = off."))
        more = f'<p><a href="{STORAGE_HELP_LINK}">{tr("More about storage and the archive…")}</a></p>'
        self.storage_info = {
            "retention": InfoButton(
                "<p>" + tr("How long messages stay in the <b>live data</b> (shown in Logs). Older "
                           "messages are moved to the archive, or deleted if the archive is off.") + "</p><p>"
                + tr("Oldest messages are archived (or deleted if the archive is off) when either the "
                     "retention period or storage budget is exceeded, whichever comes first.") + "</p>"
                + more, self),
            "budget": InfoButton(
                "<p>" + tr("Maximum size of the <b>live data</b>: the database that Logs shows, searches "
                           "and filters directly.") + "</p><p>"
                + tr("When it is full, the oldest messages are moved to the archive (or deleted if "
                     "the archive is off), even before the retention period ends.") + "</p>" + more,
                self),
            "archive_budget": InfoButton(
                "<p>" + tr("The <b>archive</b> keeps older messages compressed (xz, about 35x smaller) "
                           "instead of deleting them.") + "</p><p>"
                + tr("To view them, choose an archive in the <b>Live data</b> selector next to the "
                     "time range in Logs. Reception continues meanwhile.") + "</p><p>"
                + tr("When this budget is exceeded, the oldest archive file is deleted. "
                     "0 = off: old messages are deleted directly.") + "</p>" + more,
                self),
        }
        for button in self.storage_info.values():
            button.link_activated.connect(self.help_requested)
        self.data_dir = QLineEdit(settings.data_dir)
        self.data_dir.setPlaceholderText(tr("Default (%LOCALAPPDATA%\\SyslogMonitor\\data)"))
        browse = QPushButton(tr("Browse…"))
        browse.clicked.connect(self._browse)
        dir_row = QHBoxLayout()
        dir_row.addWidget(self.data_dir, 1)
        dir_row.addWidget(browse)
        dir_row.addWidget(InfoButton(
            "<p>" + escape(tr("A changed data directory takes effect after restarting the application."))
            + "</p>", self))
        self.autostart = QCheckBox(tr(SETTING_SEARCH_TARGETS["autostart"][0]))
        self.autostart.setChecked(settings.autostart_listener)

        form = QFormLayout()
        self.theme = QComboBox()
        for label, value in ((tr("System"), "system"), (tr("Light"), "light"), (tr("Dark"), "dark")):
            self.theme.addItem(label, value)
        self.theme.setCurrentIndex(self.theme.findData(settings.theme))
        form.addRow(tr(SETTING_SEARCH_TARGETS["theme"][0]), self.theme)
        self.language = QComboBox()
        for code, label in LANGUAGES.items():
            self.language.addItem(label, code)
        self.language.setCurrentIndex(self.language.findData(settings.language))
        form.addRow(tr(SETTING_SEARCH_TARGETS["language"][0]), _with_info(
            self, self.language, tr("Language changes take effect after restarting the application.")))
        self.update_check = QCheckBox(tr(SETTING_SEARCH_TARGETS["update_check"][0]))
        self.update_check.setChecked(settings.update_check_enabled)
        self.update_check.setToolTip(tr("Checks GitHub once at startup. No popups or automatic downloads."))
        form.addRow("", self.update_check)
        form.addRow(tr(SETTING_SEARCH_TARGETS["host"][0]), self.host)
        unencrypted = tr("UDP and TCP are unencrypted and unauthenticated; use trusted networks or TLS.")
        privileged_port = tr(
            "Port < 1024 (e.g. 514) and the Windows Firewall may require elevated permission.")
        form.addRow("", _with_info(self, self.udp_enabled, unencrypted, hug=True))
        form.addRow(tr(SETTING_SEARCH_TARGETS["port"][0]), _with_info(self, self.port, privileged_port))
        form.addRow("", _with_info(self, self.tcp_enabled, unencrypted, hug=True))
        form.addRow(tr(SETTING_SEARCH_TARGETS["tcp_port"][0]), _with_info(self, self.tcp_port, privileged_port))
        form.addRow("", self.tls_enabled)
        form.addRow(tr(SETTING_SEARCH_TARGETS["tls_port"][0]), _with_info(self, self.tls_port, privileged_port))
        form.addRow(tr(SETTING_SEARCH_TARGETS["tls_cert"][0]), tls_rows[0])
        form.addRow(tr(SETTING_SEARCH_TARGETS["tls_key"][0]), tls_rows[1])
        form.addRow(tr(SETTING_SEARCH_TARGETS["tls_ca"][0]), tls_rows[2])
        form.addRow("", self.create_certificates_button)
        for key, widget in (("retention", self.retention), ("budget", self.budget),
                            ("archive_budget", self.archive_budget)):
            row = QHBoxLayout()
            row.addWidget(widget, 1)
            row.addWidget(self.storage_info[key])
            form.addRow(tr(SETTING_SEARCH_TARGETS[key][0]), row)
        form.addRow(tr(SETTING_SEARCH_TARGETS["data_dir"][0]), dir_row)
        form.addRow("", self.autostart)

        self.mcp_enabled = QCheckBox(tr(SETTING_SEARCH_TARGETS["mcp_enabled"][0]))
        self.mcp_enabled.setToolTip(
            tr("Local access requires no authentication. Other programs on this computer can also "
               "read stored messages."))
        self.mcp_enabled.setChecked(settings.mcp_enabled)
        self.mcp_port = QSpinBox(minimum=1, maximum=65535, value=settings.mcp_port)
        self.mcp_port.setToolTip(tr("TCP port, URL: http://<address>:<port>/mcp"))
        self.mcp_host = QLineEdit(settings.mcp_host)
        self.mcp_host.setToolTip(
            tr("127.0.0.1 = local only; 0.0.0.0 = all network interfaces.\n"
               "Other addresses make the stored messages readable from the network without "
               "authentication."))
        for widget in (self.mcp_host, self.mcp_port):
            widget.setEnabled(settings.mcp_enabled)
            self.mcp_enabled.toggled.connect(widget.setEnabled)
        self.boot_marker = QLineEdit(settings.boot_marker)
        self.boot_marker.setToolTip(
            tr("Text marker(s) used to detect a device reboot (separate multiple markers with ;),\n"
               "e.g. for the AI query “messages since the last reboot”"))
        form.addRow("", self.mcp_enabled)
        form.addRow(tr(SETTING_SEARCH_TARGETS["mcp_host"][0]), self.mcp_host)
        form.addRow(tr(SETTING_SEARCH_TARGETS["mcp_port"][0]), self.mcp_port)
        form.addRow(tr(SETTING_SEARCH_TARGETS["boot_marker"][0]), self.boot_marker)

        self.error_label = QLabel(styleSheet=f"color: {status_color('#b00020')}")
        self.error_label.setWordWrap(True)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(tr("Apply settings") if embedded else tr("OK"))
        buttons.button(QDialogButtonBox.Cancel).setText(tr("Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        if embedded:
            buttons.button(QDialogButtonBox.Cancel).hide()

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addWidget(buttons)
        self._search_widgets: dict[str, QWidget] = {
            "host": self.host, "udp_enabled": self.udp_enabled, "port": self.port,
            "tcp_enabled": self.tcp_enabled, "tcp_port": self.tcp_port,
            "tls_enabled": self.tls_enabled, "tls_port": self.tls_port,
            "tls_cert": self.tls_cert, "tls_key": self.tls_key, "tls_ca": self.tls_ca,
            "retention": self.retention, "budget": self.budget, "archive_budget": self.archive_budget,
            "data_dir": self.data_dir, "autostart": self.autostart, "theme": self.theme,
            "language": self.language, "update_check": self.update_check,
            "mcp_enabled": self.mcp_enabled, "mcp_host": self.mcp_host, "mcp_port": self.mcp_port,
            "boot_marker": self.boot_marker,
        }
        self._search_enablers = {
            self.port: self.udp_enabled, self.tcp_port: self.tcp_enabled,
            **{widget: self.tls_enabled for widget in (self.tls_port, self.tls_cert, self.tls_key, self.tls_ca)},
            self.mcp_host: self.mcp_enabled, self.mcp_port: self.mcp_enabled,
        }

    def focus_setting(self, name: str) -> None:
        target = self._search_widgets[name]
        self._clear_search_highlight()
        effect = QGraphicsDropShadowEffect(target)
        effect.setOffset(0, 0)
        effect.setBlurRadius(16)
        effect.setColor(self.palette().highlight().color())
        target.setGraphicsEffect(effect)
        self._search_highlight = target
        self._search_highlight_timer.start()
        focus = target if target.isEnabled() else self._search_enablers[target]
        focus.setFocus(Qt.ShortcutFocusReason)
        if isinstance(focus, (QLineEdit, QSpinBox)):
            focus.selectAll()
        parent = self.parentWidget()
        while parent is not None:
            if isinstance(parent, QScrollArea):
                parent.ensureWidgetVisible(target, 24, 24)
                break
            parent = parent.parentWidget()

    def _clear_search_highlight(self) -> None:
        if self._search_highlight is not None:
            self._search_highlight.setGraphicsEffect(None)
            self._search_highlight = None

    def _file_row(self, edit: QLineEdit, title: str) -> QHBoxLayout:
        button = QPushButton(tr("Browse…"))
        button.clicked.connect(lambda: self._browse_file(edit, title))
        row = QHBoxLayout()
        row.addWidget(edit)
        row.addWidget(button)
        return row

    def _browse_file(self, edit: QLineEdit, title: str) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, tr(title), edit.text(),
            tr("PEM files (*.pem *.crt *.cer *.key);;All files (*)"))
        if path:
            edit.setText(path)

    def create_certificates(self) -> None:
        from syslog_monitor.ui.certificate_dialog import CertificateDialog
        dialog = CertificateDialog(self.tls_port.value(), self)
        if dialog.exec() != QDialog.Accepted:
            return
        self.tls_cert.setText(str(dialog.paths["server_chain"]))
        self.tls_key.setText(str(dialog.paths["server_key"]))
        self.tls_ca.setText(str(dialog.paths["ca_crt"]) if "client_crt" in dialog.paths else "")

    def _set_tls_enabled(self, enabled: bool) -> None:
        for widget in self._tls_widgets:
            widget.setEnabled(enabled)

    def _browse(self) -> None:
        path = QFileDialog.getExistingDirectory(self, tr("Choose data directory"), self.data_dir.text())
        if path:
            self.data_dir.setText(path)

    def result_settings(self) -> Settings:
        return replace(
            self._original,
            theme=self.theme.currentData(),
            language=self.language.currentData(),
            bind_host=self.host.text().strip(),
            port=self.port.value(),
            udp_enabled=self.udp_enabled.isChecked(),
            tcp_enabled=self.tcp_enabled.isChecked(),
            tcp_port=self.tcp_port.value(),
            tls_enabled=self.tls_enabled.isChecked(),
            tls_port=self.tls_port.value(),
            tls_cert_file=self.tls_cert.text().strip(),
            tls_key_file=self.tls_key.text().strip(),
            tls_ca_file=self.tls_ca.text().strip(),
            retention_days=self.retention.value(),
            max_storage_mb=self.budget.value(),
            archive_max_mb=self.archive_budget.value(),
            data_dir=self.data_dir.text().strip(),
            autostart_listener=self.autostart.isChecked(),
            update_check_enabled=self.update_check.isChecked(),
            mcp_enabled=self.mcp_enabled.isChecked(),
            mcp_host=self.mcp_host.text().strip(),
            mcp_port=self.mcp_port.value(),
            boot_marker=self.boot_marker.text().strip(),
        )

    def accept(self) -> None:
        settings = self.result_settings()
        errors = settings.validate()
        errors = [tr(error) for error in errors]
        if not errors and settings.tls_enabled:
            try:
                create_tls_context(*settings.tls_files)
            except TlsConfigError as exc:
                errors.append(str(exc))
        if errors:
            self.error_label.setText("\n".join(errors))
            return
        self.error_label.clear()
        if self._embedded:
            self.applied.emit(settings)
        else:
            super().accept()

    def reject(self) -> None:
        if not self._embedded:
            super().reject()

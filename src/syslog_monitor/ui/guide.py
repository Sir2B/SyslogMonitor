"""In-app explanations shown on the About page and linked from info popups."""

from __future__ import annotations

HELP_STORAGE = "help:storage"
HELP_OVERVIEW = "help:overview"
SETTINGS_BUDGET = "settings:budget"
SETTINGS_ARCHIVE = "settings:archive_budget"

# (link suffix, heading, paragraphs). Paragraphs are translation keys.
GUIDE_SECTIONS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("overview", "How to use this program", (
        "The left sidebar switches pages. Logs is the everyday view. Analysis, Import, Export "
        "and Client validation keep their state while you switch. Settings, About and Quit are at the bottom.",
        "Hover a collapsed sidebar icon for its label. Closing the window minimizes to the tray and "
        "keeps receiving. Quit opens a small popup: minimize, or stop receiving and exit.",
        "Nothing in the log view deletes messages. Filters, search, the time range and Clear view only "
        "change what is shown. Limits in Settings decide when old messages are archived or deleted.",
    )),
    ("receiving", "Receiving messages", (
        "Devices send syslog to this PC. UDP port 514 is on by default. TCP and TLS can be enabled "
        "in Settings. The status bar shows the address that is actually listening.",
        "Receive in the sidebar starts or stops reception. Saved messages stay available either way. "
        "Start receiving automatically is optional in Settings.",
        "Closing the window does not stop reception. The program stays in the system tray. Use Quit "
        "to stop receiving and exit.",
        "UDP and plain TCP are unencrypted and unauthenticated. Use a trusted network, or TLS. "
        "Messages are ordered by the time they arrived here, not by the device clock. UDP can lose messages.",
        "If nothing arrives, click the Firewall indicator. Ports below 1024, such as 514, and adding "
        "firewall rules may need administrator rights. The executable is unsigned; SmartScreen may warn.",
    )),
    ("logs", "The Logs page", (
        "The table lists received messages. Select a row to open the inspector. Right-click the header "
        "to show or hide columns. Ctrl+C copies the selection, Ctrl+A selects the loaded rows.",
        "Selecting a message does not move the table horizontally. Hide unneeded columns using the "
        "table header. Right-click a message and choose Show message inspector to reopen its details.",
        "Autoscroll follows the newest messages. Scrolling into history turns autoscroll off; reception "
        "continues. A bar at the newest end offers Show newest (F5, once) and Enable autoscroll. "
        "Newest-at-top is the default; the table header settings can put the newest row at the bottom.",
        "Time range limits the table to a recent period or to From/To. Older messages stay stored.",
        "Clear view (Ctrl+L) shows only messages received from now on. Nothing is deleted.",
        "Live data, next to the time range, switches to an archive of older messages. The archive is "
        "loaded temporarily and can be filtered like live data. New messages are still stored in live data.",
    )),
    ("search", "Search, filters and highlights", (
        "F1 or Ctrl+K opens the program-wide search for pages, functions and settings. "
        "Keyboard shortcuts are shown on the right of its results.",
        "Search keeps the messages around each match, so context stays visible. Ctrl+F focuses search. "
        "Enter or F3 jumps to the next older match; Shift+F3 jumps to a newer one.",
        "Search, filter rules and highlights use the same toggles as VS Code: Aa matches case, "
        "ab matches a whole word, and .* treats the text as a regular expression. "
        "Alt+C, Alt+W and Alt+R toggle them in the focused field.",
        "Filters narrow by severity, facility, sender, application or text. Reset filters shows everything "
        "in the current time range again. Active filters do not remove stored messages.",
        "Highlights color important text and can raise a desktop notification. Edit them from the "
        "highlight tool on the Logs page.",
        "Click the Highlight counter beside the severity counts to filter highlighted messages only. "
        "The other filters still apply. Click again, choose All, or reset filters to remove it.",
    )),
    ("timeline", "Timeline", (
        "The bar above the table shows when messages arrived and how severe they were. "
        "Click to jump to that time. Drag to zoom into a period; reset zoom returns to the full range.",
        "The timeline follows the current filters and time range. It does not change what is stored.",
    )),
    ("inspector", "Inspector", (
        "The inspector shows the selected message: severity, facility, sender, application, packet size, "
        "structured data and the full text. Raw data is the original packet.",
        "Statistics count how often that message occurred for the same sender and application, "
        "inside the active filters and time range. Identical text matches exactly. "
        "Pattern (regex) ignores numeric values and shows an editable regex. "
        "Similar (80 %) also counts messages whose words match at least 80 %.",
        "The layout icon beside Search hides the inspector or places it below or to the right. "
        "Drag the divider to resize it.",
    )),
    ("analysis", "Analysis, import and export", (
        "Analysis lists how often each message occurred in the current filters and time range: "
        "as exact text, with numbers ignored, or grouped by similar text (80 % by default).",
        "Export writes CSV or JSONL, including one device's messages since its last reboot. "
        "The boot marker in Settings is the text used to detect that reboot.",
        "Import reads exported CSV or JSONL, tab-separated device logs, or plain syslog text. "
        "Imported messages become part of the local database and follow the same retention rules.",
        "Client validation runs guided UDP, TCP and TLS checks on a separate test port. "
        "It can optionally trigger Linux log messages over SSH. Export the results if you need them. "
        "This is a helper, not an official certification.",
    )),
    ("storage", "How logs are stored", (
        "Live data is the local database Logs shows, searches and filters directly. "
        "The status bar shows its size as DB used / limit.",
        "Retention is how long messages stay in live data. The storage budget is the maximum size "
        "of that database. Whichever limit is reached first, the oldest messages leave live data.",
        "The archive keeps those messages compressed (xz, about 35 times smaller) instead of deleting "
        "them. The status bar shows Archive used / limit. Choose an archive in the Live data selector "
        "next to the time range. Reception continues while an archive is shown.",
        "When the archive is full, its oldest file is deleted. The status bar marks that with an hourglass. "
        "Set the archive budget to 0 to turn the archive off; old messages are then deleted directly.",
        "Clear view only hides older messages. It does not delete them and does not change these limits.",
        "Logs and settings are stored locally under %LOCALAPPDATA%\\SyslogMonitor, unless you set "
        "another data directory. A new data directory is used after a restart. Upgrading keeps your data. "
        "The database is not encrypted.",
    )),
    ("privacy", "Privacy, MCP and updates", (
        "The MCP indicator is a read-only helper for AI assistants on this PC. Click it to copy the "
        "connection settings, or turn the server off in Settings. There is no password: other programs "
        "on this PC can read stored messages. Your AI tool may send queried text to an external provider.",
        "A non-local MCP address makes those messages readable from the network. Leave it on 127.0.0.1 "
        "unless you intend that.",
        "Update check runs once at startup. A newer stable version appears as a status-bar link to the "
        "GitHub release. Nothing is downloaded or installed automatically.",
        "Language, light or dark appearance, and zoom (Ctrl+plus, Ctrl+minus, Ctrl+0) are in Settings "
        "or the shortcuts. A language change applies after restart.",
    )),
)

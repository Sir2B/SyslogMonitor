<img src="docs/app-icon.svg" alt="Syslog Monitor icon with rainbow magnifier" width="96" height="96">

# Syslog Monitor

[![Release](https://img.shields.io/github/v/release/Sir2B/SyslogMonitor)](https://github.com/Sir2B/SyslogMonitor/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/Sir2B/SyslogMonitor/ci.yml?branch=main&label=tests)](https://github.com/Sir2B/SyslogMonitor/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/Sir2B/SyslogMonitor)](LICENSE)
[![Windows](https://img.shields.io/badge/platform-Windows-blue)](https://github.com/Sir2B/SyslogMonitor/releases/latest)

A simple Windows GUI tool for receiving and browsing syslog messages.

Keep an eye on routers, switches, servers, and other devices in one place.
Search logs, spot errors on a timeline, and highlight messages that matter.

<p align="center"><a href="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-demo.gif"><img src="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-demo.gif" alt="Tour: live view, filters, search, similar messages and analysis" width="880"></a></p>

<table>
  <tr>
    <td align="center"><a href="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-light.png"><img src="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-light.png" alt="Syslog Monitor main window" width="280"></a><br><sub>Logs</sub></td>
    <td align="center"><a href="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-history.png"><img src="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-history.png" alt="Scrolled history with new-message banner" width="280"></a><br><sub>History</sub></td>
    <td align="center"><a href="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-analysis.png"><img src="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-analysis.png" alt="Message frequency analysis" width="280"></a><br><sub>Analysis</sub></td>
  </tr>
  <tr>
    <td align="center"><a href="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-similar.png"><img src="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-similar.png" alt="Similar messages in the inspector" width="280"></a><br><sub>Similar messages</sub></td>
    <td align="center"><a href="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-highlights.png"><img src="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-highlights.png" alt="Edit a highlight rule" width="280"></a><br><sub>Highlights</sub></td>
    <td align="center"><a href="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-settings.png"><img src="https://raw.githubusercontent.com/Sir2B/SyslogMonitor/screenshots/screenshot-settings.png" alt="Listener and appearance settings" width="280"></a><br><sub>Settings</sub></td>
  </tr>
</table>

<sub>Click an image to enlarge it.</sub>

## Get started

1. Download the installer or portable ZIP from the
   [latest release](https://github.com/Sir2B/SyslogMonitor/releases/latest).
2. Install it, or extract the ZIP and run **SyslogMonitor.exe**. No Python required.
3. Point your devices at this PC's IP address, using **UDP port 514** by default.
4. If messages do not arrive, click the **Firewall** indicator for help, or change
   the listening address and port in **Settings**.

Installation is per user and does not require administrator rights. Adding firewall
rules may require elevation. The executable is unsigned; Windows SmartScreen may
display a warning. A startup screen is shown while the application opens.

## What you can do

- **Receive and keep logs** over UDP, TCP, or TLS, even while minimized to the tray.
- **Filter messages** by severity, facility, sender, application, or text.
- **Search with context** without hiding the messages around each match.
- **Match like in VS Code**: search, filter rules and highlights offer **Aa** (match case),
  **ab** (whole word) and **.\*** (regular expression) toggles.
- **Explore the timeline**: click to jump to a time, or drag to zoom into a period.
- **Highlight important text** with custom colors and optional notifications.
- **Export logs** to CSV or JSONL, including a device's messages since its last reboot.
- **Import logs** from exported CSV/JSONL files, tab-separated syslog server logs, or plain syslog text files.
- **Check a syslog client** with guided UDP/TCP and TLS certificate-validation tests
  on a separate test port. Optionally trigger Linux log messages via SSH.
  Export the results; this is not official certification.
- **Make it yours**: light/dark mode, English/German, adjustable zoom, and show/hide columns.

- **Compare logs**: compare two stored device boot logs, optionally ignoring numbers
  and tolerating short reorderings. It also compares from any two selected or marked log
  positions. See [Log comparison](docs/REFERENCE.md#log-comparison).

The first launch detects German from your system language; otherwise it uses English.
You can change it in **Settings > Language** (restart required).

Select a log entry to view its detail panel: metadata including packet size and structured
data, message text and
statistics with a time graph. Switch between **Identical text**, **Pattern (regex)** and
**Similar (80 %)**; the pattern mode counts messages that differ only in numeric values and
shows an editable, copyable regex, the similar mode also counts messages whose words match at least 80 %.
Counts, average per hour and standard deviation use the same sender/application,
active filters and selected time range.
Expand **Raw data** for the original packet. The layout icon beside Search hides or shows
the inspector and places it below or to the right of the table; drag its divider to resize it.

## Everyday controls

Use the left sidebar to switch between **Logs**, **Analysis**, **Export**, and **Client validation**.
**Analysis** lists how often each message occurred within the current filters and time
range: as exact text, with numbers ignored, or grouped by similar text (80 % by default).
Updates are checked once at startup in the background. A newer stable version is
shown as a small status-bar link, without popups or automatic downloads. The link
opens the official GitHub release page. Disable this in **Settings** if desired.
**Settings**, **About**, reception and **Quit** are at the bottom. Expand the sidebar
to see titles, or collapse it to a narrow icon rail; hover an icon for its label.
The window has a slim bar above the pages (drag to move). Minimize, maximize and close
sit on the right, with the inspector-layout icon just to their left, in the same line style.
The program icon is at the top of the sidebar. Close still hides to the tray when the tray is enabled.
The layout menu also lets you hide or show the minimap without hiding the time or source controls.
**Autoscroll** status sits at the left of the status bar, including under the sidebar.
Every status indicator opens the same explanation popup. Autoscroll can be switched
on or off there; reception has its own independent start/stop control. The reception
rate is averaged since the previous status update. Its popup shows received/stored
totals since program start and the current write queue; these are independent of filters
and the selected time range.
Pages keep their state and running jobs while you switch. The app always starts in Logs.
**Quit** opens a small popup beside the sidebar to minimize and keep receiving or quit completely.

| Control | What it does |
|---|---|
| **Receive** | Start or stop reception. Saved messages stay available. |
| **Autoscroll** | New messages appear at the top by default; the table header's settings icon lets you choose newest at the bottom instead. Scrolling into history turns autoscroll off; reception continues. A bar at the newest end of the table shows newer messages and offers **Show newest** (once, F5) and **Enable autoscroll**. |
| **Time range** | Choose a recent period or set optional From/To boundaries. |
| **Highlight counter** | Click to show only messages matching enabled highlight rules, combined with the other filters. Click again or choose **All** to remove this restriction. |
| **Clear view** | Show messages received from now on. **Nothing is deleted.** |
| **Table header** | Right-click to show or hide columns. |
| **TimeDiff** | Optional difference to the older loaded message. The header menu offers a written duration, milliseconds, or compact time without leading zero units: `1 08:59:57.123`, `8:59:57.123`, `1:01.001`, or `1.001`. |
| **Details** | Select a message to inspect its full text, raw data, and parser notes. |

| Shortcut | Action |
|---|---|
| **F1 / Ctrl+K** | Open the program-wide search. Available keyboard shortcuts appear beside its results. |
| **Ctrl+F** | Focus search |
| **Enter / F3**, **Shift+F3** | Next older / previous newer search match |
| **Alt+C / Alt+W / Alt+R** | Toggle match case / whole word / regex in the focused text field |
| **F5** | Go to the latest matching messages |
| **Ctrl+C**, **Ctrl+A** | Copy selected / select all loaded rows |
| **Ctrl+L** | Clear the view |
| **Ctrl++ / Ctrl+-**, **Ctrl+mouse wheel** | Zoom the interface. While zoomed, the status bar keeps a magnifier and the percentage until reset. |
| **Ctrl+0** | Reset interface zoom |
| **Ctrl+Q** | Quit |

Closing the window keeps reception running in the system tray. Use **Quit** to exit.
Your layout, filters, column visibility, and zoom are saved.

## Storage and privacy

Logs and settings are stored locally in `%LOCALAPPDATA%\SyslogMonitor`.
By default, logs are kept for **30 days** in a **2 GiB live database**. Older messages
are moved into a compressed **archive (4 GiB)** instead of being deleted; xz makes them
about 35 times smaller. Choose an archive in the **Live data** selector next to the time range to view it.
Change these limits in **Settings**; the oldest archive file is deleted when the archive
is full (or messages are deleted directly if the archive is off). Click the status-bar
**DB / Archive** percentages for exact sizes and a short explanation with links to these settings and to **About**.
**About** lists topics on the left — receiving, the log view, search, the timeline, storage and
the other pages — and shows one explanation at a time.
In **Settings**, the (i) beside an option explains that option (ports and the firewall,
unencrypted UDP/TCP, and changes that apply after a restart).
Upgrading preserves your data and settings.

- UDP and plain TCP are **unencrypted and unauthenticated**. Use trusted networks
  and limit firewall access to known senders. TLS is available in Settings.
- The local database is not encrypted.
- Messages are ordered by reception time, not the device's clock. UDP can lose messages.

## Optional AI access

The built-in, read-only MCP server lets compatible AI assistants query stored logs.
Click the **MCP** status indicator to copy the connection configuration, or disable
the server in **Settings**.

**Privacy:** MCP is accessible only on this PC, but other local programs can read it
without authentication. Your AI integration may send queried log content to an
external provider.

## More information

- [Detailed usage, TLS setup, and troubleshooting](docs/REFERENCE.md#usage)
- [Run from source](docs/REFERENCE.md#installation)
- [Build, tests, and screenshot generation](docs/REFERENCE.md#distribution-exe--installer)
- [Report a problem](https://github.com/Sir2B/SyslogMonitor/issues)

**License:** [MIT](LICENSE). Windows packages include Qt/PySide6 and other third-party
license notices.

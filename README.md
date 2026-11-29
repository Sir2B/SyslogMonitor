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
display a warning.

## What you can do

- **Receive logs** over UDP, TCP, or TLS, even while minimized to the tray.
- **Find problems** with filters, search, highlights, and a zoomable timeline.
- **Analyze messages** by exact text, pattern, or similarity.
- **Compare logs** from two system starts or selected positions.
- **Import and export** logs in common formats.
- **Check syslog clients** with guided connection and certificate tests.
- **Customize the view** with themes, language, zoom, and column settings.

## Everyday controls

- Select a message to see its details and statistics.
- Click the timeline to jump to a time, or drag to zoom in.
- Press **Ctrl+F** to search logs or **F1 / Ctrl+K** to find pages and settings.
- **Clear view** hides older messages without deleting them.

See the [usage guide](docs/REFERENCE.md#usage) for controls and shortcuts.

## Storage and privacy

- Logs and settings are stored locally in `%LOCALAPPDATA%\SyslogMonitor`.
- Defaults: **30 days** or **2 GiB** of live data, plus a **4 GiB compressed archive**
  to keep older logs while saving space (e.g. ~35x, depending on log data).
  The oldest data is deleted when the archive is full.
- UDP and plain TCP are **unencrypted and unauthenticated**. Use trusted networks
  or configure TLS. The local database is not encrypted.
- Optional update checks contact GitHub; no logs are sent.

## Optional AI access

The read-only MCP server lets compatible AI assistants query logs. Other local
programs can access it without authentication; AI integrations may send queried
logs to external providers. Configure or disable it in **Settings**.

## More information

- [Detailed usage, TLS setup, and troubleshooting](docs/REFERENCE.md#usage)
- [Run from source](docs/REFERENCE.md#installation)
- [Build, tests, and screenshot generation](docs/REFERENCE.md#distribution-exe--installer)
- [Report a problem](https://github.com/Sir2B/SyslogMonitor/issues)

**License:** [MIT](LICENSE). Windows packages include Qt/PySide6 and other third-party
license notices.

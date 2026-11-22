"""Rich-text snippets for the main window status bar (pure functions, no widgets)."""

from __future__ import annotations

import html

from syslog_monitor.firewall import FirewallCheck, Level
from syslog_monitor.i18n import tr
from syslog_monitor.stats import StatsSnapshot
from syslog_monitor.ui.formatting import format_bytes, format_count
from syslog_monitor.ui.palette import status_color

GREEN, AMBER, RED, GREY = "#1a7f37", "#9a6700", "#b00020", "#666"


def _bold(text: str, color: str) -> str:
    return f"<b style='color:{status_color(color)}'>{text}</b>"


def _span(text: str, color: str) -> str:
    return f"<span style='color:{status_color(color)}'>{text}</span>"


def counters(snap: StatsSnapshot, rates, *, compact: bool) -> tuple[str, str]:
    """(label HTML, plain tooltip) for received/stored/queued counts, rates and losses."""
    counts = tr("Received {received} · stored {stored} · queued {queued}",
                received=format_count(snap.received), stored=format_count(snap.persisted),
                queued=format_count(snap.queued))
    live_rates = tr("Live: {received:.1f}/s received · {stored:.1f}/s stored · {dropped:.1f}/s dropped",
                    received=rates.received, stored=rates.persisted, dropped=rates.dropped)
    text = tr("Reception {rate:.1f}/s", rate=rates.received)
    if snap.queued:
        text += " · " + tr("Queued {count}", count=format_count(snap.queued))
    losses = snap.dropped_queue_full + snap.dropped_write_error + snap.dropped_tcp_framing
    if losses:
        text += " · " + _bold(f"{tr('dropped')} {format_count(losses)}", RED)
    if snap.tcp_connections_rejected:
        text += " · " + _bold(f"{tr('TCP connections rejected')} {format_count(snap.tcp_connections_rejected)}", RED)
    if snap.tls_handshake_failures:
        text += " · " + _bold(f"{tr('TLS handshakes failed')} {format_count(snap.tls_handshake_failures)}", AMBER)
    return text, f"{counts}\n{live_rates}"


def counters_explanation(snap: StatsSnapshot, rates) -> str:
    _, tip = counters(snap, rates, compact=True)
    intro = tr("Received and stored are totals since this program started, not counts for the selected "
               "time range. Stopping reception does not reset them. Restarting the program does.")
    queue = tr("Queued is the number of messages currently waiting to be written to the database. "
               "It is a current value, not a total. Received messages may still be waiting or may "
               "have been dropped; stored means successfully written, not the current database size.")
    rate = tr("Rates per second are averages since the previous status update. Filters, archives and "
              "the displayed time range do not affect these counters.")
    losses = snap.dropped_queue_full + snap.dropped_write_error + snap.dropped_tcp_framing
    details = tr("Dropped {dropped} · TCP connections rejected {rejected} · TLS handshakes failed {failed}",
                 dropped=format_count(losses), rejected=format_count(snap.tcp_connections_rejected),
                 failed=format_count(snap.tls_handshake_failures))
    return (f"<p>{intro}</p><p>{html.escape(tip).replace(chr(10), '<br>')}</p>"
            f"<p>{queue}</p><p>{rate}</p><p>{details}</p>")


def storage(snap: StatsSnapshot, max_bytes: int, archive_max_bytes: int = 0) -> str:
    db = f"{100 * snap.storage_bytes / max_bytes:.0f}%" if max_bytes > 0 else tr("off")
    archive_usage = (f"{100 * snap.archive_bytes / archive_max_bytes:.0f}%"
                     if archive_max_bytes > 0 else tr("off"))
    archive = f"{tr('Archive')} {archive_usage}"
    if snap.archive_expiring_ms:
        archive = _span(archive + " ⏳", AMBER)
    text = f"DB {db} · {archive}"
    if snap.writer_error:
        return f"{_bold(html.escape(snap.writer_error), RED)} · {text}"
    if snap.storage_budget_exceeded:
        return f"{_bold(tr('Budget exceeded'), AMBER)} · {text}"
    return text


def storage_explanation(snap: StatsSnapshot, max_bytes: int, archive_max_bytes: int = 0) -> str:
    """Popup for the DB / archive status: current sizes plus links to Settings and About."""
    from syslog_monitor.ui.guide import HELP_OVERVIEW, HELP_STORAGE, SETTINGS_ARCHIVE, SETTINGS_BUDGET

    parts = ["<p>" + tr(
        "<b>Live data (DB)</b> {used} of {limit}: the database Logs shows, searches and filters directly.",
        used=format_bytes(snap.storage_bytes), limit=format_bytes(max_bytes)) + "</p>"]
    if archive_max_bytes:
        parts.append("<p>" + tr(
            "<b>Archive</b> {used} of {limit}: older messages, compressed. Choose one in the "
            "<b>Live data</b> selector next to the time range. Reception continues meanwhile.",
            used=format_bytes(snap.archive_bytes), limit=format_bytes(archive_max_bytes)) + "</p>")
    else:
        parts.append("<p>" + tr(
            "<b>Archive</b> is off ({used}). Messages past the retention period or storage budget "
            "are deleted instead of kept.", used=format_bytes(snap.archive_bytes)) + "</p>")
    if snap.writer_error:
        parts.append(f"<p>{html.escape(snap.writer_error)}</p>")
    elif snap.storage_budget_exceeded:
        parts.append("<p>" + tr("The live database is over its storage budget. The oldest messages "
                                "are being archived or deleted.") + "</p>")
    if snap.archive_expiring_ms:
        from syslog_monitor.ui.formatting import format_ts
        parts.append("<p>" + tr(
            "The archive is almost full. Archived messages up to {time} will be deleted soon.",
            time=format_ts(snap.archive_expiring_ms)[:16]) + "</p>")
    parts.append(
        "<p>"
        f'<a href="{SETTINGS_BUDGET}">{tr("Open storage budget in Settings")}</a><br>'
        f'<a href="{SETTINGS_ARCHIVE}">{tr("Open archive budget in Settings")}</a><br>'
        f'<a href="{HELP_STORAGE}">{tr("More about storage and the archive…")}</a><br>'
        f'<a href="{HELP_OVERVIEW}">{tr("All explanations")}</a>'
        "</p>")
    return "".join(parts)


def storage_tooltip(snap: StatsSnapshot) -> str:
    if not snap.archive_expiring_ms:
        return ""
    from syslog_monitor.ui.formatting import format_ts
    return tr("The archive is almost full. Archived messages up to {time} will be deleted soon.\n"
              "Increase the archive budget in Settings or export them to keep them.",
              time=format_ts(snap.archive_expiring_ms)[:16])


def listener(snap: StatsSnapshot, listening: bool) -> str:
    if snap.listener_state == "error":
        text = _bold(snap.listener_error, RED)
        if listening:
            text += f" · {tr('Still receiving on')} {snap.listener_display_address}"
        return text
    if listening:
        return _span(f"{snap.listener_display_address} {tr('active')}", GREEN)
    return _span(tr("Receiving stopped"), GREY)


def firewall(check: FirewallCheck) -> tuple[str, str]:
    """(link HTML, tooltip) for the firewall indicator."""
    text, color = {
        Level.OK: (tr("Firewall ✓"), GREEN),
        Level.WARNING: (tr("⚠ Firewall: port not allowed"), AMBER),
        Level.ERROR: (tr("✖ Firewall blocked"), RED),
        Level.UNKNOWN: (tr("Firewall ?"), GREY),
    }[check.level]
    weight = "bold" if check.level >= Level.WARNING else "normal"
    html = (f"<a href='firewall' style='color:{status_color(color)};font-weight:{weight};"
            f"text-decoration:none'>{text}</a>")
    return html, "\n".join((check.summary, *check.details, tr("Click for details")))


def mcp(service) -> tuple[str, str]:
    """(link HTML, tooltip) for the MCP indicator; ``service`` may be disabled."""
    if service is None or not service.enabled:
        text, color, tip = tr("MCP off"), GREY, tr("MCP server for AI assistants is disabled.")
    elif service.running:
        host = getattr(service, "host", "127.0.0.1")
        local = host.startswith("127.")
        text, color = f"MCP ✓ {'' if local else host}:{service.port}", GREEN
        tip = tr("MCP server (read-only, no authentication): {url}", url=service.url)
        if not local:
            tip += "\n" + tr("Listening on {address} – reachable from the network.",
                              address=f"{host}:{service.port}")
    elif service.starting:
        text, color, tip = "MCP …", GREY, tr("MCP server is starting")
    else:
        text, color, tip = "✖ MCP", RED, service.error
    html = f"<a href='mcp' style='color:{status_color(color)};text-decoration:none'>{text}</a>"
    return html, f"{tip}\n{tr('Click for details')}"


def mode(live: bool) -> tuple[str, str]:
    """(label HTML, tooltip) for the autoscroll state."""
    if live:
        return (f"&nbsp;{_bold('● ' + tr('Autoscroll on'), GREEN)}",
                tr("Autoscroll follows the newest messages."))
    return (f"&nbsp;{_bold('⏸ ' + tr('Autoscroll off'), AMBER)}",
            tr("Autoscroll is off; receiving and storage continue.\n"
               "Use the bar at the newest end of the table to show the newest messages or enable autoscroll."))

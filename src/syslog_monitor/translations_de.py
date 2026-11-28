"""German UI translations."""

GERMAN_TRANSLATIONS = {
    "Compare starts": "Starts vergleichen",
    "Compare logs from two system starts": "Logs zweier Systemstarts vergleichen",
    "Boot log comparison": "Systemstarts vergleichen",
    "Log comparison": "Logvergleich",
    "Compare logs": "Logs vergleichen",
    "Compare system starts or selected log positions":
        "Systemstarts oder ausgewählte Logpositionen vergleichen",
    "Compare selected logs": "Ausgewählte Logs vergleichen",
    "Compare marked positions ({count}/2)": "Markierte Positionen vergleichen ({count}/2)",
    "Select two log messages, or mark two positions using the context menu.":
        "Zwei Logmeldungen auswählen oder zwei Positionen über das Kontextmenü markieren.",
    "Clear comparison marks": "Vergleichsmarkierungen löschen",
    "Mark position for comparison": "Position für Vergleich markieren",
    "Select a log message to mark.": "Eine Logmeldung zum Markieren auswählen.",
    "This log position is already marked.": "Diese Logposition ist bereits markiert.",
    "Comparison position {count}/2 marked.": "Vergleichsposition {count}/2 markiert.",
    "Comparison marks cleared.": "Vergleichsmarkierungen gelöscht.",
    "Select or mark two log messages to compare.":
        "Zwei Logmeldungen zum Vergleichen auswählen oder markieren.",
    "Selected log messages are no longer available.": "Die ausgewählten Logmeldungen sind nicht mehr verfügbar.",
    "Selected log message no longer exists": "Die ausgewählte Logmeldung ist nicht mehr vorhanden",
    "Selected log message no longer belongs to the selected device":
        "Die ausgewählte Logmeldung gehört nicht mehr zum ausgewählten Gerät",
    "Selected log positions ready to compare.": "Die ausgewählten Logpositionen können verglichen werden.",
    "Selected log positions (0 seconds: until the end of each sender's data):":
        "Ausgewählte Logpositionen (0 Sekunden: bis zum Ende der Daten des jeweiligen Absenders):",
    "Choose system starts": "Systemstarts auswählen",
    "Compare this many seconds from each selected message. 0 continues to the end of each sender's data.":
        "So viele Sekunden ab jeder ausgewählten Meldung vergleichen. "
        "0 berücksichtigt alle weiteren Daten des jeweiligen Absenders.",
    "Waiting for the previous operation…": "Vorheriger Vorgang wird abgeschlossen…",
    "Comparison": "Vergleich",
    "Status": "Status",
    "Missing": "Fehlt",
    "(missing)": "(fehlt)",
    "Same": "Gleich",
    "Match (normalized)": "Normalisiert gleich",
    "Duration:": "Dauer:",
    "Next red difference": "Nächster roter Unterschied",
    "Next yellow difference": "Nächster gelber Unterschied",
    "Jump to the next message present on only one side.":
        "Zur nächsten Meldung springen, die nur auf einer Seite vorkommt.",
    "Jump to the next normalized match with different original text.":
        "Zur nächsten normalisiert gleichen Meldung mit unterschiedlichem Originaltext springen.",
    "Difference overview": "Unterschiedsübersicht",
    "Loading": "Laden",
    "Loading devices and boots…": "Geräte und Systemstarts werden geladen…",
    "Severity quick filter": "Schnellfilter Schweregrad",
    "Facility quick filter": "Schnellfilter Facility",
    "Sender quick filter": "Schnellfilter Absender",
    "Application quick filter": "Schnellfilter Anwendung",
    "Click: select one; click again: show all. Ctrl+click: add or remove.":
        "Klick: einen Wert auswählen; erneut klicken: alle anzeigen. Strg+Klick: hinzufügen oder entfernen.",
    "Facility: unknown": "Facility: unbekannt",
    "Facilities: {count} selected": "Facilities: {count} ausgewählt",
    "Sender:": "Absender:",
    "More…": "Mehr…",
    "Showing the 300 most frequent values.": "Die 300 häufigsten Werte werden angezeigt.",
    "Go to original message": "Zur Originalmeldung springen",
    "Original log message is unavailable": "Die Originalmeldung ist nicht verfügbar",
    "Original log message belongs to another database": "Die Originalmeldung gehört zu einer anderen Datenbank",
    "Opening original log message…": "Originalmeldung wird geöffnet…",
    "Original log message no longer exists": "Die Originalmeldung ist nicht mehr vorhanden",
    "Open original log message": "Originalmeldung öffnen",
    "The original message is excluded by the active filters. Opening it will "
    "disable filter rules (their definitions are retained), select all severities "
    "and facilities, clear quick filters, and turn off highlight-only filtering. "
    "These changes also apply to subsequent paging. Continue?":
        "Die Originalmeldung wird durch aktive Filter ausgeschlossen. Zum Öffnen werden Filterregeln "
        "deaktiviert (ihre Definitionen bleiben erhalten), alle Schweregrade und Facilities ausgewählt, "
        "Schnellfilter gelöscht und der Nur-Highlights-Filter ausgeschaltet. Diese Änderungen gelten "
        "auch beim weiteren Blättern. Fortfahren?",
    "Opening original log message cancelled; filters unchanged":
        "Öffnen der Originalmeldung abgebrochen; Filter unverändert",
    "filters disabled (rules retained; severity, facility, quick filters and highlight-only cleared)":
        "Filter deaktiviert (Regeln erhalten; Schweregrad, Facility, Schnellfilter und Nur-Highlights zurückgesetzt)",
    "zoom reset": "Zoom zurückgesetzt",
    "time range changed to All": "Zeitraum auf Alle gesetzt",
    "Original log message selected": "Originalmeldung ausgewählt",
    "Red: unmatched messages. Yellow: matching messages with different original text. "
    "Click a marker lane to jump to a difference.":
        "Rot: einseitige Meldungen. Gelb: passende Meldungen mit unterschiedlichem Originaltext. "
        "Eine Markierungsspur anklicken, um zu einem Unterschied zu springen.",
    "Left": "Links",
    "Right": "Rechts",
    "Device:": "Gerät:",
    "Boot:": "Systemstart:",
    "Tolerate reordered messages": "Vertauschte Meldungen tolerieren",
    " seconds": " Sekunden",
    "Duration (seconds, 0 = entire boot):": "Dauer (Sekunden, 0 = gesamter Start):",
    "Compare this many seconds from each start. 0 compares the entire available boot.":
        "So viele Sekunden ab jedem Start vergleichen. 0 vergleicht den gesamten verfügbaren Start.",
    "Numbers in message text are ignored, including numbers in addresses and identifiers.":
        "Zahlen im Nachrichtentext werden ignoriert, auch in Adressen und Kennungen.",
    "Reordered messages must be within this interval in both starts. "
    "Messages in the same order can occur at different relative times.":
        "Vertauschte Meldungen müssen bei beiden Starts innerhalb dieses Zeitfensters liegen. "
        "Meldungen in gleicher Reihenfolge dürfen zu unterschiedlichen relativen Zeiten auftreten.",
    "Reordering window:": "Zeitfenster für Vertauschungen:",
    "Reload devices and boots": "Geräte und Starts neu laden",
    "Compare": "Vergleichen",
    "Only message text is compared; severity and application are not. "
    "Missing logs, logs truncated by retention, and a boot still in progress can affect comparison results. "
    "Matching is heuristic; very complex comparisons may require a shorter duration.":
        "Verglichen wird nur der Nachrichtentext, nicht Schweregrad oder Anwendung. "
        "Fehlende oder durch Aufbewahrungsregeln abgeschnittene Logs sowie noch laufende Starts "
        "können das Vergleichsergebnis beeinflussen. Die Zuordnung ist heuristisch; bei sehr "
        "komplexen Vergleichen kann eine kürzere Dauer nötig sein.",
    "Comparison is too complex for the current time range. Limit the duration and try again.":
        "Der Vergleich ist für den gewählten Zeitraum zu komplex. Bitte die Dauer begrenzen und erneut versuchen.",
    "A non-empty boot marker is required": "Ein nicht leerer Startmarker ist erforderlich.",
    "Common": "Gemeinsam",
    "Only left": "Nur links",
    "Only right": "Nur rechts",
    "Frequencies": "Häufigkeiten",
    "Relative time (left)": "Relative Zeit (links)",
    "Original text (left)": "Originaltext (links)",
    "Relative time (right)": "Relative Zeit (rechts)",
    "Original text (right)": "Originaltext (rechts)",
    "Relative time": "Relative Zeit",
    "Original text": "Originaltext",
    "Message example": "Beispielnachricht",
    "Left count": "Anzahl links",
    "Right count": "Anzahl rechts",
    "Left − right": "Links − rechts",
    "Select a row to inspect the full original text.": "Eine Zeile auswählen, um den vollständigen Originaltext anzuzeigen.",
    "Select two boots to compare.": "Zwei Systemstarts zum Vergleichen auswählen.",
    "Error: {error}": "Fehler: {error}",
    "No devices available.": "Keine Geräte vorhanden.",
    "No boots available for the selected device.": "Keine Starts für das ausgewählte Gerät vorhanden.",
    "Comparing…": "Vergleich läuft…",
    "Common: {common} · Only left: {left} · Only right: {right}":
        "Gemeinsam: {common} · Nur links: {left} · Nur rechts: {right}",
    "Highlighted messages only": "Nur hervorgehobene Meldungen",
    "Filter highlighted messages": "Hervorgehobene Meldungen filtern",
    "Match any enabled highlight rule, together with the other filters.":
        "Mindestens eine aktive Highlight-Regel muss passen. Die anderen Filter gelten weiterhin.",
    "Toggle filtering to messages matching enabled highlight rules.":
        "Nach Meldungen mit passenden aktiven Highlight-Regeln filtern. Erneut klicken, um den Filter aufzuheben.",
    "Click the Highlight counter beside the severity counts to filter highlighted messages only. "
    "The other filters still apply. Click again, choose All, or reset filters to remove it.":
        "Der Highlight-Zähler neben den Schweregraden filtert auf hervorgehobene Meldungen. "
        "Die anderen Filter gelten weiterhin. Erneut klicken, Alle wählen oder die Filter zurücksetzen hebt ihn auf.",
    "Table settings and columns": "Tabelleneinstellungen und Spalten",
    "Message order": "Nachrichtenreihenfolge",
    "Newest at bottom": "Neueste unten",
    "Newest at top": "Neueste oben",
    "Invalid message order — using newest at top": "Ungültige Nachrichtenreihenfolge – Neueste oben wird verwendet",
    "1 message below": "1 Nachricht darunter",
    "{count} messages below": "{count} Nachrichten darunter",
    "Time since the immediately older loaded message in the filtered list, "
    "using the same timestamps as Time. Blank when no older comparison message is loaded.":
        "Zeit seit der unmittelbar älteren geladenen Nachricht in der gefilterten Liste, "
        "anhand derselben Zeitstempel wie Zeit. Leer, wenn keine ältere Vergleichsnachricht geladen ist.",
    "TimeDiff format": "TimeDiff-Format",
    "Days, hours, minutes, seconds, milliseconds": "Tage, Stunden, Minuten, Sekunden, Millisekunden",
    "Milliseconds only": "Nur Millisekunden",
    "Compact time": "Kompakte Zeit",
    "Invalid TimeDiff format — using duration": "Ungültiges TimeDiff-Format – Dauer wird verwendet",
    "Search pages, functions and settings...": "Seiten, Funktionen und Einstellungen suchen...",
    "No matching pages, functions or settings.": "Keine passenden Seiten, Funktionen oder Einstellungen.",
    "Search everywhere": "Programmweite Suche",
    "Next (older) match": "Nächster (älterer) Treffer",
    "Previous (newer) match": "Vorheriger (neuerer) Treffer",
    "Toggle this matching option in the log search field.": "Diese Suchoption im Suchfeld der Logansicht umschalten.",
    "F1 or Ctrl+K opens the program-wide search for pages, functions and settings. "
    "Keyboard shortcuts are shown on the right of its results.":
        "F1 oder Strg+K öffnet die programmweite Suche nach Seiten, Funktionen und Einstellungen. "
        "Die Tastenkürzel werden rechts neben den Treffern angezeigt.",
    "Search pages and functions...": "Seiten und Funktionen suchen...",
    "Search results": "Suchergebnisse",
    "No matching pages or functions.": "Keine passenden Seiten oder Funktionen.",
    "Enter: open  |  Esc: close": "Enter: öffnen  |  Esc: schließen",
    "Search logs": "Logs durchsuchen",
    "Identical text": "Identischer Text",
    "Pattern (regex)": "Muster (Regex)",
    "Count messages with exactly the same text.": "Nachrichten mit exakt gleichem Text zählen.",
    "Count messages matching the regex: only numbers may differ.":
        "Nachrichten zählen, die zur Regex passen: Nur Zahlen dürfen sich unterscheiden.",
    "Count messages whose words match at least {percent} % of this message.":
        "Nachrichten zählen, deren Wörter zu mindestens {percent} % mit dieser Nachricht übereinstimmen.",
    "Similar ({percent} %)": "Ähnlich ({percent} %)",
    "Similarity": "Ähnlichkeit",
    "Similar: all senders and applications.": "Ähnlich: alle Absender und Anwendungen.",
    "Common: {common}": "Gemeinsam: {common}",
    "Part shared by all similar messages; … marks differing words.":
        "Teil, den alle ähnlichen Nachrichten gemeinsam haben; … markiert abweichende Wörter.",
    "Regex pattern": "Regex-Muster",
    "Editable Python regex (search; use ^ and $ for whole messages). Press Enter to apply.\n"
    "Automatic pattern: numbers are replaced by {number}; all other characters must match.":
        "Bearbeitbare Python-Regex (Suche; ^ und $ für ganze Nachrichten). Mit Enter übernehmen.\n"
        "Automatisches Muster: Zahlen werden durch {number} ersetzt; alle anderen Zeichen müssen übereinstimmen.",
    "Reset to the automatic pattern": "Auf automatisches Muster zurücksetzen",
    "Invalid regex: {error}": "Ungültige Regex: {error}",
    "Custom regex": "Eigene Regex",
    "Copy": "Kopieren",
    "Copy regex to the clipboard": "Regex in die Zwischenablage kopieren",
    "Occurrences over time": "Vorkommen im Zeitverlauf",
    "max {count} per {bucket}": "max. {count} pro {bucket}",
    "{start} – {end}: {count} occurrences": "{start} – {end}: {count} Vorkommen",
    "σ {deviation:.2f}/h": "σ {deviation:.2f}/h",
    "{start} – {end} · per {bucket}": "{start} – {end} · pro {bucket}",
    "Regex: {regex}": "Regex: {regex}",
    "Message inspector": "Nachrichteninspektor",
    "Show 1 more active entry": "1 weiteren aktiven Eintrag anzeigen",
    "Show {count} more active entries": "{count} weitere aktive Einträge anzeigen",
    "Inspector layout": "Inspektor-Layout",
    "Storage and archive": "Speicher und Archiv",
    "Show message inspector": "Nachrichteninspektor anzeigen",
    "Selecting a message does not move the table horizontally. Hide unneeded columns using the table header. Right-click a message and choose Show message inspector to reopen its details.":
        "Beim Auswählen einer Nachricht bleibt die horizontale Tabellenposition erhalten. Nicht benötigte Spalten lassen sich im Tabellenkopf ausblenden. Rechtsklick auf eine Nachricht und „Nachrichteninspektor anzeigen“ öffnet ihre Details wieder.",
    "Reception {rate:.1f}/s": "Empfang {rate:.1f}/s",
    "Queued {count}": "Wartend {count}",
    "Disable autoscroll": "Autoscroll ausschalten",
    "Open the latest release": "Neueste Version öffnen",
    "Interface zoom is {percent}. Open the popup to reset, or press Ctrl+0.":
        "Oberflächenzoom: {percent}. Zum Zurücksetzen das Popup öffnen oder Strg+0 drücken.",
    "Received and stored are totals since this program started, not counts for the selected time range. Stopping reception does not reset them. Restarting the program does.":
        "Empfangen und gespeichert sind Summen seit diesem Programmstart, nicht für den gewählten Zeitraum. Empfang stoppen setzt sie nicht zurück, ein Programmneustart schon.",
    "Queued is the number of messages currently waiting to be written to the database. It is a current value, not a total. Received messages may still be waiting or may have been dropped; stored means successfully written, not the current database size.":
        "In der Warteschlange steht die aktuelle Anzahl der Nachrichten, die noch in die Datenbank geschrieben werden müssen. Das ist keine Summe. Empfangene Nachrichten können noch warten oder verworfen worden sein. Gespeichert bedeutet erfolgreich geschrieben, nicht die aktuelle Datenbankgröße.",
    "Rates per second are averages since the previous status update. Filters, archives and the displayed time range do not affect these counters.":
        "Die Raten pro Sekunde sind Durchschnittswerte seit der letzten Statusaktualisierung. Filter, Archive und der angezeigte Zeitraum beeinflussen diese Zähler nicht.",
    "Dropped {dropped} · TCP connections rejected {rejected} · TLS handshakes failed {failed}":
        "Verworfen {dropped} · TCP-Verbindungen abgelehnt {rejected} · TLS-Handshakes fehlgeschlagen {failed}",
    "Devices send syslog to the displayed listening address and port. UDP does not confirm delivery and can lose messages. UDP and plain TCP are unencrypted; TLS encrypts the connection. Reception continues independently of autoscroll.":
        "Geräte senden Syslog an die angezeigte Empfangsadresse und den Port. UDP bestätigt die Zustellung nicht und kann Nachrichten verlieren. UDP und normales TCP sind unverschlüsselt; TLS verschlüsselt die Verbindung. Der Empfang läuft unabhängig von Autoscroll.",
    "Inspector below": "Inspektor unten",
    "Inspector on the right": "Inspektor rechts",
    "Could not restore inspector layout": "Inspektor-Layout konnte nicht wiederhergestellt werden",
    "Invalid inspector layout — using bottom": "Ungültiges Inspektor-Layout – unten wird verwendet",
    "Standard deviation: {deviation:.2f}/hour": "Standardabweichung: {deviation:.2f}/Stunde",
    "Message statistics": "Nachrichtenstatistik",
    "Calculating message statistics…": "Nachrichtenstatistik wird berechnet…",
    "Statistics failed: {message}": "Statistik fehlgeschlagen: {message}",
    "Same sender and application; active filters and time range (including zoom).":
        "Gleicher Sender und gleiche Anwendung; aktive Filter und Zeitraum (einschließlich Zoom).",
    "Sender: {sender} · Application: {app}": "Sender: {sender} · Anwendung: {app}",
    "Occurrences: {count}": "Vorkommen: {count}",
    "Only numbers vary; all other characters must match exactly. This is a heuristic, not semantic similarity.":
        "Nur Zahlen variieren; alle anderen Zeichen müssen exakt übereinstimmen. Dies ist eine Heuristik, keine semantische Ähnlichkeit.",
    "Rates include empty hours. Partial hours are time-weighted; minimum observation window: 1 second. For an open start, use the first matching sender/application event.":
        "Leere Stunden zählen mit. Angebrochene Stunden werden zeitlich gewichtet; Mindestzeitraum: 1 Sekunde. Bei offenem Beginn zählt das erste passende Ereignis des Senders/der Anwendung.",
    "Choose minimize or quit (Ctrl+Q)": "Minimieren oder Beenden auswählen (Strg+Q)",
    "Minimize or quit": "Minimieren oder beenden",
    "Minimize to tray": "In den Infobereich minimieren",
    "Minimize window": "Fenster minimieren",
    "Maximize": "Maximieren",
    "Restore": "Wiederherstellen",
    "Drag to move the window. Double-click to maximize or restore.":
        "Ziehen, um das Fenster zu verschieben. Doppelklick maximiert oder stellt wieder her.",
    "Quit application": "Anwendung beenden",
    "Receiving, storage and running jobs continue.": "Empfang, Speicherung und laufende Aufgaben laufen weiter.",
    "Stops receiving and running jobs, then closes the application.":
        "Stoppt den Empfang und laufende Aufgaben und schließt anschließend die Anwendung.",
    "Analysis": "Analyse",
    "How often each message occurred": "Wie oft welche Meldung vorkam",
    "Message analysis": "Meldungsanalyse",
    "Exact text": "Exakter Text",
    "Only identical messages are counted together.": "Nur identische Meldungen werden zusammengezählt.",
    "Ignore numbers": "Zahlen ignorieren",
    "Messages that differ only in numbers are counted together; numbers are shown as #.":
        "Meldungen, die sich nur in Zahlen unterscheiden, werden zusammengezählt; Zahlen werden als # angezeigt.",
    "Similar texts": "Ähnliche Texte",
    "Messages are counted together when their words match at least the chosen similarity.":
        "Meldungen werden zusammengezählt, wenn ihre Wörter mindestens zur gewählten Ähnlichkeit "
        "übereinstimmen.",
    "Minimum share of matching words for similar texts": "Mindestanteil übereinstimmender Wörter für ähnliche Texte",
    "Similarity:": "Ähnlichkeit:",
    "Analyze": "Analysieren",
    "Count the messages again": "Meldungen erneut zählen",
    "Grouping:": "Gruppierung:",
    "Uses the current filters and time range of the log view.":
        "Verwendet die aktuellen Filter und den Zeitraum der Log-Ansicht.",
    "Count": "Anzahl",
    "Share": "Anteil",
    "Variants": "Varianten",
    "First": "Erste",
    "Last": "Letzte",
    "Number of different exact messages in this group": "Anzahl unterschiedlicher exakter Meldungen in dieser Gruppe",
    "Analyzing…": "Analysiere…",
    "{pattern}\n\nExample: {example}": "{pattern}\n\nBeispiel: {example}",
    "{count} similar patterns": "{count} ähnliche Muster",
    "{groups} groups from {total} messages": "{groups} Gruppen aus {total} Meldungen",
    "Similar texts were grouped from the {limit} most frequent patterns.":
        "Ähnliche Texte wurden aus den {limit} häufigsten Mustern gruppiert.",
    "Only the {limit} most frequent groups are shown.": "Nur die {limit} häufigsten Gruppen werden angezeigt.",
    "Analysis failed: {error}": "Analyse fehlgeschlagen: {error}",
    "Check for updates automatically": "Automatisch nach Updates suchen",
    "Checks GitHub once at startup. No popups or automatic downloads.":
        "Prüft GitHub einmal beim Start. Keine Popups oder automatischen Downloads.",
    "Update check setting must be true or false.": "Update-Prüfung muss wahr oder falsch sein.",
    "Update available: {version}": "Update verfügbar: {version}",
    "Open the latest release on GitHub. No automatic installation.":
        "Neueste Version auf GitHub öffnen. Keine automatische Installation.",
    "Could not open the update release page.": "Die Update-Seite konnte nicht geöffnet werden.",
    "Autoscroll on": "Autoscroll an",
    "Autoscroll off": "Autoscroll aus",
    "Start receiving": "Empfang starten",
    "Stop receiving": "Empfang stoppen",
    "Autoscroll is off; receiving and storage continue.\n"
    "Use the bar at the newest end of the table to show the newest messages or enable autoscroll.":
        "Autoscroll ist aus; Empfang und Speicherung laufen weiter.\n"
        "Über die Leiste am neuesten Ende der Tabelle die neuesten Einträge anzeigen oder Autoscroll aktivieren.",
    "▲ Show newest": "▲ Neueste anzeigen",
    "▼ Show newest": "▼ Neueste anzeigen",
    "Jump to the newest matching messages once (F5). Autoscroll stays off.":
        "Einmal zu den neuesten passenden Einträgen springen (F5). Autoscroll bleibt aus.",
    "Enable autoscroll": "Autoscroll aktivieren",
    "Jump to the newest messages and keep following new ones.":
        "Zu den neuesten Einträgen springen und neuen Nachrichten weiter folgen.",
    "no newer messages": "keine neueren Nachrichten",
    "1 message above": "1 Nachricht darüber",
    "{count} messages above": "{count} Nachrichten darüber",
    "{count} new since pausing": "davon {count} neu seit Pause",
    "Logs": "Logs",
    "Export": "Export",
    "Client validation": "Clientprüfung",
    "About": "Über",
    "Autoscroll to newest": "Automatisch zum neuesten Eintrag",
    "Follow new messages. Scrolling into history turns autoscroll off.\nReceiving and storage continue when autoscroll is off.":
        "Neuen Nachrichten folgen. Beim Scrollen in die Historie wird Autoscroll ausgeschaltet.\nEmpfang und Speicherung laufen ohne Autoscroll weiter.",
    "Jump to the newest matching messages once (F5). Autoscroll stays unchanged.":
        "Einmal zum neuesten passenden Eintrag springen (F5). Autoscroll bleibt unverändert.",
    "Expand sidebar": "Seitenleiste ausklappen",
    "Collapse sidebar": "Seitenleiste einklappen",
    "Apply settings": "Einstellungen übernehmen",
    "This facility is not supported by the Linux logger trigger; send the message manually.":
        "Diese Facility wird von der Linux-logger-Auslösung nicht unterstützt; die Nachricht manuell senden.",
    "Use the destination port configured on the device, e.g. 514. Stop normal reception first if it uses the same port and protocol.":
        "Den auf dem Gerät konfigurierten Zielport verwenden, z. B. 514. Den normalen Empfang vorher stoppen, wenn er denselben Port und dasselbe Protokoll verwendet.",
    "SSH key warning: {warning}": "SSH-Schlüsselwarnung: {warning}",
    "Could not save client check settings.": "Client-Prüfeinstellungen konnten nicht gespeichert werden.",
    "Could not restore some client check settings; check the fields.":
        "Einige Client-Prüfeinstellungen konnten nicht geladen werden; bitte die Felder prüfen.",
    "Optional: pin a verified SHA256 fingerprint": "Optional: geprüften SHA256-Fingerabdruck festlegen",
    "SSH fingerprint (optional):": "SSH-Fingerabdruck (optional):",
    "Trust SSH host?": "SSH-Host vertrauen?",
    "This SSH host is not known yet:\n{host}\n{algorithm}\n{fingerprint}":
        "Dieser SSH-Host ist noch unbekannt:\n{host}\n{algorithm}\n{fingerprint}",
    "Compare the fingerprint with the device through a trusted channel. Accept and remember this host? Changed keys will be blocked.":
        "Den Fingerabdruck über einen vertrauenswürdigen Weg mit dem Gerät vergleichen. Diesen Host akzeptieren und merken? Geänderte Schlüssel werden blockiert.",
    "SSH host key was not accepted.": "SSH-Hostschlüssel wurde nicht akzeptiert.",
    "SSH runs Linux logger locally after the listener is ready. Configure syslog forwarding on the device yourself. Known SSH hosts are recognized automatically; new hosts require confirmation once. Changed host keys are rejected. Credentials are not saved. SSH cannot force your syslog daemon to reconnect.":
        "SSH führt Linux logger lokal aus, sobald der Empfänger bereit ist. Die Syslog-Weiterleitung auf dem Gerät selbst konfigurieren. Bekannte SSH-Hosts werden automatisch erkannt; neue Hosts einmal bestätigen. Geänderte Hostschlüssel werden abgelehnt. Zugangsdaten werden nicht gespeichert. SSH kann den Syslog-Dienst nicht zur Wiederverbindung zwingen.",
    "Empty: SSH agent and keys in ~/.ssh": "Leer: SSH-Agent und Schlüssel in ~/.ssh",
    "Client checks…": "Client prüfen…",
    "Syslog client checks": "Syslog-Client prüfen",
    "UDP message": "UDP-Nachricht",
    "TCP message and framing": "TCP-Nachricht und Framing",
    "TCP reconnect (two connections)": "TCP-Wiederverbindung (zwei Verbindungen)",
    "TLS positive control": "TLS-Positivtest",
    "TLS: untrusted CA": "TLS: nicht vertrauenswürdige CA",
    "TLS: wrong hostname": "TLS: falscher Hostname",
    "TLS: expired certificate": "TLS: abgelaufenes Zertifikat",
    "TLS: wrong certificate purpose": "TLS: falscher Zertifikatszweck",
    "Test:": "Test:",
    "Bind address:": "Abhöradresse:",
    "Test port:": "Testport:",
    "Client IPv4:": "Client-IPv4:",
    "TLS server name:": "TLS-Servername:",
    "Message format:": "Nachrichtenformat:",
    "Expected facility:": "Erwartete Facility:",
    "Expected severity:": "Erwarteter Schweregrad:",
    "Timeout:": "Zeitlimit:",
    "Send this text:": "Diesen Text senden:",
    "Configure your client to send to this PC's test port. Send the exact token above inside a syslog message with the selected format and PRI. For reconnect, send it on two separate connections. In manual mode, no commands are run on the client.\nFor TLS, export and trust the temporary CA on the client, configure the server name above, then complete the positive control before negative tests. Keep client settings unchanged between TLS tests and reconnect for each test. TLS positive control requires octet-counted framing. Missing traffic is inconclusive.\nThe normal receiver is unchanged. This is a guided check, not official certification.":
        "Den Client auf den Testport dieses PCs konfigurieren. Den obigen Prüftext unverändert in einer Syslog-Nachricht mit gewähltem Format und PRI senden. Beim Wiederverbindungstest auf zwei getrennten Verbindungen senden. Im manuellen Modus werden auf dem Client keine Befehle ausgeführt.\nFür TLS die temporäre CA exportieren und auf dem Client als vertrauenswürdig einrichten. Den obigen Servernamen konfigurieren und vor Negativtests den Positivtest abschließen. Die Client-Einstellungen zwischen TLS-Tests unverändert lassen und für jeden Test neu verbinden. Der TLS-Positivtest erfordert Octet-Counting-Framing. Fehlender Verkehr ist nicht eindeutig.\nDer normale Empfänger bleibt unverändert. Dies ist eine geführte Prüfung, keine offizielle Zertifizierung.",
    "Trigger message via SSH (Linux logger)": "Nachricht per SSH auslösen (Linux logger)",
    "SSH host:": "SSH-Host:",
    "SSH port:": "SSH-Port:",
    "SSH username:": "SSH-Benutzername:",
    "SSH password / key passphrase:": "SSH-Passwort / Schlüsselpassphrase:",
    "SSH private key file:": "SSH-Privatschlüsseldatei:",
    "Verified SSH fingerprint:": "Geprüfter SSH-Fingerabdruck:",
    "Send another message via SSH": "Weitere Nachricht per SSH senden",
    "SSH runs Linux logger locally after the listener is ready. Configure syslog forwarding on the device yourself. Verify the host fingerprint independently (ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub -E sha256). Credentials are not saved. SSH cannot force your syslog daemon to reconnect.":
        "SSH führt Linux logger lokal aus, sobald der Empfänger bereit ist. Die Syslog-Weiterleitung auf dem Gerät selbst konfigurieren. Den Host-Fingerabdruck unabhängig prüfen (ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub -E sha256). Zugangsdaten werden nicht gespeichert. SSH kann den Syslog-Dienst nicht zur Wiederverbindung zwingen.",
    "SSH trigger failed: {error}": "SSH-Auslösung fehlgeschlagen: {error}",
    "SSH logger completed; this does not prove syslog delivery.":
        "SSH logger abgeschlossen; dies belegt noch keine Syslog-Zustellung.",
    "SSH host, port and username are required.": "SSH-Host, Port und Benutzername sind erforderlich.",
    "Enter the verified SSH SHA256 host-key fingerprint.":
        "Den unabhängig geprüften SHA256-Fingerabdruck des SSH-Hostschlüssels eingeben.",
    "Enter an SSH password or private key file.": "Ein SSH-Passwort oder eine Privatschlüsseldatei eingeben.",
    "SSH trigger cancelled.": "SSH-Auslösung abgebrochen.",
    "SSH logger command timed out.": "Zeitlimit für SSH logger überschritten.",
    "Create test CA and export": "Test-CA erzeugen und exportieren",
    "Start check": "Prüfung starten",
    "Stop check": "Prüfung stoppen",
    "Export report": "Bericht exportieren",
    "Export test CA": "Test-CA exportieren",
    "Trust this test CA on the client; remove it after testing.":
        "Diese Test-CA auf dem Client als vertrauenswürdig einrichten; nach den Tests wieder entfernen.",
    "Check error: {error}": "Prüffehler: {error}",
    "Create and export a test CA for this server name first.":
        "Zuerst eine Test-CA für diesen Servernamen erzeugen und exportieren.",
    "Complete the TLS positive control with these settings first.":
        "Zuerst den TLS-Positivtest mit diesen Einstellungen abschließen.",
    "Starting isolated test listener…": "Separater Testempfänger wird gestartet…",
    "Listening on test port {port}. Send the test message now.":
        "Testport {port} ist bereit. Jetzt die Testnachricht senden.",
    "Stopping check…": "Prüfung wird gestoppt…",
    "passed": "bestanden",
    "failed": "fehlgeschlagen",
    "inconclusive": "nicht eindeutig",
    "Test cancelled.": "Prüfung abgebrochen.",
    "Client sent the test message despite an invalid certificate.":
        "Der Client hat die Testnachricht trotz ungültigem Zertifikat gesendet.",
    "Client returned a certificate-related TLS rejection alert.":
        "Der Client hat einen zertifikatsbezogenen TLS-Ablehnungsalert zurückgegeben.",
    "Test message failed the selected format, PRI, parser, or framing checks.":
        "Die Testnachricht entspricht nicht den gewählten Format-, PRI-, Parser- oder Framing-Prüfungen.",
    "Expected test message received.": "Erwartete Testnachricht empfangen.",
    "Required evidence was not observed before timeout.":
        "Die erforderlichen Nachweise wurden bis zum Zeitlimit nicht beobachtet.",
    "Enter a valid DNS hostname or IPv4 address.":
        "Einen gültigen DNS-Hostnamen oder eine IPv4-Adresse eingeben.",
    "Unknown diagnostic case.": "Unbekannter Prüffall.",
    "Invalid diagnostic port or timeout.": "Ungültiger Testport oder ungültiges Zeitlimit.",
    "A test token and supported message format are required.":
        "Ein Prüftext und ein unterstütztes Nachrichtenformat sind erforderlich.",
    "Invalid expected facility or severity.": "Ungültige erwartete Facility oder ungültiger Schweregrad.",
    "Complete the TLS positive control first.": "Zuerst den TLS-Positivtest abschließen.",
    "A TLS test certificate is required.": "Ein TLS-Testzertifikat ist erforderlich.",
    "Average: {mean:.2f} matches/hour; standard deviation: {deviation:.2f} matches/hour.\nHourly intervals start at the displayed minimap range. Empty hours count; partial hours are time-weighted. This is variation, not a confidence interval.":
        "Durchschnitt: {mean:.2f} Treffer/Stunde; Standardabweichung: {deviation:.2f} Treffer/Stunde.\nStundenintervalle beginnen am angezeigten Minikartenzeitraum. Leere Stunden zählen; angebrochene Stunden werden zeitlich gewichtet. Dies ist eine Streuung, kein Konfidenzintervall.",
    "0.0.0.0 = all network interfaces; 127.0.0.1 = local only":
        "0.0.0.0 = alle Netzwerkschnittstellen; 127.0.0.1 = nur lokal",
    "A changed data directory takes effect after restarting the application.":
        "Ein geändertes Datenverzeichnis wird nach einem Neustart der Anwendung verwendet.",
    "Add another highlight rule with its own color": "Weitere Markierungsregel mit eigener Farbe hinzufügen",
    "Add a filter rule. Empty rules are inactive.": "Filterregel hinzufügen. Leere Regeln sind inaktiv.",
    "All facilities": "Alle Facilities",
    "All rules (AND)": "Alle Regeln (UND)",
    "Appearance:": "Erscheinungsbild:",
    "Application:": "Anwendung:",
    "Boot marker:": "Startmarkierung:",
    "Browse…": "Durchsuchen…",
    "Cancel": "Abbrechen",
    "Choose CA for client certificates": "CA für Clientzertifikate auswählen",
    "Choose data directory": "Datenverzeichnis auswählen",
    "Choose TLS certificate": "TLS-Zertifikat auswählen",
    "Choose TLS private key": "TLS-Privatschlüssel auswählen",
    "Client CA:": "Client-CA:",
    "Columns to export": "Zu exportierende Spalten",
    "Could not read stored column visibility — showing all columns":
        "Gespeicherte Spaltenansicht konnte nicht gelesen werden – alle Spalten werden angezeigt",
    "Could not read stored highlights — using defaults":
        "Gespeicherte Markierungen konnten nicht gelesen werden – Standardwerte werden verwendet",
    "Could not read stored zoom — using 100%": "Gespeicherter Zoom konnte nicht gelesen werden – 100 % werden verwendet",
    "Ctrl+0 to reset": "Strg+0 zum Zurücksetzen",
    "Data directory:": "Datenverzeichnis:",
    "Dark": "Dunkel",
    "Default (%LOCALAPPDATA%\\SyslogMonitor\\data)": "Standard (%LOCALAPPDATA%\\SyslogMonitor\\data)",
    "Enable TCP reception (unencrypted)": "TCP-Empfang aktivieren (unverschlüsselt)",
    "Enable TLS reception (RFC 5425)": "TLS-Empfang aktivieren (RFC 5425)",
    "Enable UDP reception": "UDP-Empfang aktivieren",
    "Export…": "Exportieren…",
    "Filter value …": "Filterwert …",
    "From (inclusive):": "Von (einschließlich):",
    "From / To": "Von / Bis",
    "From / To…": "Von / Bis…",
    "Go to latest": "Zum neuesten Eintrag",
    "Language:": "Sprache:",
    "Light": "Hell",
    "Listen address (IPv4):": "Abhöradresse (IPv4):",
    "MCP port:": "MCP-Port:",
    "MCP server": "MCP-Server",
    "MCP server for AI assistants (read-only)":
        "MCP-Server für KI-Assistenten (nur lesend)",
    "MCP address:": "MCP-Adresse:",
    "Search": "Suche",
    "Create certificates…": "Zertifikate erstellen…",
    "Create a CA, server certificate and optional client certificate (PEM, CRT, DER, PKCS#12) and enter them here":
        "CA, Serverzertifikat und optional Clientzertifikat (PEM, CRT, DER, PKCS#12) erstellen und hier eintragen",
    "Create TLS certificates": "TLS-Zertifikate erstellen",
    ' days':
        ' Tage',
    'Choose folder':
        'Ordner wählen',
    'Create':
        'Erstellen',
    'Open folder':
        'Ordner öffnen',
    'Recommended – works with practically every device.':
        'Empfohlen – funktioniert mit praktisch jedem Gerät.',
    'Stronger RSA – supported by most devices.':
        'Stärkeres RSA – von den meisten Geräten unterstützt.',
    'Strongest RSA – slower, very old devices may not support it.':
        'Stärkstes RSA – langsamer, sehr alte Geräte unterstützen es evtl. nicht.',
    'Modern and fast – needs a reasonably current device.':
        'Modern und schnell – braucht ein halbwegs aktuelles Gerät.',
    'Modern, stronger elliptic curve – needs a current device.':
        'Moderne, stärkere elliptische Kurve – braucht ein aktuelles Gerät.',
    'Newest type – many syslog devices do not support it yet.':
        'Neueste Art – viele Syslog-Geräte unterstützen sie noch nicht.',
    'Devices can send their logs encrypted (TLS). For this, Syslog Monitor needs a certificate, and the devices need to trust it. This assistant creates everything that is needed – no prior knowledge required.':
        'Geräte können ihre Logs verschlüsselt (TLS) senden. Dafür braucht Syslog Monitor ein Zertifikat, und die Geräte müssen ihm vertrauen. Dieser Assistent erstellt alles Nötige – Vorwissen ist nicht erforderlich.',
    'Only accept devices with their own certificate':
        'Nur Geräte mit eigenem Zertifikat annehmen',
    'Address of this PC:':
        'Adresse dieses PCs:',
    'Address of this PC':
        'Adresse dieses PCs',
    'Enter the names or IP addresses the devices use to reach this computer, separated by commas. The certificate is only valid for these addresses – if a device uses another address, it rejects the connection. The suggestions were detected automatically.':
        'Namen oder IP-Adressen, über die die Geräte diesen Rechner erreichen, durch Kommas getrennt. Das Zertifikat gilt nur für diese Adressen – nutzt ein Gerät eine andere Adresse, lehnt es die Verbindung ab. Die Vorschläge wurden automatisch ermittelt.',
    'Key type:':
        'Schlüsselart:',
    'Key type':
        'Schlüsselart',
    'The key type determines the encryption method. If unsure, keep RSA 2048: it works with practically every device. ECDSA is more modern and faster, Ed25519 is the newest type but not supported by many devices yet.':
        'Die Schlüsselart bestimmt das Verschlüsselungsverfahren. Im Zweifel RSA 2048 lassen: Es funktioniert mit praktisch jedem Gerät. ECDSA ist moderner und schneller, Ed25519 ist am neuesten, wird aber von vielen Geräten noch nicht unterstützt.',
    'Valid for:':
        'Gültig für:',
    'Validity':
        'Gültigkeit',
    'After this time the certificates expire and must be created again. Some devices (for example Apple devices) reject certificates valid for more than 825 days.':
        'Nach dieser Zeit laufen die Zertifikate ab und müssen neu erstellt werden. Manche Geräte (z. B. von Apple) lehnen Zertifikate ab, die länger als 825 Tage gültig sind.',
    'Device certificate':
        'Gerätezertifikat',
    'Optional, for more security: Syslog Monitor then only accepts devices that present a certificate created here (mutual TLS). Each device then needs the device certificate in addition to the CA certificate. Leave it off if unsure.':
        'Optional, für mehr Sicherheit: Syslog Monitor nimmt dann nur Geräte an, die ein hier erstelltes Zertifikat vorweisen (gegenseitiges TLS). Jedes Gerät braucht dann zusätzlich zum CA-Zertifikat das Gerätezertifikat. Im Zweifel ausgeschaltet lassen.',
    'Save in:':
        'Speichern in:',
    'A new certificate authority is created each time, so devices must trust the new CA certificate afterwards. Files with the same names in the folder are replaced.':
        'Es wird jedes Mal eine neue Zertifizierungsstelle (CA) erstellt; Geräte müssen danach dem neuen CA-Zertifikat vertrauen. Gleichnamige Dateien im Ordner werden ersetzt.',
    'For the devices (clients)':
        'Für die Geräte (Clients)',
    'Save CA certificate…':
        'CA-Zertifikat speichern…',
    'CA certificate':
        'CA-Zertifikat',
    'Save CA certificate':
        'CA-Zertifikat speichern',
    "Every device that sends logs needs this file. With it, the device can check that it really talks to this Syslog Monitor. Import it on the device as 'CA certificate', 'trusted certificate' or 'root certificate'. It contains no secret and may be shared freely. Most devices accept .crt or .pem; Windows and some devices prefer .cer/.der.":
        'Jedes Gerät, das Logs sendet, braucht diese Datei. Damit prüft das Gerät, dass es wirklich mit diesem Syslog Monitor spricht. Auf dem Gerät als „CA-Zertifikat“, „vertrauenswürdiges Zertifikat“ oder „Stammzertifikat“ importieren. Sie enthält nichts Geheimes und darf frei weitergegeben werden. Die meisten Geräte akzeptieren .crt oder .pem; Windows und manche Geräte bevorzugen .cer/.der.',
    'Save device certificate…':
        'Gerätezertifikat speichern…',
    'Save device certificate':
        'Gerätezertifikat speichern',
    "Only needed because 'Only accept devices with their own certificate' is enabled. The device proves its identity with it. It contains a private key – keep it secret and only copy it to your devices. A .p12 file contains certificate and key in one file (usual for web interfaces); the .pem file contains both as text (usual for Linux/rsyslog).":
        'Nur nötig, weil „Nur Geräte mit eigenem Zertifikat annehmen“ eingeschaltet ist. Damit weist sich das Gerät aus. Enthält einen privaten Schlüssel – geheim halten und nur auf die eigenen Geräte kopieren. Eine .p12-Datei enthält Zertifikat und Schlüssel in einer Datei (üblich für Weboberflächen); die .pem-Datei enthält beides als Text (üblich für Linux/rsyslog).',
    'For Syslog Monitor (server)':
        'Für Syslog Monitor (Server)',
    'Already entered in the settings – nothing else to do.':
        'Bereits in den Einstellungen eingetragen – nichts weiter zu tun.',
    'Save server certificate…':
        'Serverzertifikat speichern…',
    'Server certificate':
        'Serverzertifikat',
    'Save server certificate':
        'Serverzertifikat speichern',
    'Syslog Monitor uses this certificate to identify itself to the devices. It is only needed if you want to run another syslog server with it. It contains a private key – keep it secret.':
        'Mit diesem Zertifikat weist sich Syslog Monitor gegenüber den Geräten aus. Es wird nur gebraucht, wenn du damit einen anderen Syslog-Server betreiben willst. Enthält einen privaten Schlüssel – geheim halten.',
    'Enter at least one address and a folder.':
        'Mindestens eine Adresse und einen Ordner angeben.',
    'The certificates were created. Now give the devices the files they need:':
        'Die Zertifikate wurden erstellt. Jetzt den Geräten die benötigten Dateien geben:',
    'Done':
        'Fertig',
    'Certificate and key in one file':
        'Zertifikat und Schlüssel in einer Datei',
    'Certificate and key as text':
        'Zertifikat und Schlüssel als Text',
    'Certificate only':
        'Nur Zertifikat',
    'Key only':
        'Nur Schlüssel',
    'Certificate chain and key as text':
        'Zertifikatskette und Schlüssel als Text',
    'Certificate chain only':
        'Nur Zertifikatskette',
    'Save device files…':
        'Gerätedateien speichern…',
    'Save device files':
        'Gerätedateien speichern',
    'Device files':
        'Gerätedateien',
    'Saves all files a device may need into one folder. The CA certificate contains no secret; the device key is secret – only copy it to your own devices. Which file goes into which field on the device is shown in the table below.':
        'Speichert alle Dateien, die ein Gerät brauchen kann, in einen Ordner. Das CA-Zertifikat enthält nichts Geheimes; der Geräteschlüssel ist geheim – nur auf die eigenen Geräte kopieren. Welche Datei in welches Feld auf dem Gerät gehört, zeigt die Tabelle darunter.',
    'CA certificate, CA crt, trusted / root certificate':
        'CA-Zertifikat, CA crt, vertrauenswürdiges / Stammzertifikat',
    'Certificate, client / device certificate (.crt)':
        'Zertifikat, Client- / Gerätezertifikat (.crt)',
    'Private key, key (.pem / .key)':
        'Privater Schlüssel, Key (.pem / .key)',
    'Only one file (PKCS#12, .p12 / .pfx)':
        'Nur eine Datei (PKCS#12, .p12 / .pfx)',
    'Certificate and key':
        'Zertifikat und Schlüssel',
    'not needed – the device only checks the server':
        'nicht nötig – das Gerät prüft nur den Server',
    'The device asks for … → use:':
        'Das Gerät fragt nach … → nimm:',
    'The file extension does not matter: .pem, .crt and .key are all text files in PEM format.':
        'Die Dateiendung ist egal: .pem, .crt und .key sind alles Textdateien im PEM-Format.',
    'Only for this check: creates a temporary CA (valid 7 days) and deliberately broken server certificates to test whether the device rejects them. Only the CA is imported on the device. For real TLS reception use Settings → TLS → Create certificates… instead.':
        'Nur für diese Prüfung: erstellt eine temporäre CA (7 Tage gültig) und absichtlich fehlerhafte Serverzertifikate, um zu testen, ob das Gerät sie ablehnt. Auf dem Gerät wird nur die CA importiert. Für den echten TLS-Empfang stattdessen Einstellungen → TLS → Zertifikate erstellen… verwenden.',
    "(none)": "(leer)",
    "Quick filter by sender IP address": "Schnellfilter nach Absender-IP-Adresse",
    "Quick filter by host name from the message": "Schnellfilter nach Hostname aus der Meldung",
    "Quick filter by application (tag) from the message": "Schnellfilter nach Anwendung (Tag) aus der Meldung",
    "Check one or more values; nothing checked shows all.": "Einen oder mehrere Werte anhaken; ohne Haken wird alles angezeigt.",
    "All (no restriction)": "Alle (keine Einschränkung)",
    "Loading…": "Wird geladen…",
    "No values": "Keine Werte",
    "{name}: {count} selected": "{name}: {count} ausgewählt",
    "Only this sender": "Nur dieser Absender",
    "Only this host": "Nur dieser Host",
    "Only this application": "Nur diese Anwendung",
    "Filter": "Filter",
    "Highlights": "Highlights",
    "Jumps between matching messages; nothing is hidden or colored.":
        "Springt zwischen passenden Nachrichten; nichts wird ausgeblendet oder eingefärbt.",
    "Hides every message that does not match; counts and minimap follow the filter.":
        "Blendet alle nicht passenden Nachrichten aus; Zähler und Minikarte folgen dem Filter.",
    "Colors matching messages; all messages stay visible.":
        "Färbt passende Nachrichten ein; alle Nachrichten bleiben sichtbar.",
    "Listening on {address} – reachable from the network.":
        "Lauscht auf {address} – über das Netzwerk erreichbar.",
    "Only accessible locally (127.0.0.1), read-only, and unauthenticated: other local programs can also retrieve messages.":
        "Nur lokal (127.0.0.1), nur lesend und ohne Authentifizierung zugänglich: Andere lokale Programme können ebenfalls Nachrichten abrufen.",
    "Listening on {address}: read-only and unauthenticated – every computer that can reach this port can retrieve messages. Other computers use this computer's IP address instead of 127.0.0.1 in the URL.":
        "Lauscht auf {address}: nur lesend und ohne Authentifizierung – jeder Rechner, der diesen Port erreicht, kann Nachrichten abrufen. Andere Rechner verwenden in der URL die IP-Adresse dieses Rechners statt 127.0.0.1.",
    "127.0.0.1 = local only; 0.0.0.0 = all network interfaces.\nOther addresses make the stored messages readable from the network without authentication.":
        "127.0.0.1 = nur lokal; 0.0.0.0 = alle Netzwerkschnittstellen.\nAndere Adressen machen die gespeicherten Nachrichten ohne Authentifizierung über das Netzwerk lesbar.",
    "MCP server for AI assistants (local only, read-only) is disabled (Settings).":
        "MCP-Server für KI-Assistenten ist deaktiviert (Einstellungen).",
    "Message contains …": "Nachricht enthält …",
    "No matches": "Keine Treffer",
    "OK": "OK",
    "PEM certificate (chain)": "PEM-Zertifikat (Kette)",
    "PEM files (*.pem *.crt *.cer *.key);;All files (*)":
        "PEM-Dateien (*.pem *.crt *.cer *.key);;Alle Dateien (*)",
    "Optional: key is in the certificate file": "Optional: Schlüssel befindet sich in der Zertifikatsdatei",
    "Optional: no client certificate required": "Optional: kein Clientzertifikat erforderlich",
    "Quit": "Beenden",
    "Receiving and storage continue in the background. Quit from the tray menu.":
        "Empfang und Speicherung laufen im Hintergrund weiter. Über das Infobereich-Menü beenden.",
    "Reset filters": "Filter zurücksetzen",
    "Settings": "Einstellungen",
    "Start receiving automatically when the application starts":
        "Empfang beim Anwendungsstart automatisch starten",
    "Storage budget:": "Speicherlimit:",
    "Archive budget:": "Archivlimit:",
    "Off – delete old messages": "Aus – alte Nachrichten löschen",
    "Maximum size of the live database that is shown and searched directly":
        "Maximale Größe der Live-Datenbank, die direkt angezeigt und durchsucht wird",
    "Messages beyond the retention period or storage budget are compressed (xz, about 35x smaller) into archive files instead of being deleted.\nThe oldest archive file is deleted when this budget is exceeded. 0 = off.":
        "Nachrichten jenseits von Aufbewahrungsdauer oder Speicherlimit werden komprimiert (xz, etwa 35-mal kleiner) in Archivdateien verschoben statt gelöscht.\nBei Überschreitung dieses Limits wird die älteste Archivdatei gelöscht. 0 = aus.",
    "Click for an explanation": "Für eine Erklärung klicken",
    "More information": "Weitere Informationen",
    "More about storage and the archive…": "Mehr zu Speicherung und Archiv…",
    "How long messages stay in the <b>live data</b> (shown in Logs). Older messages are moved to the archive, or deleted if the archive is off.":
        "Wie lange Nachrichten in den <b>Live-Daten</b> (Ansicht Logs) bleiben. Ältere Nachrichten werden ins Archiv verschoben oder gelöscht, wenn das Archiv aus ist.",
    "Maximum size of the <b>live data</b>: the database that Logs shows, searches and filters directly.":
        "Maximale Größe der <b>Live-Daten</b>: der Datenbank, die Logs direkt anzeigt, durchsucht und filtert.",
    "When it is full, the oldest messages are moved to the archive (or deleted if the archive is off), even before the retention period ends.":
        "Ist sie voll, werden die ältesten Nachrichten ins Archiv verschoben (oder gelöscht, wenn das Archiv aus ist) – auch vor Ablauf der Aufbewahrungsdauer.",
    "The <b>archive</b> keeps older messages compressed (xz, about 35x smaller) instead of deleting them.":
        "Das <b>Archiv</b> bewahrt ältere Nachrichten komprimiert auf (xz, etwa 35-mal kleiner), statt sie zu löschen.",
    "To view them, choose an archive in the <b>Live data</b> selector next to the time range in Logs. Reception continues meanwhile.":
        "Zum Ansehen in Logs neben dem Zeitraum in der Auswahl <b>Live-Daten</b> ein Archiv wählen. Der Empfang läuft dabei weiter.",
    "When this budget is exceeded, the oldest archive file is deleted. 0 = off: old messages are deleted directly.":
        "Wird dieses Limit überschritten, wird die älteste Archivdatei gelöscht. 0 = aus: Alte Nachrichten werden direkt gelöscht.",
    "How logs are stored": "So werden Logs gespeichert",
    "<b>Live data</b>: recent messages in a local database. Logs shows, searches and filters them directly.":
        "<b>Live-Daten</b>: aktuelle Nachrichten in einer lokalen Datenbank. Logs zeigt, durchsucht und filtert sie direkt.",
    "<b>Archive</b>: messages older than the retention period, or the oldest ones when the live data reaches its storage budget, are compressed (xz, about 35x smaller) into archive files instead of being deleted.":
        "<b>Archiv</b>: Nachrichten, die älter als die Aufbewahrungsdauer sind – oder die ältesten, wenn die Live-Daten ihr Speicherlimit erreichen –, werden komprimiert (xz, etwa 35-mal kleiner) in Archivdateien verschoben statt gelöscht.",
    "To view archived messages, choose an archive in the <b>Live data</b> selector next to the time range in Logs. It is loaded temporarily and can be searched and filtered like live data; reception continues meanwhile.":
        "Zum Ansehen archivierter Nachrichten in Logs neben dem Zeitraum in der Auswahl <b>Live-Daten</b> ein Archiv wählen. Es wird vorübergehend geladen und lässt sich wie Live-Daten durchsuchen und filtern; der Empfang läuft dabei weiter.",
    "When the archive reaches its budget, its oldest file is deleted. If the archive is off, old messages are deleted directly. Change these limits in Settings.":
        "Erreicht das Archiv sein Limit, wird seine älteste Datei gelöscht. Ist das Archiv aus, werden alte Nachrichten direkt gelöscht. Die Limits lassen sich in den Einstellungen ändern.",
    "<b>Clear view</b> only hides older messages; nothing is deleted.":
        "<b>Ansicht leeren</b> blendet ältere Nachrichten nur aus; es wird nichts gelöscht.",
    "Program": "Programm",
    "How to use this program": "So benutzt man das Programm",
    "Receiving messages": "Nachrichten empfangen",
    "The Logs page": "Die Seite Logs",
    "Search, filters and highlights": "Suche, Filter und Markierungen",
    "Timeline": "Zeitstrahl",
    "Inspector": "Inspektor",
    "Analysis, import and export": "Analyse, Import und Export",
    "Privacy, MCP and updates": "Datenschutz, MCP und Updates",
    "The left sidebar switches pages. Logs is the everyday view. Analysis, Import, Export and Client validation keep their state while you switch. Settings, About and Quit are at the bottom.":
        "Die linke Seitenleiste wechselt die Seiten. Logs ist die Alltagsansicht. Analyse, Import, Export und Clientprüfung behalten ihren Zustand beim Wechsel. Einstellungen, Über und Beenden stehen unten.",
    "Hover a collapsed sidebar icon for its label. Closing the window minimizes to the tray and keeps receiving. Quit opens a small popup: minimize, or stop receiving and exit.":
        "Bei eingeklappter Seitenleiste zeigt ein Zeiger den Namen. Das Fenster schließen minimiert in den Infobereich und der Empfang läuft weiter. Beenden öffnet ein kleines Popup: minimieren, oder Empfang stoppen und beenden.",
    "Nothing in the log view deletes messages. Filters, search, the time range and Clear view only change what is shown. Limits in Settings decide when old messages are archived or deleted.":
        "In der Logansicht wird nichts gelöscht. Filter, Suche, Zeitraum und Ansicht leeren ändern nur, was sichtbar ist. Die Limits in den Einstellungen entscheiden, wann alte Nachrichten archiviert oder gelöscht werden.",
    "Devices send syslog to this PC. UDP port 514 is on by default. TCP and TLS can be enabled in Settings. The status bar shows the address that is actually listening.":
        "Geräte senden Syslog an diesen PC. UDP-Port 514 ist standardmäßig an. TCP und TLS lassen sich in den Einstellungen einschalten. Die Statusleiste zeigt die Adresse, die tatsächlich lauscht.",
    "Receive in the sidebar starts or stops reception. Saved messages stay available either way. Start receiving automatically is optional in Settings.":
        "Empfang in der Seitenleiste startet oder stoppt den Empfang. Gespeicherte Nachrichten bleiben in beiden Fällen verfügbar. Automatischer Start steht optional in den Einstellungen.",
    "Closing the window does not stop reception. The program stays in the system tray. Use Quit to stop receiving and exit.":
        "Das Fenster schließen stoppt den Empfang nicht. Das Programm bleibt im Infobereich. Beenden stoppt den Empfang und schließt das Programm.",
    "UDP and plain TCP are unencrypted and unauthenticated. Use a trusted network, or TLS. Messages are ordered by the time they arrived here, not by the device clock. UDP can lose messages.":
        "UDP und unverschlüsseltes TCP sind nicht verschlüsselt und nicht authentifiziert. Nur in vertrauenswürdigen Netzen verwenden, oder TLS. Nachrichten sind nach der Ankunftszeit hier sortiert, nicht nach der Geräteuhr. UDP kann Nachrichten verlieren.",
    "If nothing arrives, click the Firewall indicator. Ports below 1024, such as 514, and adding firewall rules may need administrator rights. The executable is unsigned; SmartScreen may warn.":
        "Kommt nichts an, den Firewall-Hinweis anklicken. Ports unter 1024, zum Beispiel 514, und das Anlegen von Firewallregeln können Administratorrechte brauchen. Die Programmdatei ist unsigniert; SmartScreen kann warnen.",
    "The table lists received messages. Select a row to open the inspector. Right-click the header to show or hide columns. Ctrl+C copies the selection, Ctrl+A selects the loaded rows.":
        "Die Tabelle listet empfangene Nachrichten. Eine Zeile wählen öffnet den Inspektor. Rechtsklick auf die Kopfzeile blendet Spalten ein oder aus. Strg+C kopiert die Auswahl, Strg+A markiert die geladenen Zeilen.",
    "Autoscroll follows the newest messages. Scrolling into history turns autoscroll off; reception continues. A bar at the newest end offers Show newest (F5, once) and Enable autoscroll. Newest-at-top is the default; the table header settings can put the newest row at the bottom.":
        "Autoscroll folgt den neuesten Nachrichten. In die Historie scrollen schaltet Autoscroll aus; der Empfang läuft weiter. Eine Leiste am neuesten Ende bietet Neueste anzeigen (F5, einmalig) und Autoscroll einschalten. Standard ist Neueste oben; in den Einstellungen der Tabellenkopfzeile können die neuesten Zeilen unten stehen.",
    "Time range limits the table to a recent period or to From/To. Older messages stay stored.":
        "Der Zeitraum begrenzt die Tabelle auf einen jüngeren Abschnitt oder auf Von/Bis. Ältere Nachrichten bleiben gespeichert.",
    "Clear view (Ctrl+L) shows only messages received from now on. Nothing is deleted.":
        "Ansicht leeren (Strg+L) zeigt nur Nachrichten ab jetzt. Es wird nichts gelöscht.",
    "Live data, next to the time range, switches to an archive of older messages. The archive is loaded temporarily and can be filtered like live data. New messages are still stored in live data.":
        "Live-Daten, neben dem Zeitraum, wechselt zu einem Archiv älterer Nachrichten. Das Archiv wird vorübergehend geladen und lässt sich wie Live-Daten filtern. Neue Nachrichten werden weiter in den Live-Daten gespeichert.",
    "Search keeps the messages around each match, so context stays visible. Ctrl+F focuses search. Enter or F3 jumps to the next older match; Shift+F3 jumps to a newer one.":
        "Die Suche lässt die Nachrichten um jeden Treffer herum stehen, damit der Zusammenhang sichtbar bleibt. Strg+F setzt den Fokus auf die Suche. Eingabe oder F3 springt zum nächsten älteren Treffer; Umschalt+F3 zu einem neueren.",
    "Search, filter rules and highlights use the same toggles as VS Code: Aa matches case, ab matches a whole word, and .* treats the text as a regular expression. Alt+C, Alt+W and Alt+R toggle them in the focused field.":
        "Suche, Filterregeln und Markierungen haben dieselben Schalter wie VS Code: Aa unterscheidet Groß/Klein, ab trifft nur ganze Wörter, und .* behandelt den Text als regulären Ausdruck. Alt+C, Alt+W und Alt+R schalten das im fokussierten Feld um.",
    "Filters narrow by severity, facility, sender, application or text. Reset filters shows everything in the current time range again. Active filters do not remove stored messages.":
        "Filter grenzen nach Schweregrad, Facility, Sender, Anwendung oder Text ein. Filter zurücksetzen zeigt wieder alles im aktuellen Zeitraum. Aktive Filter löschen keine gespeicherten Nachrichten.",
    "Highlights color important text and can raise a desktop notification. Edit them from the highlight tool on the Logs page.":
        "Markierungen färben wichtigen Text und können eine Desktop-Benachrichtigung auslösen. Bearbeiten lassen sie sich über das Markierungswerkzeug auf der Seite Logs.",
    "The bar above the table shows when messages arrived and how severe they were. Click to jump to that time. Drag to zoom into a period; reset zoom returns to the full range.":
        "Die Leiste über der Tabelle zeigt, wann Nachrichten ankamen und wie schwer sie waren. Ein Klick springt zu dieser Zeit. Ziehen zoomt in einen Abschnitt; Zoom zurücksetzen zeigt wieder den ganzen Bereich.",
    "The timeline follows the current filters and time range. It does not change what is stored.":
        "Der Zeitstrahl folgt den aktuellen Filtern und dem Zeitraum. Er ändert nicht, was gespeichert ist.",
    "The inspector shows the selected message: severity, facility, sender, application, packet size, structured data and the full text. Raw data is the original packet.":
        "Der Inspektor zeigt die gewählte Nachricht: Schweregrad, Facility, Sender, Anwendung, Paketgröße, strukturierte Daten und den vollständigen Text. Rohdaten sind das ursprüngliche Paket.",
    "Statistics count how often that message occurred for the same sender and application, inside the active filters and time range. Identical text matches exactly. Pattern (regex) ignores numeric values and shows an editable regex. Similar (80 %) also counts messages whose words match at least 80 %.":
        "Die Statistik zählt, wie oft diese Nachricht beim selben Sender und derselben Anwendung vorkam, innerhalb der aktiven Filter und des Zeitraums. Identischer Text trifft exakt. Muster (Regex) ignoriert Zahlen und zeigt einen bearbeitbaren Ausdruck. Ähnlich (80 %) zählt zusätzlich Nachrichten, deren Wörter zu mindestens 80 % übereinstimmen.",
    "The layout icon beside Search hides the inspector or places it below or to the right. Drag the divider to resize it.":
        "Das Layout-Symbol neben der Suche blendet den Inspektor aus oder setzt ihn unter oder rechts neben die Tabelle. Die Trennlinie lässt sich ziehen.",
    "Analysis lists how often each message occurred in the current filters and time range: as exact text, with numbers ignored, or grouped by similar text (80 % by default).":
        "Analyse listet, wie oft jede Nachricht in den aktuellen Filtern und im Zeitraum vorkam: als exakter Text, ohne Zahlen, oder nach ähnlichem Text gruppiert (standardmäßig 80 %).",
    "Export writes CSV or JSONL, including one device's messages since its last reboot. The boot marker in Settings is the text used to detect that reboot.":
        "Export schreibt CSV oder JSONL, auch die Nachrichten eines Geräts seit dem letzten Neustart. Die Startmarkierung in den Einstellungen ist der Text, an dem dieser Neustart erkannt wird.",
    "Import reads exported CSV or JSONL, tab-separated device logs, or plain syslog text. Imported messages become part of the local database and follow the same retention rules.":
        "Import liest exportiertes CSV oder JSONL, tabulatorgetrennte Gerätelogs oder einfachen Syslog-Text. Importierte Nachrichten werden Teil der lokalen Datenbank und folgen denselben Aufbewahrungsregeln.",
    "Client validation runs guided UDP, TCP and TLS checks on a separate test port. It can optionally trigger Linux log messages over SSH. Export the results if you need them. This is a helper, not an official certification.":
        "Die Clientprüfung führt geführte UDP-, TCP- und TLS-Tests auf einem eigenen Testport aus. Optional kann sie Linux-Logmeldungen per SSH auslösen. Die Ergebnisse lassen sich exportieren. Das ist eine Hilfe, keine offizielle Zertifizierung.",
    "Live data is the local database Logs shows, searches and filters directly. The status bar shows its size as DB used / limit.":
        "Live-Daten sind die lokale Datenbank, die Logs direkt anzeigt, durchsucht und filtert. Die Statusleiste zeigt ihre Größe als DB belegt / Limit.",
    "Retention is how long messages stay in live data. The storage budget is the maximum size of that database. Whichever limit is reached first, the oldest messages leave live data.":
        "Die Aufbewahrungsdauer legt fest, wie lange Nachrichten in den Live-Daten bleiben. Das Speicherlimit ist die maximale Größe dieser Datenbank. Welches Limit zuerst erreicht wird: die ältesten Nachrichten verlassen die Live-Daten.",
    "The archive keeps those messages compressed (xz, about 35 times smaller) instead of deleting them. The status bar shows Archive used / limit. Choose an archive in the Live data selector next to the time range. Reception continues while an archive is shown.":
        "Das Archiv behält diese Nachrichten komprimiert (xz, etwa 35-mal kleiner), statt sie zu löschen. Die Statusleiste zeigt Archiv belegt / Limit. Ein Archiv wählt man in der Auswahl Live-Daten neben dem Zeitraum. Während ein Archiv angezeigt wird, läuft der Empfang weiter.",
    "When the archive is full, its oldest file is deleted. The status bar marks that with an hourglass. Set the archive budget to 0 to turn the archive off; old messages are then deleted directly.":
        "Ist das Archiv voll, wird seine älteste Datei gelöscht. Die Statusleiste markiert das mit einer Sanduhr. Archivlimit 0 schaltet das Archiv aus; alte Nachrichten werden dann direkt gelöscht.",
    "Clear view only hides older messages. It does not delete them and does not change these limits.":
        "Ansicht leeren blendet ältere Nachrichten nur aus. Sie werden nicht gelöscht, und die Limits ändern sich nicht.",
    "Logs and settings are stored locally under %LOCALAPPDATA%\\SyslogMonitor, unless you set another data directory. A new data directory is used after a restart. Upgrading keeps your data. The database is not encrypted.":
        "Logs und Einstellungen liegen lokal unter %LOCALAPPDATA%\\SyslogMonitor, sofern kein anderes Datenverzeichnis gesetzt ist. Ein neues Datenverzeichnis gilt nach einem Neustart. Ein Update behält die Daten. Die Datenbank ist nicht verschlüsselt.",
    "The MCP indicator is a read-only helper for AI assistants on this PC. Click it to copy the connection settings, or turn the server off in Settings. There is no password: other programs on this PC can read stored messages. Your AI tool may send queried text to an external provider.":
        "Die MCP-Anzeige ist eine nur lesende Hilfe für KI-Assistenten auf diesem PC. Ein Klick kopiert die Verbindung, in den Einstellungen lässt sich der Server ausschalten. Es gibt kein Passwort: andere Programme auf diesem PC können gespeicherte Nachrichten lesen. Das KI-Werkzeug kann abgefragten Text an einen externen Anbieter senden.",
    "A non-local MCP address makes those messages readable from the network. Leave it on 127.0.0.1 unless you intend that.":
        "Eine nicht lokale MCP-Adresse macht diese Nachrichten aus dem Netzwerk lesbar. 127.0.0.1 stehen lassen, wenn das nicht gewollt ist.",
    "Update check runs once at startup. A newer stable version appears as a status-bar link to the GitHub release. Nothing is downloaded or installed automatically.":
        "Die Update-Prüfung läuft einmal beim Start. Eine neuere stabile Version erscheint als Link in der Statusleiste zur GitHub-Veröffentlichung. Es wird nichts automatisch heruntergeladen oder installiert.",
    "Language, light or dark appearance, and zoom (Ctrl+plus, Ctrl+minus, Ctrl+0) are in Settings or the shortcuts. A language change applies after restart.":
        "Sprache, helles oder dunkles Erscheinungsbild und Zoom (Strg+Plus, Strg+Minus, Strg+0) stehen in den Einstellungen oder bei den Tastenkürzeln. Eine Sprachänderung gilt nach einem Neustart.",
    "<b>Live data (DB)</b> {used} of {limit}: the database Logs shows, searches and filters directly.":
        "<b>Live-Daten (DB)</b> {used} von {limit}: die Datenbank, die Logs direkt anzeigt, durchsucht und filtert.",
    "<b>Archive</b> {used} of {limit}: older messages, compressed. Choose one in the <b>Live data</b> selector next to the time range. Reception continues meanwhile.":
        "<b>Archiv</b> {used} von {limit}: ältere Nachrichten, komprimiert. In der Auswahl <b>Live-Daten</b> neben dem Zeitraum eines wählen. Der Empfang läuft dabei weiter.",
    "<b>Archive</b> is off ({used}). Messages past the retention period or storage budget are deleted instead of kept.":
        "<b>Archiv</b> ist aus ({used}). Nachrichten jenseits von Aufbewahrungsdauer oder Speicherlimit werden gelöscht statt behalten.",
    "The live database is over its storage budget. The oldest messages are being archived or deleted.":
        "Die Live-Datenbank überschreitet ihr Speicherlimit. Die ältesten Nachrichten werden archiviert oder gelöscht.",
    "The archive is almost full. Archived messages up to {time} will be deleted soon.":
        "Das Archiv ist fast voll. Archivierte Nachrichten bis {time} werden bald gelöscht.",
    "Open storage budget in Settings": "Speicherlimit in den Einstellungen öffnen",
    "Open archive budget in Settings": "Archivlimit in den Einstellungen öffnen",
    "All explanations": "Alle Erklärungen",
    "Archive": "Archiv",
    "The archive is almost full. Archived messages up to {time} will be deleted soon.\nIncrease the archive budget in Settings or export them to keep them.":
        "Das Archiv ist fast voll. Archivierte Nachrichten bis {time} werden bald gelöscht.\nZum Behalten das Archivlimit in den Einstellungen erhöhen oder die Nachrichten exportieren.",
    "off": "aus",
    "Live data": "Live-Daten",
    "Archive {start} – {end}": "Archiv {start} – {end}",
    "Loading {label}…": "Lade {label}…",
    "Could not load archive: {message}": "Archiv konnte nicht geladen werden: {message}",
    "Show live data or an archive of older messages.\nMessages are still received and stored while an archive is shown.":
        "Live-Daten oder ein Archiv älterer Nachrichten anzeigen.\nWährend ein Archiv angezeigt wird, werden Nachrichten weiterhin empfangen und gespeichert.",
    "Showing an archive. New messages are still received and stored in the live data.":
        "Ein Archiv wird angezeigt. Neue Nachrichten werden weiterhin empfangen und in den Live-Daten gespeichert.",
    "System": "System",
    "TCP port:": "TCP-Port:",
    "TCP port, URL: http://<address>:<port>/mcp":
        "TCP-Port, URL: http://<Adresse>:<Port>/mcp",
    "The MCP server is running: {url}": "Der MCP-Server läuft: {url}",
    "The MCP server is not running: {error}": "Der MCP-Server läuft nicht: {error}",
    "The MCP server is disabled (Settings).": "Der MCP-Server ist deaktiviert (Einstellungen).",
    "TLS certificate:": "TLS-Zertifikat:",
    "TLS port:": "TLS-Port:",
    "TLS private key:": "TLS-Privatschlüssel:",
    "To (includes this second):": "Bis (einschließlich dieser Sekunde):",
    "UDP port:": "UDP-Port:",
    "Unknown": "Unbekannt",
    "Version {version}": "Version {version}",
    "days": "Tage",
    "does not contain": "enthält nicht",
    "does not equal": "ist nicht gleich",
    "equals": "ist gleich",
    "contains": "enthält",
    "Wide": "Breit",
    "Oldest messages are archived (or deleted if the archive is off) when either the retention period or storage budget is exceeded, whichever comes first.":
        "Ältere Nachrichten werden archiviert (bzw. gelöscht, wenn das Archiv aus ist), sobald Aufbewahrungsdauer oder Speicherlimit überschritten sind – je nachdem, was zuerst eintritt.",
    "Port < 1024 (e.g. 514) and the Windows Firewall may require elevated permission.":
        "Ports unter 1024 (z. B. 514) und die Windows-Firewall können erhöhte Rechte erfordern.",
    "Oldest messages are archived (or deleted if the archive is off) when either the retention period or storage budget is exceeded, whichever comes first.\nPort < 1024 (e.g. 514) and the Windows Firewall may require elevated permission.\nUDP and TCP are unencrypted and unauthenticated; use trusted networks or TLS.\nA changed data directory takes effect after restarting the application.":
        "Ältere Nachrichten werden archiviert (bzw. gelöscht, wenn das Archiv aus ist), sobald Aufbewahrungsdauer oder Speicherlimit überschritten sind – je nachdem, was zuerst eintritt.\nPorts unter 1024 (z. B. 514) und die Windows-Firewall können erhöhte Rechte erfordern.\nUDP und TCP sind unverschlüsselt und unauthentifiziert; nur in vertrauenswürdigen Netzwerken oder mit TLS verwenden.\nEin geändertes Datenverzeichnis wird nach einem Neustart verwendet.",
    "Local access requires no authentication. Other programs on this computer can also read stored messages.":
        "Der lokale Zugriff benötigt keine Authentifizierung. Auch andere Programme auf diesem Computer können gespeicherte Nachrichten lesen.",
    "If set, devices must present a client certificate signed by this CA":
        "Falls gesetzt, müssen Geräte ein von dieser CA signiertes Clientzertifikat vorlegen",
    "Unencrypted PEM private key": "Unverschlüsselter privater PEM-Schlüssel",
    "Text marker(s) used to detect a device reboot (separate multiple markers with ;),\ne.g. for the AI query “messages since the last reboot”":
        "Textmarkierung(en) zur Erkennung eines Geräte-Neustarts (mehrere Markierungen mit ; trennen),\nz. B. für die KI-Abfrage „Nachrichten seit dem letzten Neustart“",
    "Retention:": "Aufbewahrungsdauer:",
    "UDP and TCP are unencrypted and unauthenticated; use trusted networks or TLS.":
        "UDP und TCP sind unverschlüsselt und unauthentifiziert; nur in vertrauenswürdigen Netzwerken oder mit TLS verwenden.",
    "The export period replaces the main window's time range and zoom.\nSearch navigation and highlights do not restrict the export.":
        "Der Exportzeitraum ersetzt den Zeitraum und Zoom des Hauptfensters.\nTreffernavigation und Markierungen schränken den Export nicht ein.",
    "Apply current severity, facility and filter rules": "Aktuelle Schweregrade, Facility und Filterregeln anwenden",
    "Since last reboot (per sender)": "Seit letztem Neustart (je Absender)",
    "Last 24 hours": "Letzte 24 Stunden",
    "CSV (Excel / spreadsheets)": "CSV (Excel / Tabellen)",
    "JSONL (lossless, one JSON object per line)": "JSONL (verlustfrei, ein JSON-Objekt je Zeile)",
    "Period:": "Zeitraum:",
    "Format:": "Format:",
    "Export messages": "Nachrichten exportieren",
    "Export": "Exportieren",
    "raw_base64 (original packet)": "raw_base64 (Originalpaket)",
    "Include the original packet bytes encoded as Base64. Off by default.":
        "Originale Paketbytes als Base64 einschließen. Standardmäßig deaktiviert.",
    "Exporting…": "Export läuft…",
    "Export failed: {message}": "Export fehlgeschlagen: {message}",
    "Export cancelled. The destination was not changed.": "Export abgebrochen. Das Ziel wurde nicht verändert.",
    "Cancelling export…": "Export wird abgebrochen…",
    "Search:": "Suche:",
    "Find matches while keeping context…": "Treffer mit Kontext suchen…",
    "Previous (newer) match – Shift+F3": "Vorheriger (neuerer) Treffer – Umschalt+F3",
    "Next (older) match – Enter/F3": "Nächster (älterer) Treffer – Eingabe/F3",
    "Time range:": "Zeitraum:",
    "Any rule (OR)": "Beliebige Regel (ODER)",
    "Text (all fields)": "Text (alle Felder)",
    "Sender/IP or host": "Absender/IP oder Host",
    "Application": "Anwendung",
    "+ Filter rule": "+ Filterregel",
    "+ Highlight": "+ Markierung",
    "Always AND": "Immer UND",
    "This rule must always match, even when rules are combined with OR.":
        "Diese Regel muss immer zutreffen, auch wenn Regeln mit ODER verknüpft sind.",
    "Edit filter rule": "Filterregel bearbeiten",
    "Editing": "In Bearbeitung",
    "Close editor": "Bearbeitung schließen",
    "1 other rule hidden": "1 weitere Regel ausgeblendet",
    "{count} other rules hidden": "{count} weitere Regeln ausgeblendet",
    "Remove filter rule": "Filterregel entfernen",
    "Edit highlight rule": "Markierungsregel bearbeiten",
    "Select and edit this highlight": "Diese Markierung auswählen und bearbeiten",
    "Remove highlight rule": "Markierungsregel entfernen",
    "Hide filter options": "Filteroptionen ausblenden",
    "Find previous (newer) match for the selected highlight": "Vorherigen (neueren) Treffer der ausgewählten Markierung suchen",
    "Find next (older) match for the selected highlight": "Nächsten (älteren) Treffer der ausgewählten Markierung suchen",
    "Select this highlight for match navigation": "Diese Markierung für die Treffernavigation auswählen",
    "Text in the message; by default literal and case-insensitive (ASCII).\nOptionally separate multiple strings with ; (use | in regular expressions).\nEmpty rules are inactive.\nWhen several rules match, the highest active rule takes precedence.":
        "Text in der Nachricht; standardmäßig wörtlich und ohne Beachtung der Groß-/Kleinschreibung (ASCII).\nMehrere Zeichenfolgen optional mit ; trennen (in regulären Ausdrücken | verwenden).\nLeere Regeln sind inaktiv.\nWenn mehrere Regeln zutreffen, hat die höchste aktive Regel Vorrang.",
    "Match Case": "Groß-/Kleinschreibung beachten",
    "Match Whole Word": "Nur ganzes Wort suchen",
    "Use Regular Expression": "Regulären Ausdruck verwenden",
    "Word search is case-insensitive and ignores these options.":
        "Die Wortsuche beachtet keine Groß-/Kleinschreibung und ignoriert diese Optionen.",
    "invalid regex": "ungültige Regex",
    "Invalid regex": "Ungültige Regex",
    "Choose highlight color": "Markierungsfarbe auswählen",
    "Move up (higher priority)": "Nach oben (höhere Priorität)",
    "Move down (lower priority)": "Nach unten (niedrigere Priorität)",
    "Message": "Nachricht",
    "Host": "Host",
    "Facility": "Facility",
    "Severity": "Schweregrad",
    "Sender": "Absender",
    "Time": "Zeit",
    "Debug": "Debug",
    "Notice": "Hinweis",
    "Warning": "Warnung",
    "Error": "Fehler",
    "Info": "Info",
    "All": "Alle",
    "Reset zoom": "Zoom zurücksetzen",
    "Interface zoom is {percent}. Click or press Ctrl+0 to reset.":
        "Oberflächenzoom ist {percent}. Klicken oder Strg+0 setzt ihn zurück.",
    "Interface zoom {percent}": "Oberflächenzoom {percent}",
    "Live: automatically show the newest messages.\nOff: pause the view; receiving and storage continue.":
        "Live: Neueste Nachrichten automatisch anzeigen.\nAus: Ansicht anhalten; Empfang und Speicherung laufen weiter.",
    "Start/stop the enabled UDP, TCP and TLS listeners": "Aktivierte UDP-, TCP- und TLS-Empfänger starten/stoppen",
    "Optional start time (inclusive). Unchecked: from the oldest message.":
        "Optionale Startzeit (einschließlich). Nicht markiert: ab der ältesten Nachricht.",
    "Optional end time (includes the displayed second).\nUnchecked: until now; new messages appear live.":
        "Optionale Endzeit (einschließlich der angezeigten Sekunde).\nNicht markiert: bis jetzt; neue Nachrichten erscheinen live.",
    "Show only messages from now on (Ctrl+L) by setting “From” to the current time.\nNothing is deleted. Choose another range or uncheck “From” to show older messages again.":
        "Nur Nachrichten ab jetzt anzeigen (Strg+L), indem „Von“ auf die aktuelle Zeit gesetzt wird.\nEs werden keine Daten gelöscht. Anderen Zeitraum wählen oder „Von“ abwählen, um ältere Nachrichten wieder anzuzeigen.",
    "Quit the application (Ctrl+Q)": "Anwendung beenden (Strg+Q)",
    "Go to the newest matching messages (F5)": "Zu den neuesten passenden Nachrichten wechseln (F5)",
    "Navigate matches within the active filters without hiding other messages.\nCtrl+F: focus this field. Enter/F3: next (older) match; Shift+F3: previous (newer) match.":
        "Treffer innerhalb der aktiven Filter ansteuern, ohne andere Nachrichten auszublenden.\nStrg+F: Dieses Feld fokussieren. Eingabe/F3: nächster (älterer) Treffer; Umschalt+F3: vorheriger (neuerer) Treffer.",
    "Ctrl/Shift: select multiple rows. Ctrl+C: copy selection.":
        "Strg/Umschalt: mehrere Zeilen auswählen. Strg+C: Auswahl kopieren.",
    "Minimap:": "Minikarte:",
    "Older": "Älter",
    "Newer": "Neuer",
    "About…": "Über…",
    "About {name}": "Über {name}",
    "At least one table column must remain visible.": "Mindestens eine Tabellenspalte muss sichtbar bleiben.",
    "Clear view": "Ansicht leeren",
    "Close": "Schließen",
    "Copy selected rows": "Ausgewählte Zeilen kopieren",
    "Details": "Details",
    "Does not contain": "Enthält nicht",
    "Does not equal": "Ist nicht gleich",
    "Empty highlight": "Leere Markierung",
    "Enabled": "Aktiviert",
    "Filter rule": "Filterregel",
    "From": "Von",
    "Highlight": "Markierung",
    "Live": "Live",
    "Minimap": "Minikarte",
    "Off": "Aus",
    "Popup": "Popup",
    "Receive": "Empfang",
    "Received": "Empfangen",
    "Receiving stopped": "Empfang angehalten",
    "Select all loaded rows": "Alle geladenen Zeilen auswählen",
    "Settings…": "Einstellungen…",
    "Show only this severity group; click again: show all.": "Nur diese Schweregradgruppe anzeigen; erneut klicken: alle anzeigen.",
    "Stop receiving": "Empfang stoppen",
    "Table columns": "Tabellenspalten",
    "To": "Bis",
    "Zoom in": "Vergrößern",
    "Zoom out": "Verkleinern",
    "Filter rules": "Filterregeln",
    "Highlight color": "Markierungsfarbe",
    "Host:": "Host:",
    "Severity:": "Schweregrad:",
    "Facility:": "Facility:",
    "Parser notes:": "Parserhinweise:",
    "Message:": "Nachricht:",
    "Raw data": "Rohdaten",
    "{count} bytes": "{count} Byte",
    "No PRI header (severity unknown)": "Kein PRI-Header (Schweregrad unbekannt)",
    "Invalid PRI value": "Ungültiger PRI-Wert",
    "Invalid UTF-8 (bytes shown as \\\\xNN)": "Ungültiges UTF-8 (Bytes als \\\\xNN angezeigt)",
    "Sender timestamp cannot be interpreted as UTC": "Zeitstempel des Absenders kann nicht als UTC interpretiert werden",
    "Malformed structured data": "Fehlerhafte strukturierte Daten",
    "No sender timestamp": "Kein Zeitstempel des Absenders",
    "none": "keine",
    "local": "lokal",
    "Controls": "Steuerung",
    "🧹 Clear view": "🧹 Ansicht leeren",
    "▲ Newer": "▲ Neuer",
    "▼ Older": "▼ Älter",
    "Severity: all": "Schweregrad: alle",
    "Severity: none": "Schweregrad: keiner",
    "Severity: errors": "Schweregrad: Fehler",
    "Severity: ≥ warning": "Schweregrad: ≥ Warnung",
    "Severity: {count} selected": "Schweregrad: {count} ausgewählt",
    "Errors only (Emergency–Error)": "Nur Fehler (Notfall–Fehler)",
    "Warning and above": "Warnung und höher",
    "Unknown (no PRI)": "Unbekannt (kein PRI)",
    "Informational": "Information",
    "Hide highlight options": "Markierungsoptionen ausblenden",
    "Counting matches…": "Treffer werden gezählt…",
    "Updating match count…": "Trefferzahl wird aktualisiert…",
    "Rule is disabled or empty.": "Regel ist deaktiviert oder leer.",
    "{count} matches in the active filters and time range.\nCounts all stored messages in the range, not just the loaded rows.\nWhen several rules match, only the highest active rule is counted.":
        "{count} Treffer in den aktiven Filtern und im Zeitraum.\nZählt alle gespeicherten Nachrichten im Zeitraum, nicht nur geladene Zeilen.\nBei mehreren Treffern wird nur die Regel mit der höchsten Priorität gezählt.",
    "The highest-priority matching rule determines the color.": "Die passende Regel mit der höchsten Priorität bestimmt die Farbe.",
    "Receive syslog messages over UDP, TCP, and TLS. Store, search, filter, and inspect messages locally.":
        "Syslog-Nachrichten über UDP, TCP und TLS empfangen. Nachrichten lokal speichern, suchen, filtern und untersuchen.",
    "Copyright © 2026 Tobias Obermayer · MIT License": "Copyright © 2026 Tobias Obermayer · MIT-Lizenz",
    "Project website": "Projektwebsite",
    "Report an issue": "Problem melden",
    "Open": "Öffnen",
    "receiving": "Empfang aktiv",
    "stopped": "angehalten",
    "ERROR": "FEHLER",
    "Stored: {count}": "Gespeichert: {count}",
    "{name} is still running": "{name} wird weiterhin ausgeführt",
    "Exports all stored messages in the chosen period, not just loaded rows.\nReboot means the last configured boot marker per sender, not this PC's restart. Senders without a stored boot marker are excluded and reported after export.\nTimes use the reception time. Dates are entered in local time; exported timestamps are UTC.\nCSV protects spreadsheet formula-like text with an apostrophe. JSONL preserves text exactly.":
        "Exportiert alle gespeicherten Nachrichten im Zeitraum, nicht nur geladene Zeilen.\nNeustart meint die letzte konfigurierte Startmarkierung je Absender, nicht den Neustart dieses PCs. Absender ohne gespeicherte Startmarkierung werden ausgeschlossen und nach dem Export gemeldet.\nDie Empfangszeit wird verwendet. Datumsangaben werden lokal eingegeben; exportierte Zeitstempel sind UTC.\nCSV schützt tabellenkalkulationsähnliche Formeln mit einem Apostroph. JSONL erhält Text exakt.",
    "Exporting… {count} messages written": "Export läuft… {count} Nachrichten geschrieben",
    "Exported {count} messages to {path}.": "{count} Nachrichten nach {path} exportiert.",
    "\nExcluded {count} sender(s) without a stored boot marker.":
        "\n{count} Absender ohne gespeicherte Startmarkierung ausgeschlossen.",
    "Language changes take effect after restarting the application.":
        "Eine geänderte Sprache wird nach einem Neustart der Anwendung verwendet.",
    "Format": "Format",
    "Parser notes": "Parserhinweise",
    "Raw data ({count} bytes)": "Rohdaten ({count} Byte)",
    "Reported host": "Gemeldeter Host",
    "Sender time": "Absenderzeit",
    "Source": "Quelle",
    "Structured Data": "Strukturierte Daten",
    "\nRange from {time}; older messages are hidden but still stored.":
        "\nZeitraum ab {time}; ältere Nachrichten sind ausgeblendet, bleiben aber gespeichert.",
    "Automatically fitted to the available data in the selected range":
        "Automatisch an die verfügbaren Daten im gewählten Zeitraum angepasst",
    "Budget exceeded": "Speicherlimit überschritten",
    "Change the port in Settings or stop the process using it.":
        "Ändern Sie den Port in den Einstellungen oder beenden Sie den Prozess, der ihn verwendet.",
    "Check again": "Erneut prüfen",
    "Click for details": "Für Details klicken",
    "Copied {count} rows": "{count} Zeilen kopiert",
    "Copy command": "Befehl kopieren",
    "Copy configuration": "Konfiguration kopieren",
    "Could not save settings: {error}": "Einstellungen konnten nicht gespeichert werden: {error}",
    "Data directory": "Datenverzeichnis",
    "Firewall check": "Firewall-Prüfung",
    "Highlight match selected": "Markierungstreffer ausgewählt",
    "Language": "Sprache",
    "Live: {received:.1f}/s received · {stored:.1f}/s stored · {dropped:.1f}/s dropped":
        "Live: {received:.1f}/s empfangen · {stored:.1f}/s gespeichert · {dropped:.1f}/s verworfen",
    "MCP off": "MCP aus",
    "MCP server (read-only, no authentication): {url}":
        "MCP-Server (nur lesend, ohne Authentifizierung): {url}",
    "MCP server for AI assistants is disabled.": "MCP-Server für KI-Assistenten ist deaktiviert.",
    "MCP server is disabled (Settings).": "MCP-Server ist deaktiviert (Einstellungen).",
    "MCP server is not running: {error}": "MCP-Server läuft nicht: {error}",
    "MCP server is running: {url}": "MCP-Server läuft: {url}",
    "MCP server is starting": "MCP-Server wird gestartet",
    "Match selected": "Treffer ausgewählt",
    "Message no longer exists (deleted by retention).":
        "Nachricht existiert nicht mehr (durch Aufbewahrungsfrist gelöscht).",
    "No highlight matches": "Keine Markierungstreffer",
    "No more highlight matches": "Keine weiteren Markierungstreffer",
    "No more matches": "Keine weiteren Treffer",
    "Query error: {message}": "Abfragefehler: {message}",
    "Reading requires no administrator rights; nothing is changed.":
        "Zum Auslesen sind keine Administratorrechte erforderlich; es wird nichts geändert.",
    "Received {received} · stored {stored} · queued {queued}":
        "Empfangen {received} · gespeichert {stored} · in Warteschlange {queued}",
    "Receiving": "Empfang",
    "Search failed: {message}": "Suche fehlgeschlagen: {message}",
    "Searching highlight matches…": "Markierungstreffer werden gesucht…",
    "Searching…": "Suche läuft…",
    "Still receiving on": "Empfang läuft weiterhin auf",
    "TCP connections rejected": "TCP-Verbindungen abgewiesen",
    "TLS handshakes failed": "TLS-Handshakes fehlgeschlagen",
    "The language will change after restarting the application.":
        "Die Sprache wird nach einem Neustart der Anwendung geändert.",
    "The new data directory will be used after restarting the application.":
        "Das neue Datenverzeichnis wird nach einem Neustart der Anwendung verwendet.",
    "Autoscroll follows the newest messages.": "Autoscroll folgt den neuesten Nachrichten.",
    "Total": "Gesamt",
    "Updating…": "Wird aktualisiert…",
    "View paused; receiving and storage continue.\nSelect “Live” to show the newest messages again.":
        "Ansicht pausiert; Empfang und Speicherung laufen weiter.\n„Live“ auswählen, um wieder die neuesten Nachrichten zu sehen.",
    "Zoom": "Zoom",
    "Zoom: exact selected range": "Zoom: genau ausgewählter Zeitraum",
    "active": "aktiv",
    "automatic": "automatisch",
    "dropped": "verworfen",
    "from": "ab",
    "{count} matches": "{count} Treffer",
    "Received:": "Empfangen:",
    "Sender time:": "Absenderzeit:",
    "Reported host:": "Gemeldeter Host:",
    "Structured Data:": "Strukturierte Daten:",
    "Raw data ({count} bytes):": "Rohdaten ({count} Byte):",
    "● Live": "● Live",
    "■ Stop receiving": "■ Empfang anhalten",
    "▶ Start receiving": "▶ Empfang starten",
    "Emergency": "Notfall",
    "Alert": "Alarm",
    "Critical": "Kritisch",
    "Firewall ✓": "Firewall ✓",
    "⚠ Firewall: port not allowed": "⚠ Firewall: Port nicht freigegeben",
    "✖ Firewall blocked": "✖ Firewall blockiert",
    "Firewall ?": "Firewall ?",
    "Click: show only this severity group; click again: show all.\nCtrl+click: add/remove groups. All: reset the severity filter.\nCounts apply to the active filters.":
        "Klicken: Nur diese Schweregradgruppe anzeigen; erneut klicken: alle anzeigen.\nStrg+Klick: Gruppen hinzufügen/entfernen. Alle: Schweregradfilter zurücksetzen.\nZähler beziehen sich auf die aktiven Filter.",
    "Select a message to view its details and raw data.":
        "Nachricht auswählen, um Details und Rohdaten anzuzeigen.",
    "contains all words": "enthält alle Wörter",
    "does not contain all words": "enthält nicht alle Wörter",
    "AI assistants (e.g. GitHub Copilot in VS Code) can read stored syslog messages, for example “show all messages since the last reboot.”\n\nOnly accessible locally (127.0.0.1), read-only, and unauthenticated: other local programs can also retrieve messages. Depending on the AI integration, queried messages may be sent to an external provider.\n\nVS Code: run “MCP: Open User Configuration” and add:\n\n":
        "KI-Assistenten (z. B. GitHub Copilot in VS Code) können gespeicherte Syslog-Nachrichten lesen, z. B. mit „Zeige alle Nachrichten seit dem letzten Neustart“.\n\nNur lokal (127.0.0.1), nur lesend und ohne Authentifizierung zugänglich: Andere lokale Programme können ebenfalls Nachrichten abrufen. Je nach KI-Integration können abgefragte Nachrichten an einen externen Anbieter gesendet werden.\n\nVS Code: „MCP: Open User Configuration“ ausführen und Folgendes hinzufügen:\n\n",
    'Import': 'Import',
    'Import messages from a file': 'Nachrichten aus einer Datei importieren',
    'Import messages': 'Nachrichten importieren',
    'Importing…': 'Importiere…',
    'Importing… {count} messages added': 'Importiere… {count} Nachrichten hinzugefügt',
    'Import failed: {message}': 'Import fehlgeschlagen: {message}',
    'Imported {count} messages from {path} ({kind}).': '{count} Nachrichten aus {path} importiert ({kind}).',
    'Import cancelled after {count} messages.': 'Import nach {count} Nachrichten abgebrochen.',
    'Cancelling import…': 'Import wird abgebrochen…',
    'Log files (*.csv *.jsonl *.json *.log *.txt);;All files (*)': 'Logdateien (*.csv *.jsonl *.json *.log *.txt);;Alle Dateien (*)',
    'CSV export': 'CSV-Export',
    'JSONL export': 'JSONL-Export',
    'tab-separated syslog server log': 'tabulatorgetrenntes Syslog-Server-Log',
    'one message per line': 'eine Nachricht pro Zeile',
    'Adds messages from a file to the stored log. The format is detected automatically:\n• CSV or JSONL files exported by Syslog Monitor (with raw_base64 the original packets are restored exactly)\n• tab-separated logs of syslog servers (sender, time, version, facility, severity, tag, message)\n• text files with one syslog message per line, with or without <PRI> (e.g. /var/log/syslog)\n\nImported messages keep their original time where available. Messages older than the retention period in Settings are removed by the next cleanup. Importing the same file twice adds the messages twice.':
        'Fügt Nachrichten aus einer Datei zum gespeicherten Log hinzu. Das Format wird automatisch erkannt:\n• CSV- oder JSONL-Dateien aus dem Export von Syslog Monitor (mit raw_base64 werden die Originalpakete exakt wiederhergestellt)\n• tabulatorgetrennte Logs von Syslog-Servern (Absender, Zeit, Version, Facility, Schweregrad, Tag, Nachricht)\n• Textdateien mit einer Syslog-Nachricht pro Zeile, mit oder ohne <PRI> (z. B. /var/log/syslog)\n\nImportierte Nachrichten behalten wenn möglich ihre ursprüngliche Zeit. Nachrichten, die älter als die Aufbewahrungsdauer in den Einstellungen sind, werden bei der nächsten Bereinigung entfernt. Wird dieselbe Datei zweimal importiert, werden die Nachrichten doppelt hinzugefügt.',
    'No file selected.':
        'Keine Datei ausgewählt.',
    'Detected automatically. Change it if the preview looks wrong.':
        'Automatisch erkannt. Ändern, falls die Vorschau falsch aussieht.',
    'File:':
        'Datei:',
    'Choose file…':
        'Datei wählen…',
    'Preview (first {count} messages as they will be stored):':
        'Vorschau (erste {count} Nachrichten, so wie sie gespeichert werden):',
    'The file cannot be read in this format: {message}':
        'Die Datei kann in diesem Format nicht gelesen werden: {message}',
    'Detected format: {kind}. Check the preview, then click Import.':
        'Erkanntes Format: {kind}. Vorschau prüfen, dann auf „Import“ klicken.',
    'The file contains no messages.':
        'Die Datei enthält keine Nachrichten.',
}

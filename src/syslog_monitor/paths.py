"""Default locations shared by startup and settings."""

import os
from pathlib import Path

APP_DIR_NAME = "SyslogMonitor"


def default_config_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / APP_DIR_NAME

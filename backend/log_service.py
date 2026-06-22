from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any


class LogService:
    def __init__(self, logs_dir: Path):
        self.logs_dir = logs_dir
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.app_log = self.logs_dir / "app.log"
        self.audit_log = self.logs_dir / "audit.log"
        self.error_log = self.logs_dir / "errors.log"

    def write(self, message: str, channel: str = "app") -> None:
        path = {"audit": self.audit_log, "error": self.error_log}.get(channel, self.app_log)
        stamp = datetime.now().isoformat(timespec="seconds")
        with path.open("a", encoding="utf-8") as handle:
            handle.write(f"[{stamp}] {message}\n")

    def read(self, channel: str = "app", query: str = "") -> list[dict[str, Any]]:
        path = {"audit": self.audit_log, "error": self.error_log}.get(channel, self.app_log)
        if not path.exists():
            return []
        rows = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[-1000:]:
            if query and query.lower() not in line.lower():
                continue
            rows.append({"channel": channel, "message": line})
        return rows

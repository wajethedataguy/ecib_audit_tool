from __future__ import annotations

from pathlib import Path
from typing import Any


class ReportService:
    def __init__(self, reports_dir: Path):
        self.reports_dir = reports_dir
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def list_reports(self) -> list[dict[str, Any]]:
        reports = []
        paths = sorted(self.reports_dir.glob("*.xlsx"), key=lambda p: p.stat().st_mtime, reverse=True)
        for path in paths:
            reports.append({
                "name": path.name,
                "path": str(path),
                "size": path.stat().st_size,
                "modified": path.stat().st_mtime,
            })
        return reports

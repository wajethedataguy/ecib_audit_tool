from __future__ import annotations

import hashlib
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from .registry import Registry

RAW_MARKERS = {".csv", ".txt"}
SPLIT_RECORD_TYPES = {"I_LD.csv", "C_LD.csv", "I_P.csv", "C_P.csv", "H.csv"}


class WorkspaceManager:
    def __init__(self, app_root: Path):
        self.app_root = app_root
        self.workspace = app_root / "workspace"
        self.months_dir = self.workspace / "months"
        self.reports_dir = app_root / "reports"
        self.logs_dir = app_root / "logs"
        for path in [self.workspace, self.months_dir, self.reports_dir, self.logs_dir]:
            path.mkdir(parents=True, exist_ok=True)
        self.registry = Registry(self.workspace / "registry.json")

    def file_hash(self, path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def normalize_month(self, value: str) -> str:
        stem = Path(value).stem if value else "Month"
        safe = "".join(ch if ch.isalnum() else "_" for ch in stem).strip("_")
        return safe or "Month"

    def month_paths(self, month: str) -> dict[str, Path]:
        base = self.months_dir / month
        paths = {
            "base": base,
            "raw": base / "raw",
            "splits": base / "splits",
            "processed": base / "processed",
            "reports": base / "reports",
        }
        for path in paths.values():
            path.mkdir(parents=True, exist_ok=True)
        return paths

    def detect_type(self, path: Path) -> str:
        if path.is_dir():
            names = {child.name for child in path.glob("*.csv")}
            return "split-folder" if names.intersection(SPLIT_RECORD_TYPES) else "folder"
        return "raw-file" if path.suffix.lower() in RAW_MARKERS else "file"

    def register_path(self, source: str, month: str | None = None) -> dict[str, Any]:
        src = Path(source)
        kind = self.detect_type(src)
        month_name = self.normalize_month(month or src.stem)
        paths = self.month_paths(month_name)
        now = datetime.now().isoformat(timespec="seconds")

        if src.is_file():
            digest = self.file_hash(src)
            target = paths["raw"] / src.name
            if not target.exists() or self.file_hash(target) != digest:
                shutil.copy2(src, target)
            size = src.stat().st_size
            stored_path = target
        else:
            digest = hashlib.sha256(str(src.resolve()).encode("utf-8")).hexdigest()
            target = paths["splits"]
            for item in src.glob("*.csv"):
                shutil.copy2(item, target / item.name)
            size = sum(item.stat().st_size for item in src.glob("*.csv"))
            stored_path = target

        record = {
            "id": str(uuid4()),
            "file_name": src.name,
            "month": month_name,
            "type": kind,
            "size": size,
            "status": "Registered",
            "split_status": "Completed" if kind == "split-folder" else "Pending",
            "audit_status": "Pending",
            "hash": digest,
            "source_path": str(src),
            "stored_path": str(stored_path),
            "workspace_path": str(paths["base"]),
            "registered_at": now,
        }
        return self.registry.upsert_file(record)

    def get_registered_files(self) -> list[dict[str, Any]]:
        return self.registry.load().get("files", [])

    def build_month_inputs(self) -> dict[str, str]:
        inputs: dict[str, str] = {}
        for item in self.get_registered_files():
            month = item.get("month")
            if not month:
                continue
            paths = self.month_paths(month)
            if list(paths["splits"].glob("*.csv")):
                inputs[month] = str(paths["splits"])
            elif Path(item.get("stored_path", "")).is_file():
                inputs[month] = item["stored_path"]
        return inputs

    def next_report_path(self) -> Path:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return self.reports_dir / f"eCIB_Audit_Findings_{stamp}.xlsx"

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class Registry:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.save({"files": [], "last_run": None})

    def load(self) -> dict[str, Any]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return {"files": [], "last_run": None}

    def save(self, data: dict[str, Any]) -> None:
        self.path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def upsert_file(self, record: dict[str, Any]) -> dict[str, Any]:
        data = self.load()
        files = data.setdefault("files", [])
        existing = next((item for item in files if item.get("hash") == record.get("hash")), None)
        if existing:
            existing.update(record)
            existing["duplicate"] = True
            saved = existing
        else:
            record["duplicate"] = False
            files.append(record)
            saved = record
        self.save(data)
        return saved

    def update_file(self, file_id: str, **updates: Any) -> None:
        data = self.load()
        for item in data.get("files", []):
            if item.get("id") == file_id:
                item.update(updates)
                item["updated_at"] = datetime.now().isoformat(timespec="seconds")
                break
        self.save(data)

    def set_last_run(self, payload: dict[str, Any]) -> None:
        data = self.load()
        data["last_run"] = payload
        self.save(data)

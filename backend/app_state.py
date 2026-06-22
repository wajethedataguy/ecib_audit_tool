from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExecutionState:
    running: bool = False
    progress: int = 0
    current_step: str = "Idle"
    records_scanned: int = 0
    exceptions_found: int = 0
    processing_time: float = 0.0
    report_path: str = ""
    error: str = ""
    logs: list[str] = field(default_factory=list)
    result_summary: dict[str, Any] = field(default_factory=dict)
    observation_summary: list[dict[str, Any]] = field(default_factory=list)
    exceptions: list[dict[str, Any]] = field(default_factory=list)

    def append_log(self, message: str) -> None:
        self.logs.append(message)
        self.logs = self.logs[-500:]

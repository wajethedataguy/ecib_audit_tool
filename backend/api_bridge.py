from __future__ import annotations

import contextlib
import io
import os
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import webview

from .app_state import ExecutionState
from .audit_engine import AuditEngineService
from .log_service import LogService
from .report_service import ReportService
from .workspace_manager import WorkspaceManager


class ApiBridge:
    def __init__(self, app_root: Path):
        self.app_root = app_root
        self.workspace = WorkspaceManager(app_root)
        self.engine = AuditEngineService()
        self.logs = LogService(app_root / "logs")
        self.reports = ReportService(app_root / "reports")
        self.state = ExecutionState()

    def get_dashboard_state(self) -> dict[str, Any]:
        registry = self.workspace.registry.load()
        return {
            "engine": self.engine.get_status(),
            "lastRun": registry.get("last_run"),
            "files": self.workspace.get_registered_files(),
            "reports": self.reports.list_reports(),
        }

    def choose_raw_files(self) -> list[str]:
        window = webview.windows[0]
        selected = window.create_file_dialog(
            webview.OPEN_DIALOG,
            allow_multiple=True,
            file_types=("CSV files (*.csv)", "All files (*.*)"),
        )
        return list(selected or [])

    def choose_split_folder(self) -> str:
        window = webview.windows[0]
        selected = window.create_file_dialog(webview.FOLDER_DIALOG)
        return selected[0] if selected else ""

    def register_files(self, paths: list[str]) -> list[dict[str, Any]]:
        records = []
        for path in paths:
            record = self.workspace.register_path(path)
            self.logs.write(f"Registered {record['file_name']} as {record['type']}")
            records.append(record)
        return records

    def register_split_folder(self, path: str) -> dict[str, Any]:
        record = self.workspace.register_path(path)
        self.logs.write(f"Registered split folder {record['file_name']}")
        return record

    def get_files(self) -> list[dict[str, Any]]:
        return self.workspace.get_registered_files()

    def get_observations(self) -> list[dict[str, Any]]:
        return self.engine.get_observations()

    def split_pending_files(self) -> dict[str, Any]:
        summary = {"processed": 0, "recordTypes": 0, "outputs": []}
        for item in self.workspace.get_registered_files():
            if item.get("type") != "raw-file" or item.get("split_status") == "Completed":
                continue
            month = item["month"]
            paths = self.workspace.month_paths(month)
            self.logs.write(f"Splitting {item['file_name']}", "audit")
            outputs = self.engine.split_raw_file(item["stored_path"], str(paths["splits"]))
            self.workspace.registry.update_file(
                item["id"],
                split_status="Completed",
                status="Split Completed",
            )
            summary["processed"] += 1
            summary["recordTypes"] += len(outputs)
            summary["outputs"].append({"month": month, "recordTypes": sorted(outputs.keys())})
        return summary

    def run_audit(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        if self.state.running:
            return {"started": False, "message": "Audit is already running."}
        self.state = ExecutionState(running=True, progress=1, current_step="Starting audit")
        thread = threading.Thread(target=self._run_audit_worker, daemon=True)
        thread.start()
        return {"started": True, "message": "Audit started."}

    def _run_audit_worker(self) -> None:
        started = time.time()
        buffer = io.StringIO()
        try:
            self.state.current_step = "Preparing workspace"
            self.state.progress = 8
            inputs = self.workspace.build_month_inputs()
            if not inputs:
                raise RuntimeError("No registered raw files or split folders are available for audit.")

            report_path = self.workspace.next_report_path()
            self.state.report_path = str(report_path)
            self.state.current_step = "Running audit engine"
            self.state.progress = 25
            self.state.append_log(f"Audit inputs: {len(inputs)} month(s)")

            with contextlib.redirect_stdout(buffer):
                result = self.engine.run_full_audit(inputs, str(report_path))

            output = buffer.getvalue()
            for line in output.splitlines():
                self.state.append_log(line)
                self.logs.write(line, "audit")

            self.state.current_step = "Preparing result dashboard"
            self.state.progress = 86
            exc_logs = result.get("exceptions", [])
            frames = [log.to_df() for log in exc_logs]
            full_df = None
            if frames:
                import pandas as pd

                full_df = pd.concat(frames, ignore_index=True)

            if full_df is not None and not full_df.empty:
                self.state.exceptions_found = int(len(full_df))
                self.state.exceptions = full_df.fillna("").head(5000).to_dict("records")
                sev = full_df.groupby("Severity").size().to_dict() if "Severity" in full_df.columns else {}
                obs = (
                    full_df.groupby(["Observation", "Obs_Label", "Severity", "Month"])
                    .size()
                    .reset_index(name="Exception_Count")
                )
                self.state.observation_summary = obs.fillna("").to_dict("records")
            else:
                sev = {}
                self.state.exceptions_found = 0
                self.state.exceptions = []
                self.state.observation_summary = []

            datasets = result.get("datasets", {})
            self.state.records_scanned = int(sum(len(df) for df in datasets.values())) if datasets else 0
            self.state.result_summary = {
                "totalObservations": 34,
                "totalExceptions": self.state.exceptions_found,
                "critical": int(sev.get("CRITICAL", 0)),
                "high": int(sev.get("HIGH", 0)),
                "medium": int(sev.get("MEDIUM", 0)),
                "low": int(sev.get("LOW", 0)),
                "reportPath": str(report_path),
            }
            self.workspace.registry.set_last_run({
                "completed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "report_path": str(report_path),
                "exceptions": self.state.exceptions_found,
                "records_scanned": self.state.records_scanned,
            })
            self.state.current_step = "Completed"
            self.state.progress = 100
        except Exception as exc:
            self.state.error = str(exc)
            self.state.current_step = "Failed"
            self.state.progress = 100
            self.logs.write(str(exc), "error")
            self.state.append_log(f"ERROR: {exc}")
        finally:
            self.state.processing_time = round(time.time() - started, 2)
            self.state.running = False

    def get_execution_status(self) -> dict[str, Any]:
        return {
            "running": self.state.running,
            "progress": self.state.progress,
            "currentStep": self.state.current_step,
            "recordsScanned": self.state.records_scanned,
            "exceptionsFound": self.state.exceptions_found,
            "processingTime": self.state.processing_time,
            "reportPath": self.state.report_path,
            "error": self.state.error,
            "logs": self.state.logs[-200:],
        }

    def get_results_summary(self) -> dict[str, Any]:
        return self.state.result_summary

    def get_observation_summary(self) -> list[dict[str, Any]]:
        return self.state.observation_summary

    def get_exception_rows(self, filters: dict[str, str] | None = None) -> list[dict[str, Any]]:
        rows = self.state.exceptions
        filters = filters or {}
        for key, value in filters.items():
            if not value:
                continue
            value_l = value.lower()
            rows = [row for row in rows if value_l in str(row.get(key, "")).lower()]
        return rows[:1000]

    def get_logs(self, channel: str = "app", query: str = "") -> list[dict[str, Any]]:
        return self.logs.read(channel, query)

    def list_reports(self) -> list[dict[str, Any]]:
        return self.reports.list_reports()

    def open_report_folder(self) -> bool:
        path = str(self.app_root / "reports")
        if os.name == "nt":
            os.startfile(path)
        else:
            subprocess.Popen(["xdg-open", path])
        return True

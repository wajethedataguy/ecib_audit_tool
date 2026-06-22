from __future__ import annotations

from pathlib import Path
from typing import Any

from engine.ecib_analytics_v3 import SCHEMA, load_split_files, run_ecib_audit, split_ecib_csv


OBSERVATIONS = [
    (1, "Repeated Restructuring Amount Reporting", "High"),
    (2, "Provisioning Discrepancies", "High"),
    (3, "Collateral Values", "High"),
    (4, "Borrower Limit Reporting", "High"),
    (5, "Incorrect Classification", "Critical"),
    (6, "Duplicate Loan Accounts", "High"),
    (7, "Write-Off Reporting", "High"),
    (8, "CLC Omission", "Medium"),
    (9, "Corporate Ownership Anomalies", "Medium"),
    (10, "Branch Validation", "Medium"),
    (11, "Business Type Validation", "Medium"),
    (12, "Employment Validation", "Medium"),
    (13, "Loan Maturity Dates", "High"),
    (14, "Borrower Type Validation", "Medium"),
    (15, "Interim Updates", "Medium"),
    (16, "Loan Applications", "Medium"),
    (17, "Data Validation", "High"),
    (18, "Individual Profile Future Dates", "Medium"),
    (19, "Co-Borrower Duplication", "Medium"),
    (20, "Gender and Title Consistency", "Low"),
    (21, "CNIC Integrity", "High"),
    (22, "Referential Integrity", "High"),
    (23, "Negative Amounts", "High"),
    (24, "Director Details", "Medium"),
    (25, "Unsecured Limit", "Medium"),
    (26, "Date Sequences", "High"),
    (27, "Mandatory Fields", "High"),
    (28, "Invalid Code Values", "Medium"),
    (29, "Write-Off Consistency", "High"),
    (30, "Overdue Buckets", "High"),
    (31, "Unsecured With Collateral", "Medium"),
    (32, "Duplicate Loans", "High"),
    (33, "Bounce Cheque", "Medium"),
    (34, "Cross-Month Drop-Off", "High"),
]


class AuditEngineService:
    """Thin facade over the existing ECIB audit engine."""

    def get_status(self) -> dict[str, Any]:
        return {
            "status": "Ready",
            "version": "3.0 desktop wrapper",
            "observations": len(OBSERVATIONS),
            "recordTypes": len(SCHEMA),
        }

    def get_observations(self) -> list[dict[str, Any]]:
        return [
            {
                "id": obs_id,
                "code": f"OBS{obs_id:02d}",
                "name": name,
                "risk": risk,
                "status": "Available",
            }
            for obs_id, name, risk in OBSERVATIONS
        ]

    def split_raw_file(self, raw_file: str, output_dir: str) -> dict[str, str]:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        return split_ecib_csv(raw_file, output_dir)

    def load_split_folder(self, folder: str):
        return load_split_files(folder)

    def run_full_audit(self, month_inputs: dict[str, str], output_path: str) -> dict[str, Any]:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        return run_ecib_audit(month_inputs, output_path)

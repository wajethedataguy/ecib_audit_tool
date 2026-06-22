"""Compatibility shim: expose legacy module name engine.ecib_analytics_v3

This file re-exports the public functions and symbols from the refactored
`ecib_analytics_v3` package so existing imports continue to work.
"""

from __future__ import annotations

try:
    # Preferred: package layout ecib_analytics_v3/ecib_analytics_v3.py
    from ecib_analytics_v3.ecib_analytics_v3 import (
        SCHEMA,
        load_split_files,
        run_ecib_audit,
        split_ecib_csv,
        portfolio_summary,
        ExceptionLog,
        export_to_excel,
    )
except Exception:  # pragma: no cover - best-effort fallback
    # Fallback: try importing directly if module is exposed differently
    from ecib_analytics_v3 import (
        SCHEMA,
        load_split_files,
        run_ecib_audit,
        split_ecib_csv,
        portfolio_summary,
        ExceptionLog,
        export_to_excel,
    )

__all__ = [
    "SCHEMA",
    "load_split_files",
    "run_ecib_audit",
    "split_ecib_csv",
    "portfolio_summary",
    "ExceptionLog",
    "export_to_excel",
]

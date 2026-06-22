"""ecib_analytics_v3 package.

Expose the main entrypoint and helpers for compatibility and clearer package
layout.
"""

from __future__ import annotations

from .ecib_analytics_v3 import (
    SCHEMA,
    split_ecib_csv,
    load_split_files,
    run_ecib_audit,
    ExceptionLog,
    export_to_excel,
    portfolio_summary,
)

__all__ = [
    "SCHEMA",
    "split_ecib_csv",
    "load_split_files",
    "run_ecib_audit",
    "ExceptionLog",
    "export_to_excel",
    "portfolio_summary",
]

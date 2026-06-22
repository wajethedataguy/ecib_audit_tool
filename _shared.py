"""Shared utilities and context for eCIB audit framework.

Provides a lightweight SharedContext used by observation plugins and the
central runner. Includes logging, config, and common helpers for
pandas DataFrame operations.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional


def get_logger(name: str = "ecib") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        ch = logging.StreamHandler()
        fmt = logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
        ch.setFormatter(fmt)
        logger.addHandler(ch)
        logger.setLevel(logging.INFO)
    return logger


@dataclass
class SharedContext:
    config: Dict[str, Any] = field(default_factory=dict)
    logger: logging.Logger | None = None

    def __post_init__(self) -> None:
        if self.logger is None:
            self.logger = get_logger("ecib.shared")
        # default config
        self.config.setdefault("parallel", True)
        self.config.setdefault("max_workers", 4)
        self.config.setdefault("enabled_observations", None)  # None => all

    def now_iso(self) -> str:
        return datetime.utcnow().isoformat() + "Z"


# Helper utilities used by observations


def col_exists(df, col: str) -> bool:
    try:
        return col in df.columns and df[col].notna().any()
    except Exception:
        return False


def safe_get(row, key: str, default: Any = None) -> Any:
    try:
        return row.get(key, default)
    except Exception:
        return default


# Simple validation helper


def validate_severity(s: Optional[str]) -> str:
    if not s:
        return "MEDIUM"
    s2 = str(s).upper()
    if s2 in {"CRITICAL", "HIGH", "MEDIUM", "LOW"}:
        return s2
    return "MEDIUM"

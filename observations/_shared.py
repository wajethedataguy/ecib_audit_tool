"""
Shared constants and helpers for observation modules at package root.
This mirrors the original _shared in ecib_analytics_v3/observations so that
observations imported from either location see the same helpers via
`from ._shared import ...`.
"""

import re
import pandas as pd
import numpy as np

# ---------------------------------------------------------------------------
# Valid code sets (from eCIB v2.0 specification)
# ---------------------------------------------------------------------------

NPL_CLASSES = {"S", "D", "L"}
ALL_CLASSES = {"R", "O", "S", "D", "L"}
VALID_SECURED = {"S", "U"}
VALID_NAT_FAC = {"F", "N"}
VALID_FIN_MODE = {"1", "2"}
VALID_INT_TYPE = {"F", "L"}
VALID_WO_TYPE = {"F", "S"}
VALID_WO_CAT = {"1", "2"}
VALID_GENDER = {"M", "F"}
VALID_OWNER_TYPE = {"I", "C"}  # Individual vs Corporate (juridical)
CNIC_RE = re.compile(r"^\d{5}-\d{7}-\d$")

# Big-value thresholds (PKR)
BIG_WO_IND = 20_000_000  # PKR 2 Crore
BIG_WO_CORP = 1_000_000_000  # PKR 100 Crore


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _col(df: pd.DataFrame, name: str) -> bool:
    """True if column exists and has at least one non-null value."""
    try:
        return name in df.columns and df[name].notna().any()
    except Exception:
        return False


def _safe(df: pd.DataFrame, col: str) -> pd.Series:
    """Return column or empty Series."""
    return df[col] if col in df.columns else pd.Series(dtype=object, index=df.index)

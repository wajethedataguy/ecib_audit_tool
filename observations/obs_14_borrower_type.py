"""
OBS-14: Borrower Type Validation
Auto-extracted from ecib_analytics_v3.py.

To customise: edit the run() function body below.
To add a sub-check: add logic inside run() or create a helper function.
"""

import re
import pandas as pd
import numpy as np
from ._shared import _col, _safe, NPL_CLASSES, ALL_CLASSES, VALID_SECURED
from ._shared import VALID_NAT_FAC, VALID_FIN_MODE, VALID_INT_TYPE
from ._shared import VALID_WO_TYPE, VALID_WO_CAT, VALID_GENDER
from ._shared import VALID_OWNER_TYPE, CNIC_RE, BIG_WO_IND, BIG_WO_CORP

OBSERVATION_ID   = "OBS-14"
LABEL            = "Obs14-Borrower-Type"
DESCRIPTION      = "Borrower Type Validation"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    BORROWER_TYPE in C_P must match a valid SBP Annexure-1 code.
    Valid corporate borrower types (from Annexure-1): 2-digit numeric codes.
    Heuristic: flag nulls, non-numeric, or single-digit codes.
    """
    label = "Obs14-BorrowerType"

    for rt, bkey in [("C_P", "CORPORATE_BRWR_CODE"), ("I_P", "INDIVIDUAL_BRWR_CODE")]:
        if rt not in datasets:
            continue
        df = datasets[rt]
        if not _col(df, "BORROWER_TYPE"):
            continue

        # Null BORROWER_TYPE
        null_bt = df[df["BORROWER_TYPE"].isna()]
        exc.add_df(
            label,
            f"14-Missing BORROWER_TYPE ({rt})",
            "HIGH",
            rt,
            "BORROWER_TYPE",
            "",
            null_bt,
            bkey_col=bkey,
            branch_col=None,
            detail=f"BORROWER_TYPE is null/missing ({rt})",
        )

        # Non-numeric (should be numeric per Annexure-1 for C_P)
        if rt == "C_P":
            non_num = df[
                df["BORROWER_TYPE"].notna()
                & ~df["BORROWER_TYPE"].astype(str).str.match(r"^\d+$")
            ]
            exc.add_df(
                label,
                "14-Non-Numeric BORROWER_TYPE (Corp)",
                "HIGH",
                "C_P",
                "BORROWER_TYPE",
                "",
                non_num,
                bkey_col=bkey,
                branch_col=None,
                detail="BORROWER_TYPE should be numeric (Annexure-1) but contains non-numeric value",
            )

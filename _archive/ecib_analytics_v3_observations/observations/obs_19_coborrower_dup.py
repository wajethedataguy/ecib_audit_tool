"""
OBS-19: Co-Borrower Duplication / Anomalies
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

OBSERVATION_ID   = "OBS-19"
LABEL            = "Obs19-Coborrower-Dup"
DESCRIPTION      = "Co-Borrower Duplication / Anomalies"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    Same co-borrower reported multiple times for the same primary borrower
    (different name spellings, same CNIC or same ID).
    """
    label = "Obs19-CoBorrowerDup"

    if "I_CB" not in datasets:
        return
    df = datasets["I_CB"]
    bkey = "INDIVIDUAL_BRWR_CODE"

    # Duplicate CNIC for same primary borrower
    if _col(df, "CO_BRWR_CNIC") and _col(df, bkey):
        dups_cnic = df[
            df["CO_BRWR_CNIC"].notna()
            & df.duplicated([bkey, "CO_BRWR_CNIC"], keep=False)
        ]
        exc.add_df(
            label,
            "19-Dup Co-Borrower CNIC",
            "MEDIUM",
            "I_CB",
            "CO_BRWR_CNIC",
            bkey,
            dups_cnic,
            bkey_col=bkey,
            branch_col=None,
            detail="Same CO_BRWR_CNIC reported multiple times for same primary borrower",
        )

    # Duplicate name (fuzzy: exact match after strip/upper) for same primary borrower
    if _col(df, "CO_BRWR_NAME") and _col(df, bkey):
        df2 = df.copy()
        df2["_name_clean"] = df2["CO_BRWR_NAME"].astype(str).str.strip().str.upper()
        dups_name = df2[
            df2["CO_BRWR_NAME"].notna()
            & df2.duplicated([bkey, "_name_clean"], keep=False)
        ]
        exc.add_df(
            label,
            "19-Dup Co-Borrower Name",
            "MEDIUM",
            "I_CB",
            "CO_BRWR_NAME",
            bkey,
            dups_name,
            bkey_col=bkey,
            branch_col=None,
            detail="Same CO_BRWR_NAME (exact) reported multiple times for same primary borrower",
        )

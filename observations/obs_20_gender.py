"""
OBS-20: Gender / Title Mismatch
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

OBSERVATION_ID   = "OBS-20"
LABEL            = "Obs20-Gender"
DESCRIPTION      = "Gender / Title Mismatch"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    Gender inconsistency detection:
    - GENDER not in {'M', 'F'} (invalid code)
    - TITLE vs GENDER mismatch (Mr → M, Mrs/Ms/Miss/Mst → F)
    - FATHER_NAME is identical to the borrower's own NAME (data quality signal)
    """
    label = "Obs20-Gender"

    if "I_P" not in datasets:
        return
    df = datasets["I_P"]
    bkey = "INDIVIDUAL_BRWR_CODE"

    # Invalid GENDER code
    if _col(df, "GENDER"):
        invalid_gender = df[
            df["GENDER"].notna()
            & ~df["GENDER"].astype(str).str.upper().isin(VALID_GENDER)
        ]
        exc.add_df(
            label,
            "20-Invalid GENDER Code",
            "MEDIUM",
            "I_P",
            "GENDER",
            "",
            invalid_gender,
            bkey_col=bkey,
            branch_col=None,
            detail="GENDER value is not 'M' or 'F'",
        )

    # TITLE vs GENDER mismatch
    if _col(df, "TITLE") and _col(df, "GENDER"):
        df2 = df.copy()
        df2["_title_up"] = df2["TITLE"].astype(str).str.strip().str.upper()
        df2["_gender_up"] = df2["GENDER"].astype(str).str.strip().str.upper()

        # Mr → should be M
        mr_female = df2[(df2["_title_up"] == "MR") & (df2["_gender_up"] == "F")]
        exc.add_df(
            label,
            "20-Mr with Gender=F",
            "MEDIUM",
            "I_P",
            "TITLE",
            "GENDER",
            mr_female,
            bkey_col=bkey,
            branch_col=None,
            detail="TITLE='Mr' but GENDER='F' — gender mismatch",
        )

        # Mrs/Ms/Miss/Mst → should be F
        female_titles = {"MRS", "MS", "MISS", "MST"}
        title_female_gender_male = df2[
            df2["_title_up"].isin(female_titles) & (df2["_gender_up"] == "M")
        ]
        exc.add_df(
            label,
            "20-Female Title with Gender=M",
            "MEDIUM",
            "I_P",
            "TITLE",
            "GENDER",
            title_female_gender_male,
            bkey_col=bkey,
            branch_col=None,
            detail="Female title (Mrs/Ms/Miss) but GENDER='M' — gender mismatch",
        )

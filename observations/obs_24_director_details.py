"""
OBS-24: Director Details Anomalies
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

OBSERVATION_ID   = "OBS-24"
LABEL            = "Obs24-Director-Details"
DESCRIPTION      = "Director Details Anomalies"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Director shareholding >100%, missing mandatory fields, ID vs nationality."""
    label = "Obs24-Director-Details"

    if "C_D" not in datasets:
        return
    df = datasets["C_D"]
    bkey = "CORPORATE_BRWR_CODE"

    # Shareholding sum >100% per company
    if _col(df, "DIRECTOR_SHAREHOLDING"):
        grp = (
            df.groupby(bkey)["DIRECTOR_SHAREHOLDING"]
            .sum()
            .reset_index(name="TOTAL_SHARES")
        )
        over100 = grp[grp["TOTAL_SHARES"] > 100]
        exc.add_df(
            label,
            "24a-Director Shares >100%",
            "HIGH",
            "C_D",
            "DIRECTOR_SHAREHOLDING",
            "",
            over100,
            bkey_col=bkey,
            branch_col=None,
            detail="Director shareholding sum exceeds 100% for this corporate borrower",
        )

    # Pakistani director without CNIC/NICOP/NIC_OLD
    if _col(df, "DIRECTOR_NATIONALITY"):
        pak = df[df["DIRECTOR_NATIONALITY"].astype(str).str.upper() == "P"]
        id_cols = [
            c
            for c in ["DIRECTOR_CNIC", "DIRECTOR_NICOP", "DIRECTOR_NIC_OLD"]
            if c in df.columns
        ]
        if id_cols:
            no_id = pak[pak[id_cols].isna().all(axis=1)]
            exc.add_df(
                label,
                "24b-Pak Director No CNIC",
                "HIGH",
                "C_D",
                "DIRECTOR_NATIONALITY",
                "DIRECTOR_CNIC",
                no_id,
                bkey_col=bkey,
                branch_col=None,
                detail="Pakistani director without CNIC/NICOP/NIC_OLD",
            )

    # Missing director name
    if "DIRECTOR_NAME" in df.columns:
        no_name = df[df["DIRECTOR_NAME"].isna()]
        exc.add_df(
            label,
            "24c-Missing Director Name",
            "MEDIUM",
            "C_D",
            "DIRECTOR_NAME",
            "",
            no_name,
            bkey_col=bkey,
            branch_col=None,
            detail="DIRECTOR_NAME is missing",
        )

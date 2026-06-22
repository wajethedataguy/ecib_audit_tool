"""
OBS-18: Future Dates in Individual Profile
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

OBSERVATION_ID   = "OBS-18"
LABEL            = "Obs18-IP-Future-Dates"
DESCRIPTION      = "Future Dates in Individual Profile"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    CREDIT_RELATIONSHIP_DATE and PROFILE_LAST_UPDATE_DATE reported as future dates in I_P.
    Also flag if CREDIT_RELATIONSHIP_DATE > AS_OF_DATE.
    """
    label = "Obs18-FutureDates-IP"

    if "I_P" not in datasets:
        return
    df = datasets["I_P"]
    bkey = "INDIVIDUAL_BRWR_CODE"
    today = pd.Timestamp.now()

    for date_col in ["CREDIT_RELATIONSHIP_DATE", "PROFILE_LAST_UPDATE_DATE"]:
        if not _col(df, date_col):
            continue
        future = df[df[date_col].notna() & (df[date_col] > today)]
        exc.add_df(
            label,
            f"18-Future {date_col}",
            "HIGH",
            "I_P",
            date_col,
            "",
            future,
            bkey_col=bkey,
            branch_col=None,
            detail=f"{date_col} is a future date — erroneous entry in I_P",
        )

    # PROFILE_LAST_UPDATE_DATE < CREDIT_RELATIONSHIP_DATE (illogical)
    if _col(df, "PROFILE_LAST_UPDATE_DATE") and _col(df, "CREDIT_RELATIONSHIP_DATE"):
        seq_err = df[
            df["PROFILE_LAST_UPDATE_DATE"].notna()
            & df["CREDIT_RELATIONSHIP_DATE"].notna()
            & (df["PROFILE_LAST_UPDATE_DATE"] < df["CREDIT_RELATIONSHIP_DATE"])
        ]
        exc.add_df(
            label,
            "18-UpdateDate<RelationshipDate",
            "MEDIUM",
            "I_P",
            "PROFILE_LAST_UPDATE_DATE",
            "CREDIT_RELATIONSHIP_DATE",
            seq_err,
            bkey_col=bkey,
            branch_col=None,
            detail="PROFILE_LAST_UPDATE_DATE is before CREDIT_RELATIONSHIP_DATE",
        )

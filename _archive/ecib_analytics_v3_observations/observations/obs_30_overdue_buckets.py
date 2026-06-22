"""
OBS-30: Overdue Bucket Escalation Logic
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

OBSERVATION_ID   = "OBS-30"
LABEL            = "Obs30-Overdue-Buckets"
DESCRIPTION      = "Overdue Bucket Escalation Logic"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Overdue 90+ should be 0 when LOAN_CLASS = R. Bucket escalation logic."""
    label = "Obs30-Overdue-Buckets"

    # Individual: OVERDUE_90+ > 0 when Regular
    if "I_LD" in datasets:
        df = datasets["I_LD"]
        bkey = "INDIVIDUAL_BRWR_CODE"
        if _col(df, "LOAN_CLASS") and _col(df, "OVERDUE_90_PLUS_AMOUNT"):
            bad = df[(df["LOAN_CLASS"] == "R") & (df["OVERDUE_90_PLUS_AMOUNT"] > 0)]
            exc.add_df(
                label,
                "30a-Regular 90+ Overdue (Ind)",
                "CRITICAL",
                "I_LD",
                "LOAN_CLASS",
                "OVERDUE_90_PLUS_AMOUNT",
                bad,
                bkey_col=bkey,
                detail="LOAN_CLASS=Regular but OVERDUE_90_PLUS_AMOUNT > 0 — misclassification",
            )

    # Corporate: OVERDUE_365+ > 0 when Regular
    if "C_LD" in datasets:
        df = datasets["C_LD"]
        bkey = "CORPORATE_BRWR_CODE"
        o365 = [
            c
            for c in [
                "OVERDUE_365_PRINCIPAL_AMOUNT",
                "OVERDUE_365_MARKUP_AMOUNT",
                "OVERDUE_365_OTHER_AMOUNT",
            ]
            if _col(df, c)
        ]
        if _col(df, "LOAN_CLASS") and o365:
            total365 = df[o365].fillna(0).sum(axis=1)
            bad = df[(df["LOAN_CLASS"] == "R") & (total365 > 0)]
            exc.add_df(
                label,
                "30b-Regular 365+ Overdue (Corp)",
                "CRITICAL",
                "C_LD",
                "LOAN_CLASS",
                "OVERDUE_365_*",
                bad,
                bkey_col=bkey,
                detail="LOAN_CLASS=Regular but 365+ overdue amounts non-zero — misclassification",
            )

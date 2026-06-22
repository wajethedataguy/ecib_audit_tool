"""
OBS-01: Repeated Restructuring Amount Reporting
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

OBSERVATION_ID   = "OBS-01"
LABEL            = "Obs1-Restructuring"
DESCRIPTION      = "Repeated Restructuring Amount Reporting"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    Rule: RESTRUCTURED_AMOUNT must be reported only ONCE when restructuring occurs.
    Detection: Same borrower + loan + RESTRUCTURED_AMOUNT repeated across months.
    Within a single month file: flag non-zero RESTRUCTURED_AMOUNT for awareness.
    Cross-month (if months_data provided): detect same amount repeated 2+ consecutive months.
    """
    label = "Obs1-Restructuring"

    for (
        rt,
        bkey,
    ) in [("I_LD", "INDIVIDUAL_BRWR_CODE"), ("C_LD", "CORPORATE_BRWR_CODE")]:
        if rt not in datasets:
            continue
        df = datasets[rt]
        if not _col(df, "RESTRUCTURED_AMOUNT"):
            continue

        # Flag non-zero restructuring amounts for cross-month validation
        nonzero = df[df["RESTRUCTURED_AMOUNT"] > 0].copy()
        exc.add_df(
            label,
            "Repeated Restructuring",
            "HIGH",
            rt,
            "RESTRUCTURED_AMOUNT",
            "",
            nonzero,
            bkey_col=bkey,
            detail="Non-zero RESTRUCTURED_AMOUNT — verify not repeated across months per SBP Circular 06/2021 s5.1.4",
        )

    # Cross-month duplicate detection
    if months_data and len(months_data) > 1:
        for rt, bkey in [
            ("I_LD", "INDIVIDUAL_BRWR_CODE"),
            ("C_LD", "CORPORATE_BRWR_CODE"),
        ]:
            frames = []
            for month_lbl, ds in months_data.items():
                if rt not in ds:
                    continue
                df = ds[rt].copy()
                if not _col(df, "RESTRUCTURED_AMOUNT"):
                    continue
                df = df[df["RESTRUCTURED_AMOUNT"] > 0][
                    [bkey, "BRANCH_CODE", "LOAN_ACCOUNT_NO", "RESTRUCTURED_AMOUNT"]
                ].copy()
                df["_month"] = month_lbl
                frames.append(df)
            if len(frames) < 2:
                continue
            combined = pd.concat(frames, ignore_index=True)
            grp = combined.groupby([bkey, "LOAN_ACCOUNT_NO", "RESTRUCTURED_AMOUNT"])
            repeated = grp.filter(lambda x: len(x) > 1)
            if not repeated.empty:
                exc.add_df(
                    label,
                    "Repeated Restructuring Cross-Month",
                    "HIGH",
                    rt,
                    "RESTRUCTURED_AMOUNT",
                    "",
                    repeated,
                    bkey_col=bkey,
                    detail="Same RESTRUCTURED_AMOUNT repeated across multiple months — violates one-time reporting rule",
                )

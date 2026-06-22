"""
OBS-29: Write-Off Amount Consistency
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

OBSERVATION_ID   = "OBS-29"
LABEL            = "Obs29-WriteOff-Consistency"
DESCRIPTION      = "Write-Off Amount Consistency"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Write-off date without amounts, amounts without date, recovery > WO, stale WO."""
    label = "Obs29-WriteOff-Consistency"

    for rt, bkey in [("I_LW", "INDIVIDUAL_BRWR_CODE"), ("C_LW", "CORPORATE_BRWR_CODE")]:
        if rt not in datasets:
            continue
        df = datasets[rt].copy()
        wo_amt_cols = [
            c
            for c in [
                "WRITEOFF_PRINCIPAL_AMOUNT",
                "WRITEOFF_MARKUP_AMOUNT",
                "WRITEOFF_OTHER_AMOUNT",
            ]
            if c in df.columns
        ]
        if not wo_amt_cols:
            continue
        df["_total_wo"] = df[wo_amt_cols].fillna(0).sum(axis=1)

        # Date given, amount zero
        if _col(df, "WRITEOFF_DATE"):
            date_no_amt = df[df["WRITEOFF_DATE"].notna() & (df["_total_wo"] == 0)]
            exc.add_df(
                label,
                f"29a-WO Date No Amount ({rt})",
                "HIGH",
                rt,
                "WRITEOFF_DATE",
                "WRITEOFF_PRINCIPAL_AMOUNT",
                date_no_amt,
                bkey_col=bkey,
                detail=f"WRITEOFF_DATE given but total write-off amount is zero ({rt})",
            )

        # Amount given, no date
        if _col(df, "WRITEOFF_DATE"):
            amt_no_date = df[(df["_total_wo"] > 0) & df["WRITEOFF_DATE"].isna()]
            exc.add_df(
                label,
                f"29b-WO Amount No Date ({rt})",
                "HIGH",
                rt,
                "WRITEOFF_PRINCIPAL_AMOUNT",
                "WRITEOFF_DATE",
                amt_no_date,
                bkey_col=bkey,
                detail=f"Write-off amounts reported but WRITEOFF_DATE is missing ({rt})",
            )

        # Recovery > total write-off
        if _col(df, "WRITEOFF_RECOVERY_AMOUNT"):
            over = df[
                df["WRITEOFF_RECOVERY_AMOUNT"].notna()
                & (df["WRITEOFF_RECOVERY_AMOUNT"] > df["_total_wo"])
            ]
            exc.add_df(
                label,
                f"29c-Recovery>WriteOff ({rt})",
                "HIGH",
                rt,
                "WRITEOFF_RECOVERY_AMOUNT",
                "WRITEOFF_PRINCIPAL_AMOUNT",
                over,
                bkey_col=bkey,
                detail=f"Recovery amount exceeds total write-off amount ({rt})",
            )

        # WO older than 10 years (should still be reported per SBP but flag for review)
        if _col(df, "WRITEOFF_DATE"):
            ten_yr = pd.Timestamp.now() - pd.DateOffset(years=10)
            stale = df[df["WRITEOFF_DATE"] < ten_yr]
            exc.add_df(
                label,
                f"29d-WO>10Years ({rt})",
                "MEDIUM",
                rt,
                "WRITEOFF_DATE",
                "",
                stale,
                bkey_col=bkey,
                detail=f"Write-off date older than 10 years ({rt})",
            )

        # Big write-off thresholds
        threshold = BIG_WO_IND if "INDIVIDUAL" in bkey else BIG_WO_CORP
        big = df[df["_total_wo"] > threshold]
        exc.add_df(
            label,
            f"29e-Big WriteOff ({rt})",
            "MEDIUM",
            rt,
            "WRITEOFF_PRINCIPAL_AMOUNT",
            "",
            big,
            bkey_col=bkey,
            detail=f"Total write-off exceeds PKR {threshold/1e7:.0f} Crore threshold ({rt})",
        )

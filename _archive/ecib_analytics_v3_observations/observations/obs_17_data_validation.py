"""
OBS-17: General Data Validation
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

OBSERVATION_ID   = "OBS-17"
LABEL            = "Obs17-Data-Validation"
DESCRIPTION      = "General Data Validation"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    Detect indicators of unvalidated data entry:
    - Interest rates outside plausible range (e.g., 0% or >50%)
    - FINANCIAL_MODE invalid codes
    - Amounts with extreme outlier values (>99.9th percentile, statistical flag)
    """
    label = "Obs17-DataValidation"

    for rt, bkey, rate_col, limit_col in [
        ("I_LD", "INDIVIDUAL_BRWR_CODE", "INTEREST_RATE", "TOTAL_LIMIT"),
        ("C_LD", "CORPORATE_BRWR_CODE", "INTEREST_RATE", "TOTAL_LIMIT_AMOUNT"),
    ]:
        if rt not in datasets:
            continue
        df = datasets[rt]

        # Invalid FINANCIAL_MODE
        if _col(df, "FINANCIAL_MODE"):
            invalid_mode = df[
                df["FINANCIAL_MODE"].notna()
                & ~df["FINANCIAL_MODE"].astype(str).isin(VALID_FIN_MODE)
            ]
            exc.add_df(
                label,
                f"17-Invalid FINANCIAL_MODE ({rt})",
                "HIGH",
                rt,
                "FINANCIAL_MODE",
                "",
                invalid_mode,
                bkey_col=bkey,
                detail=f"FINANCIAL_MODE is not 1 (Conventional) or 2 (Islamic) ({rt})",
            )

        # Interest rate outliers: 0% or > 50%
        if _col(df, rate_col):
            rate_df = df[df[rate_col].notna()].copy()
            zero_rate = rate_df[rate_df[rate_col] == 0]
            exc.add_df(
                label,
                f"17-Zero Interest Rate ({rt})",
                "MEDIUM",
                rt,
                rate_col,
                "",
                zero_rate,
                bkey_col=bkey,
                detail=f"INTEREST_RATE = 0 — verify if intentional ({rt})",
            )

            high_rate = rate_df[rate_df[rate_col] > 50]
            exc.add_df(
                label,
                f"17-Interest Rate >50% ({rt})",
                "MEDIUM",
                rt,
                rate_col,
                "",
                high_rate,
                bkey_col=bkey,
                detail=f"INTEREST_RATE > 50% — extreme value, likely data entry error ({rt})",
            )

        # Statistical outlier on limit (> 3 std from mean)
        if _col(df, limit_col):
            amt_s = df[limit_col].dropna()
            if len(amt_s) > 30:
                mean, std = amt_s.mean(), amt_s.std()
                outliers = df[(df[limit_col] > mean + 3 * std)]
                exc.add_df(
                    label,
                    f"17-Limit Statistical Outlier ({rt})",
                    "LOW",
                    rt,
                    limit_col,
                    "",
                    outliers,
                    bkey_col=bkey,
                    detail=f"Limit amount exceeds mean + 3σ — statistical outlier flag ({rt})",
                )

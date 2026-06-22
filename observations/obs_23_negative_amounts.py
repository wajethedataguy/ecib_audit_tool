"""
OBS-23: Negative Amounts in Numeric Fields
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

OBSERVATION_ID   = "OBS-23"
LABEL            = "Obs23-Negative-Amounts"
DESCRIPTION      = "Negative Amounts in Numeric Fields"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Flag negative values in any amount/numeric field."""
    label = "Obs23-Negative-Amounts"

    for rt, bkey in [
        ("I_LD", "INDIVIDUAL_BRWR_CODE"),
        ("C_LD", "CORPORATE_BRWR_CODE"),
        ("I_LW", "INDIVIDUAL_BRWR_CODE"),
        ("C_LW", "CORPORATE_BRWR_CODE"),
        ("I_LC", "INDIVIDUAL_BRWR_CODE"),
        ("C_LC", "CORPORATE_BRWR_CODE"),
    ]:
        if rt not in datasets:
            continue
        df = datasets[rt]
        amt_cols = [
            c
            for c in df.columns
            if any(
                k in c.upper()
                for k in (
                    "AMOUNT",
                    "_AMT",
                    "TOTAL_LIMIT",
                    "TOTAL_PRINCIPAL",
                    "TOTAL_MARKUP",
                    "BRWR_EQUITY",
                    "COLLATERAL_VALUE",
                    "FORCED_SALE",
                )
            )
        ]
        for col in amt_cols:
            if not _col(df, col):
                continue
            neg = df[df[col].notna() & (df[col] < 0)]
            exc.add_df(
                label,
                f"23-Negative {col}",
                "HIGH",
                rt,
                col,
                "",
                neg,
                bkey_col=bkey,
                detail=f"Negative value in {col} ({rt})",
            )

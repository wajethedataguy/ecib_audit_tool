"""
OBS-25: Unsecured Loan Limit Breach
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

OBSERVATION_ID   = "OBS-25"
LABEL            = "Obs25-Unsecured-Limit"
DESCRIPTION      = "Unsecured Loan Limit Breach"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """SBP: Unsecured corporate loan limit should not exceed PKR 499,999."""
    label = "Obs25-Unsecured-Limit"

    if "C_LD" in datasets:
        df = datasets["C_LD"]
        if _col(df, "SECURED") and _col(df, "TOTAL_LIMIT_AMOUNT"):
            breach = df[(df["SECURED"] == "U") & (df["TOTAL_LIMIT_AMOUNT"] > 499999)]
            exc.add_df(
                label,
                "25-Unsecured Corp Limit>499K",
                "HIGH",
                "C_LD",
                "TOTAL_LIMIT_AMOUNT",
                "SECURED",
                breach,
                bkey_col="CORPORATE_BRWR_CODE",
                detail="Unsecured corporate loan limit exceeds PKR 499,999 (SBP threshold)",
            )

    if "I_LD" in datasets:
        df = datasets["I_LD"]
        if _col(df, "SECURED") and _col(df, "TOTAL_LIMIT"):
            breach = df[(df["SECURED"] == "U") & (df["TOTAL_LIMIT"] > 499999)]
            exc.add_df(
                label,
                "25-Unsecured Ind Limit>499K",
                "HIGH",
                "I_LD",
                "TOTAL_LIMIT",
                "SECURED",
                breach,
                bkey_col="INDIVIDUAL_BRWR_CODE",
                detail="Unsecured individual loan limit exceeds PKR 499,999 (SBP threshold)",
            )

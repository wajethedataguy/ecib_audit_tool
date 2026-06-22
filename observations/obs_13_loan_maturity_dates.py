"""
OBS-13: Loan / Maturity Date Anomalies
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

OBSERVATION_ID   = "OBS-13"
LABEL            = "Obs13-Loan-Maturity-Dates"
DESCRIPTION      = "Loan / Maturity Date Anomalies"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    LOAN_DATE must not equal MATURITY_DATE — maturity must be after loan date.
    Also flag MATURITY_DATE < LOAN_DATE (already covered in data quality but
    keeping here as named observation).
    """
    label = "Obs13-LoanMaturityDate"

    for rt, bkey in [("I_LD", "INDIVIDUAL_BRWR_CODE"), ("C_LD", "CORPORATE_BRWR_CODE")]:
        if rt not in datasets:
            continue
        df = datasets[rt]
        if not (_col(df, "LOAN_DATE") and _col(df, "MATURITY_DATE")):
            continue

        # Equal dates
        eq = df[
            df["LOAN_DATE"].notna()
            & df["MATURITY_DATE"].notna()
            & (df["LOAN_DATE"] == df["MATURITY_DATE"])
        ]
        exc.add_df(
            label,
            "13-LoanDate=MaturityDate",
            "HIGH",
            rt,
            "LOAN_DATE",
            "MATURITY_DATE",
            eq,
            bkey_col=bkey,
            detail=f"LOAN_DATE equals MATURITY_DATE — same-day maturity ({rt})",
        )

        # Maturity before loan date
        before = df[
            df["LOAN_DATE"].notna()
            & df["MATURITY_DATE"].notna()
            & (df["MATURITY_DATE"] < df["LOAN_DATE"])
        ]
        exc.add_df(
            label,
            "13-MaturityDate<LoanDate",
            "HIGH",
            rt,
            "MATURITY_DATE",
            "LOAN_DATE",
            before,
            bkey_col=bkey,
            detail=f"MATURITY_DATE is before LOAN_DATE ({rt})",
        )

"""
OBS-26: Date Sequence Validation (Loan Lifecycle)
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

OBSERVATION_ID   = "OBS-26"
LABEL            = "Obs26-Date-Sequences"
DESCRIPTION      = "Date Sequence Validation (Loan Lifecycle)"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    CREDIT_RELATIONSHIP_DATE ≤ LOAN_DATE ≤ MATURITY_DATE
    DISBURSEMENT_DATE ≤ today, LOAN_DATE not future, DUE_SINCE > LOAN_DATE
    """
    label = "Obs26-Date-Sequences"
    today = pd.Timestamp.now()

    for rt, bkey in [("I_LD", "INDIVIDUAL_BRWR_CODE"), ("C_LD", "CORPORATE_BRWR_CODE")]:
        if rt not in datasets:
            continue
        df = datasets[rt]

        # LOAN_DATE future
        if _col(df, "LOAN_DATE"):
            future = df[df["LOAN_DATE"] > today]
            exc.add_df(
                label,
                f"26a-Future LOAN_DATE ({rt})",
                "HIGH",
                rt,
                "LOAN_DATE",
                "",
                future,
                bkey_col=bkey,
                detail=f"LOAN_DATE is a future date ({rt})",
            )

        # LOAN_DATE < CREDIT_RELATIONSHIP_DATE
        if _col(df, "LOAN_DATE") and _col(df, "CREDIT_RELATIONSHIP_DATE"):
            bad = df[
                df["LOAN_DATE"].notna()
                & df["CREDIT_RELATIONSHIP_DATE"].notna()
                & (df["LOAN_DATE"] < df["CREDIT_RELATIONSHIP_DATE"])
            ]
            exc.add_df(
                label,
                f"26b-LoanDate<RelDate ({rt})",
                "HIGH",
                rt,
                "LOAN_DATE",
                "CREDIT_RELATIONSHIP_DATE",
                bad,
                bkey_col=bkey,
                detail=f"LOAN_DATE is before CREDIT_RELATIONSHIP_DATE ({rt})",
            )

        # DISBURSEMENT_DATE future
        if _col(df, "DISBURSEMENT_DATE"):
            future_d = df[df["DISBURSEMENT_DATE"] > today]
            exc.add_df(
                label,
                f"26c-Future DISBURSEMENT ({rt})",
                "HIGH",
                rt,
                "DISBURSEMENT_DATE",
                "",
                future_d,
                bkey_col=bkey,
                detail=f"DISBURSEMENT_DATE is a future date ({rt})",
            )

        # DUE_SINCE < LOAN_DATE
        if _col(df, "DUE_SINCE") and _col(df, "LOAN_DATE"):
            bad = df[
                df["DUE_SINCE"].notna()
                & df["LOAN_DATE"].notna()
                & (df["DUE_SINCE"] < df["LOAN_DATE"])
            ]
            exc.add_df(
                label,
                f"26d-DueSince<LoanDate ({rt})",
                "HIGH",
                rt,
                "DUE_SINCE",
                "LOAN_DATE",
                bad,
                bkey_col=bkey,
                detail=f"DUE_SINCE is before LOAN_DATE ({rt})",
            )

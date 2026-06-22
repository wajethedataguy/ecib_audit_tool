"""
OBS-06: Duplicate Loan Account Numbers Across Borrowers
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

OBSERVATION_ID   = "OBS-06"
LABEL            = "Obs6-Duplicate-Loan-Accounts"
DESCRIPTION      = "Duplicate Loan Account Numbers Across Borrowers"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    LOAN_ACCOUNT_NO must be unique per borrower.
    Flag: same LOAN_ACCOUNT_NO associated with different INDIVIDUAL_BRWR_CODE
    within same BRANCH_CODE.
    """
    label = "Obs6-DuplicateLoanAccNo"

    if "I_LD" not in datasets:
        return
    df = datasets["I_LD"]
    bkey = "INDIVIDUAL_BRWR_CODE"

    if not (_col(df, "LOAN_ACCOUNT_NO") and _col(df, bkey) and _col(df, "BRANCH_CODE")):
        return

    # Same BRANCH_CODE + LOAN_ACCOUNT_NO → multiple distinct borrowers
    grp = (
        df.groupby(["BRANCH_CODE", "LOAN_ACCOUNT_NO"])[bkey]
        .nunique()
        .reset_index(name="DISTINCT_BORROWERS")
    )
    dups = grp[grp["DISTINCT_BORROWERS"] > 1]

    if not dups.empty:
        dup_detail = dups.merge(
            df[[bkey, "BRANCH_CODE", "LOAN_ACCOUNT_NO"]],
            on=["BRANCH_CODE", "LOAN_ACCOUNT_NO"],
        )
        exc.add_df(
            label,
            "6-Same LoanAccNo Multi Borrowers",
            "HIGH",
            "I_LD",
            "LOAN_ACCOUNT_NO",
            bkey,
            dup_detail,
            bkey_col=bkey,
            detail="Same LOAN_ACCOUNT_NO assigned to multiple borrowers within same branch",
        )

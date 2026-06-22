"""
OBS-32: Exact Duplicate Loan Records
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

OBSERVATION_ID   = "OBS-32"
LABEL            = "Obs32-Duplicate-Loans"
DESCRIPTION      = "Exact Duplicate Loan Records"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Same borrower+branch+loan_account_no appearing multiple times."""
    label = "Obs32-Duplicate-Loans"

    for rt, bkey in [("I_LD", "INDIVIDUAL_BRWR_CODE"), ("C_LD", "CORPORATE_BRWR_CODE")]:
        if rt not in datasets:
            continue
        df = datasets[rt]
        dup_cols = [
            c for c in [bkey, "BRANCH_CODE", "LOAN_ACCOUNT_NO"] if c in df.columns
        ]
        if len(dup_cols) < 3:
            continue
        dups = df[df.duplicated(dup_cols, keep=False)]
        exc.add_df(
            label,
            f"32-Duplicate Loan Record ({rt})",
            "CRITICAL",
            rt,
            "LOAN_ACCOUNT_NO",
            bkey,
            dups,
            bkey_col=bkey,
            detail=f"Duplicate record: same borrower+branch+loan_account ({rt})",
        )

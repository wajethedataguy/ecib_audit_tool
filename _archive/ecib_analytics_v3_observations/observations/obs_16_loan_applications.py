"""
OBS-16: Loan Application Data Issues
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

OBSERVATION_ID   = "OBS-16"
LABEL            = "Obs16-Loan-Applications"
DESCRIPTION      = "Loan Application Data Issues"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    a) AMOUNT = 0 in I_A (mandatory field)
    b) STATUS_DATE populated despite STATUS = 'R' (Rejected)
    c) STATUS_DATE before APPLICATION_DATE
    """
    label = "Obs16-LoanApplications"

    for rt, bkey in [("I_A", "INDIVIDUAL_BRWR_CODE"), ("C_A", "CORPORATE_BRWR_CODE")]:
        if rt not in datasets or datasets[rt].empty:
            continue
        df = datasets[rt]

        # 16a: AMOUNT = 0
        if _col(df, "AMOUNT"):
            zero_amt = df[df["AMOUNT"].fillna(0) == 0]
            exc.add_df(
                label,
                f"16a-LoanAmt=0 ({rt})",
                "HIGH",
                rt,
                "AMOUNT",
                "",
                zero_amt,
                bkey_col=bkey,
                branch_col=None,
                detail=f"Loan application AMOUNT is 0 (mandatory field) ({rt})",
            )

        # 16b: STATUS_DATE on Rejected applications
        if _col(df, "STATUS") and _col(df, "STATUS_DATE"):
            rejected_dated = df[
                (df["STATUS"].astype(str) == "R") & df["STATUS_DATE"].notna()
            ]
            exc.add_df(
                label,
                f"16b-StatusDate on Rejected ({rt})",
                "HIGH",
                rt,
                "STATUS",
                "STATUS_DATE",
                rejected_dated,
                bkey_col=bkey,
                branch_col=None,
                detail=f"STATUS_DATE populated for rejected application (STATUS='R') ({rt})",
            )

        # 16c: STATUS_DATE before APPLICATION_DATE
        if _col(df, "STATUS_DATE") and _col(df, "APPLICATION_DATE"):
            before = df[
                df["STATUS_DATE"].notna()
                & df["APPLICATION_DATE"].notna()
                & (df["STATUS_DATE"] < df["APPLICATION_DATE"])
            ]
            exc.add_df(
                label,
                f"16c-StatusDate<ApplicationDate ({rt})",
                "HIGH",
                rt,
                "STATUS_DATE",
                "APPLICATION_DATE",
                before,
                bkey_col=bkey,
                branch_col=None,
                detail=f"STATUS_DATE is before APPLICATION_DATE ({rt})",
            )

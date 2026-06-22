"""
OBS-08: Corporate Loan Collateral Dataset Omitted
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

OBSERVATION_ID   = "OBS-08"
LABEL            = "Obs8-CLC-Omission"
DESCRIPTION      = "Corporate Loan Collateral Dataset Omitted"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    Flag if C_LC dataset is entirely absent from submission.
    Flag if C_LC exists in C_LD (secured loans exist) but C_LC has no records.
    """
    label = "Obs8-CLC-Omission"

    if "C_LC" not in datasets or datasets["C_LC"].empty:
        exc.add(
            "Obs8-CLC-Omission",
            "C_LC Dataset Absent",
            "CRITICAL",
            "C_LC",
            "ALL",
            "",
            "",
            "",
            "",
            "C_LC (Corporate Loan Collateral) dataset entirely absent from submission",
        )
        return

    # Secondary check: secured corporate loans exist but no matching collateral
    if "C_LD" in datasets:
        ld = datasets["C_LD"]
        lc = datasets["C_LC"]
        if _col(ld, "SECURED"):
            secured_loans = set(
                zip(
                    ld[ld["SECURED"] == "S"]["CORPORATE_BRWR_CODE"].dropna(),
                    ld[ld["SECURED"] == "S"]["LOAN_ACCOUNT_NO"].dropna(),
                )
            )
            coll_loans = set(
                zip(lc["CORPORATE_BRWR_CODE"].dropna(), lc["LOAN_ACCOUNT_NO"].dropna())
            )
            no_coll = secured_loans - coll_loans
            if no_coll:
                no_coll_df = pd.DataFrame(
                    no_coll, columns=["CORPORATE_BRWR_CODE", "LOAN_ACCOUNT_NO"]
                )
                exc.add_df(
                    label,
                    "8-Secured Corp Loan No Collateral",
                    "HIGH",
                    "C_LD/C_LC",
                    "SECURED",
                    "COLLATERAL_VALUE_AMOUNT",
                    no_coll_df,
                    bkey_col="CORPORATE_BRWR_CODE",
                    branch_col=None,
                    detail="Secured corporate loan exists in C_LD with no matching C_LC record",
                )

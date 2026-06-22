"""
OBS-15: Interim Profile Update Anomalies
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

OBSERVATION_ID   = "OBS-15"
LABEL            = "Obs15-Interim-Updates"
DESCRIPTION      = "Interim Profile Update Anomalies"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    SBP requires interim update within 3 working days of overdue clearance.
    Proxy detection: DUE_SINCE exists and LOAN_PAID_IN_FULL = 'Y'
    but LAST_PAYMENT_DATE is far from AS_OF_DATE — suggests delayed update.
    Cross-month: borrower had DUE_SINCE in month N but no update in month N+1.
    """
    label = "Obs15-InterimUpdates"

    if "I_LD" not in datasets:
        return
    df = datasets["I_LD"]
    bkey = "INDIVIDUAL_BRWR_CODE"

    # Flag: Paid in full but DUE_SINCE still populated
    if _col(df, "LOAN_PAID_IN_FULL") and _col(df, "DUE_SINCE"):
        paid_still_due = df[
            (df["LOAN_PAID_IN_FULL"].astype(str).str.upper() == "Y")
            & df["DUE_SINCE"].notna()
        ]
        exc.add_df(
            label,
            "15-Paid-Full But DUE_SINCE Populated",
            "HIGH",
            "I_LD",
            "LOAN_PAID_IN_FULL",
            "DUE_SINCE",
            paid_still_due,
            bkey_col=bkey,
            detail="Loan marked PAID_IN_FULL but DUE_SINCE still populated — interim update not cleared",
        )

    # Flag: LAST_PAYMENT_DATE > 3 working days before reporting date
    # with DUE_SINCE still active (proxy for delayed clearance)
    if _col(df, "LAST_PAYMENT_DATE") and _col(df, "DUE_SINCE"):
        df2 = df[df["DUE_SINCE"].notna() & df["LAST_PAYMENT_DATE"].notna()].copy()
        if not df2.empty:
            df2["_days_since_payment"] = (
                pd.Timestamp.now() - df2["LAST_PAYMENT_DATE"]
            ).dt.days
            late_update = df2[df2["_days_since_payment"] > 5]  # > 5 calendar days
            exc.add_df(
                label,
                "15-Possible Delayed Interim Update",
                "MEDIUM",
                "I_LD",
                "LAST_PAYMENT_DATE",
                "DUE_SINCE",
                late_update,
                bkey_col=bkey,
                detail="LAST_PAYMENT_DATE > 5 days ago but DUE_SINCE still active — possible delayed interim update",
            )

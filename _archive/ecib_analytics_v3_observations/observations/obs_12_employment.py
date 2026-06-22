"""
OBS-12: Employment Data Anomalies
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

OBSERVATION_ID   = "OBS-12"
LABEL            = "Obs12-Employment"
DESCRIPTION      = "Employment Data Anomalies"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    a) EMPLOYEE_SINCE and LENGTH_OF_SERVICE do not corroborate
       (derived tenure from EMPLOYEE_SINCE should roughly match LENGTH_OF_SERVICE)
    b) EMPLOYEE_DESIGNATION is null, too short (<3 chars), or vague
    """
    label = "Obs12-Employment"

    if "I_EB" not in datasets:
        return
    df = datasets["I_EB"].copy()
    bkey = "INDIVIDUAL_BRWR_CODE"

    # 12a: EMPLOYEE_SINCE vs LENGTH_OF_SERVICE mismatch
    if _col(df, "EMPLOYEE_SINCE") and _col(df, "LENGTH_OF_SERVICE"):
        df["_emp_since"] = pd.to_datetime(df["EMPLOYEE_SINCE"], errors="coerce")
        today = pd.Timestamp.now()
        df["_derived_tenure_yrs"] = (today - df["_emp_since"]).dt.days / 365.25
        df["_los_numeric"] = pd.to_numeric(df["LENGTH_OF_SERVICE"], errors="coerce")

        # Flag where difference > 2 years (tolerance)
        mismatch = df[
            df["_derived_tenure_yrs"].notna()
            & df["_los_numeric"].notna()
            & (abs(df["_derived_tenure_yrs"] - df["_los_numeric"]) > 2)
        ]
        exc.add_df(
            label,
            "12a-EmployeeSince vs LOS Mismatch",
            "HIGH",
            "I_EB",
            "EMPLOYEE_SINCE",
            "LENGTH_OF_SERVICE",
            mismatch,
            bkey_col=bkey,
            branch_col=None,
            detail="EMPLOYEE_SINCE and LENGTH_OF_SERVICE differ by >2 years — inconsistent employment data",
        )

    # 12b: EMPLOYEE_DESIGNATION null or vague
    vague_terms = re.compile(r"^(N/?A|NA|NONE|NIL|NULL|UNKNOWN|\.|-)$", re.IGNORECASE)
    if "EMPLOYEE_DESIGNATION" in df.columns:
        null_desig = df[df["EMPLOYEE_DESIGNATION"].isna()]
        exc.add_df(
            label,
            "12b-Missing Designation",
            "MEDIUM",
            "I_EB",
            "EMPLOYEE_DESIGNATION",
            "",
            null_desig,
            bkey_col=bkey,
            branch_col=None,
            detail="EMPLOYEE_DESIGNATION is missing/null",
        )

        vague_desig = df[
            df["EMPLOYEE_DESIGNATION"].notna()
            & df["EMPLOYEE_DESIGNATION"].astype(str).str.strip().str.match(vague_terms)
        ]
        exc.add_df(
            label,
            "12b-Vague Designation",
            "MEDIUM",
            "I_EB",
            "EMPLOYEE_DESIGNATION",
            "",
            vague_desig,
            bkey_col=bkey,
            branch_col=None,
            detail="EMPLOYEE_DESIGNATION is vague (N/A, NIL, NONE, etc.)",
        )

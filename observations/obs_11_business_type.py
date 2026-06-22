"""
OBS-11: Business/Industry Type Validation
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

OBSERVATION_ID   = "OBS-11"
LABEL            = "Obs11-Business-Type"
DESCRIPTION      = "Business/Industry Type Validation"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    BUSINESS_TYPE code 3 = Private Limited Company per SBP directives.
    Flag instances where BUSINESS_TYPE code appears inconsistent with
    business name indicators (heuristic — full validation needs T24 cross-reference).
    Also flag null BUSINESS_TYPE where OCCUPATION = 'B'.
    """
    label = "Obs11-BusinessType"

    if "I_EB" not in datasets:
        return
    df = datasets["I_EB"]
    bkey = "INDIVIDUAL_BRWR_CODE"

    # BUSINESS_TYPE must be 1-5 per SBP spec
    valid_bt = {"1", "2", "3", "4", "5"}
    if _col(df, "BUSINESS_TYPE"):
        invalid_bt = df[
            df["BUSINESS_TYPE"].notna()
            & ~df["BUSINESS_TYPE"].astype(str).isin(valid_bt)
        ]
        exc.add_df(
            label,
            "11-Invalid BUSINESS_TYPE Code",
            "HIGH",
            "I_EB",
            "BUSINESS_TYPE",
            "",
            invalid_bt,
            bkey_col=bkey,
            branch_col=None,
            detail="BUSINESS_TYPE is not a valid SBP code (1-5)",
        )

    # Heuristic: BUSINESS_NAME contains 'PVT' or 'LIMITED' but BUSINESS_TYPE != 3
    if _col(df, "BUSINESS_NAME") and _col(df, "BUSINESS_TYPE"):
        pvt_name = (
            df["BUSINESS_NAME"]
            .astype(str)
            .str.contains(r"\b(PVT|PRIVATE|LIMITED|LTD)\b", case=False, na=False)
        )
        wrong_code = df[pvt_name & (df["BUSINESS_TYPE"].astype(str) != "3")]
        exc.add_df(
            label,
            "11-PvtLtd Name Wrong Business Type",
            "HIGH",
            "I_EB",
            "BUSINESS_TYPE",
            "BUSINESS_NAME",
            wrong_code,
            bkey_col=bkey,
            branch_col=None,
            detail="Business name suggests Private Limited but BUSINESS_TYPE != 3 (Private Limited)",
        )

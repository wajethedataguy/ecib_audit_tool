"""
OBS-27: Mandatory Field Completeness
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

OBSERVATION_ID   = "OBS-27"
LABEL            = "Obs27-Mandatory-Fields"
DESCRIPTION      = "Mandatory Field Completeness"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Check mandatory fields across all key datasets per SBP specs."""
    label = "Obs27-Mandatory-Fields"

    mandatory_map = {
        "I_P": [
            "INDIVIDUAL_BRWR_CODE",
            "NAME",
            "BORROWER_TYPE",
            "CREDIT_RELATIONSHIP_DATE",
            "PROFILE_LAST_UPDATE_DATE",
        ],
        "I_LD": [
            "INDIVIDUAL_BRWR_CODE",
            "BRANCH_CODE",
            "LOAN_ACCOUNT_NO",
            "PRODUCT_CODE",
            "LOAN_DATE",
            "LOAN_TYPE",
            "MATURITY_DATE",
            "SECURED",
            "TOTAL_LIMIT",
            "FINANCIAL_MODE",
            "LOAN_PAID_IN_FULL",
        ],
        "C_P": [
            "CORPORATE_BRWR_CODE",
            "NAME",
            "BORROWER_TYPE",
            "BUSINESS_CODE",
            "CREDIT_RELATIONSHIP_DATE",
        ],
        "C_LD": [
            "CORPORATE_BRWR_CODE",
            "BRANCH_CODE",
            "LOAN_ACCOUNT_NO",
            "PRODUCT_CODE",
            "LOAN_DATE",
            "NATURE_OF_FACILITY",
            "MATURITY_DATE",
            "SECURED",
            "TOTAL_LIMIT_AMOUNT",
            "FINANCIAL_MODE",
        ],
        "I_LW": [
            "INDIVIDUAL_BRWR_CODE",
            "BRANCH_CODE",
            "LOAN_ACCOUNT_NO",
            "WRITEOFF_TYPE",
            "WRITEOFF_CATAGORY",
        ],
        "C_LW": [
            "CORPORATE_BRWR_CODE",
            "BRANCH_CODE",
            "LOAN_ACCOUNT_NO",
            "WRITEOFF_TYPE",
            "WRITEOFF_CATEGORY",
        ],
        "B": ["BRANCH_CODE", "BRANCH_DESCRIPTION", "BRANCH_ADDRESS", "BRANCH_PHONE"],
    }

    bkey_map = {
        "I_P": "INDIVIDUAL_BRWR_CODE",
        "I_LD": "INDIVIDUAL_BRWR_CODE",
        "I_LW": "INDIVIDUAL_BRWR_CODE",
        "C_P": "CORPORATE_BRWR_CODE",
        "C_LD": "CORPORATE_BRWR_CODE",
        "C_LW": "CORPORATE_BRWR_CODE",
        "B": "BRANCH_CODE",
    }

    for rt, fields in mandatory_map.items():
        if rt not in datasets:
            continue
        df = datasets[rt]
        bkey = bkey_map.get(rt)
        for fld in fields:
            if fld not in df.columns:
                exc.add(
                    label,
                    f"27-Schema Missing {fld}",
                    "MEDIUM",
                    rt,
                    fld,
                    "",
                    "",
                    "",
                    "",
                    f"Expected mandatory field {fld} not in dataset columns ({rt})",
                )
                continue
            missing = df[df[fld].isna()]
            if not missing.empty:
                exc.add_df(
                    label,
                    f"27-Missing {fld} ({rt})",
                    "HIGH",
                    rt,
                    fld,
                    "",
                    missing,
                    bkey_col=bkey,
                    branch_col=None,
                    detail=f"Mandatory field {fld} is null/empty ({rt})",
                )

"""
OBS-31: Unsecured Loans with Collateral Records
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

OBSERVATION_ID   = "OBS-31"
LABEL            = "Obs31-Unsecured-With-Collateral"
DESCRIPTION      = "Unsecured Loans with Collateral Records"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Loan marked Unsecured but has collateral records — contradictory."""
    label = "Obs31-Unsecured-Collateral"

    for ld_rt, lc_rt, bkey in [
        ("I_LD", "I_LC", "INDIVIDUAL_BRWR_CODE"),
        ("C_LD", "C_LC", "CORPORATE_BRWR_CODE"),
    ]:
        if ld_rt not in datasets or lc_rt not in datasets:
            continue
        ld = datasets[ld_rt]
        lc = datasets[lc_rt]
        if not _col(ld, "SECURED"):
            continue
        unsec_keys = set(
            zip(
                ld[ld["SECURED"] == "U"][bkey].dropna(),
                ld[ld["SECURED"] == "U"]["LOAN_ACCOUNT_NO"].dropna(),
            )
        )
        if not unsec_keys:
            continue
        coll_keys = set(zip(lc[bkey].dropna(), lc["LOAN_ACCOUNT_NO"].dropna()))
        conflict = unsec_keys & coll_keys
        if conflict:
            cdf = pd.DataFrame(conflict, columns=[bkey, "LOAN_ACCOUNT_NO"])
            exc.add_df(
                label,
                f"31-Unsecured+Collateral ({ld_rt})",
                "HIGH",
                lc_rt,
                "SECURED",
                "COLLATERAL_VALUE_AMOUNT",
                cdf,
                bkey_col=bkey,
                branch_col=None,
                detail=f"Loan marked Unsecured but has collateral records in {lc_rt}",
            )

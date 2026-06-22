"""
OBS-21: CNIC Format, Duplicates and Missing Identity Keys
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

OBSERVATION_ID   = "OBS-21"
LABEL            = "Obs21-CNIC-Integrity"
DESCRIPTION      = "CNIC Format, Duplicates and Missing Identity Keys"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """CNIC format validation, duplicates, missing identity keys."""
    label = "Obs21-CNIC-Integrity"
    if "I_P" not in datasets:
        return
    df = datasets["I_P"]
    bkey = "INDIVIDUAL_BRWR_CODE"

    # 21a: CNIC format XXXXX-XXXXXXX-X
    if _col(df, "CNIC"):
        has_cnic = df[df["CNIC"].notna()]
        bad_fmt = has_cnic[~has_cnic["CNIC"].astype(str).str.match(r"^\d{5}-\d{7}-\d$")]
        exc.add_df(
            label,
            "21a-Invalid CNIC Format",
            "HIGH",
            "I_P",
            "CNIC",
            "",
            bad_fmt,
            bkey_col=bkey,
            branch_col=None,
            detail="CNIC does not match format XXXXX-XXXXXXX-X",
        )

        # 21b: Duplicate CNIC
        dup = has_cnic[has_cnic.duplicated("CNIC", keep=False)]
        exc.add_df(
            label,
            "21b-Duplicate CNIC",
            "CRITICAL",
            "I_P",
            "CNIC",
            bkey,
            dup,
            bkey_col=bkey,
            branch_col=None,
            detail="Same CNIC mapped to multiple borrower records",
        )

    # 21c: No identity key at all
    id_cols = [
        c for c in ["CNIC", "NICOP", "NIC_OLD", "PASSPORT_NO", "POC"] if c in df.columns
    ]
    if id_cols:
        no_id = df[df[id_cols].isna().all(axis=1)]
        exc.add_df(
            label,
            "21c-No Identity Key",
            "CRITICAL",
            "I_P",
            "IDENTITY_KEY",
            "",
            no_id,
            bkey_col=bkey,
            branch_col=None,
            detail="No identity key (CNIC/NICOP/NIC_OLD/Passport/POC) provided",
        )

    # 21d: CNIC > 2005-01-26 mandatory
    if _col(df, "CNIC") and _col(df, "CREDIT_RELATIONSHIP_DATE"):
        cutoff = pd.Timestamp("2005-01-26")
        missing = df[(df["CREDIT_RELATIONSHIP_DATE"] > cutoff) & df["CNIC"].isna()]
        exc.add_df(
            label,
            "21d-CNIC Missing Post-2005",
            "HIGH",
            "I_P",
            "CNIC",
            "CREDIT_RELATIONSHIP_DATE",
            missing,
            bkey_col=bkey,
            branch_col=None,
            detail="CNIC mandatory for relationship date after 26-Jan-2005 but missing",
        )

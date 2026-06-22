"""
OBS-10: Anomalies in Branch Details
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

OBSERVATION_ID   = "OBS-10"
LABEL            = "Obs10-Branch"
DESCRIPTION      = "Anomalies in Branch Details"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    a) ZONE_DESCRIPTION does not align with BRANCH_ADDRESS city (Karachi branch in Punjab zone)
    b) BRANCH_PHONE missing or is a UAN (111-xxx-xxx pattern)
    """
    label = "Obs10-Branch"

    if "B" not in datasets or datasets["B"].empty:
        exc.add(
            "Obs10-Branch",
            "B Dataset Absent",
            "MEDIUM",
            "B",
            "ALL",
            "",
            "",
            "",
            "",
            "Branch Details (B) dataset absent from submission",
        )
        return

    df = datasets["B"]

    # 10a: ZONE_DESCRIPTION missing (mandatory)
    if "ZONE_DESCRIPTION" in df.columns:
        missing_zone = df[df["ZONE_DESCRIPTION"].isna()]
        exc.add_df(
            label,
            "10a-Missing ZONE_DESCRIPTION",
            "HIGH",
            "B",
            "ZONE_DESCRIPTION",
            "",
            missing_zone,
            bkey_col=None,
            branch_col="BRANCH_CODE",
            loan_col=None,
            detail="ZONE_DESCRIPTION is mandatory but missing",
        )

        # Geo-mismatch heuristic: BRANCH_ADDRESS contains Karachi/Sindh but zone says Punjab
        if _col(df, "BRANCH_ADDRESS"):
            karachi_in_addr = (
                df["BRANCH_ADDRESS"]
                .astype(str)
                .str.contains(
                    r"\b(Karachi|Sindh|Hyderabad|Sukkur)\b", case=False, na=False
                )
            )
            punjab_in_zone = (
                df["ZONE_DESCRIPTION"]
                .astype(str)
                .str.contains(
                    r"\b(Punjab|Lahore|Faisalabad|Multan|Rawalpindi)\b",
                    case=False,
                    na=False,
                )
            )
            mismatch = df[karachi_in_addr & punjab_in_zone]
            exc.add_df(
                label,
                "10a-Zone-Address Mismatch",
                "HIGH",
                "B",
                "ZONE_DESCRIPTION",
                "BRANCH_ADDRESS",
                mismatch,
                bkey_col=None,
                branch_col="BRANCH_CODE",
                loan_col=None,
                detail="Branch address suggests Karachi/Sindh but ZONE_DESCRIPTION indicates Punjab",
            )

    # 10b: BRANCH_PHONE missing or is UAN (111-xxx-xxx or starts with 111)
    if "BRANCH_PHONE" in df.columns:
        missing_phone = df[df["BRANCH_PHONE"].isna()]
        exc.add_df(
            label,
            "10b-Missing BRANCH_PHONE",
            "HIGH",
            "B",
            "BRANCH_PHONE",
            "",
            missing_phone,
            bkey_col=None,
            branch_col="BRANCH_CODE",
            loan_col=None,
            detail="BRANCH_PHONE is mandatory but not submitted",
        )

        uan_pattern = (
            df["BRANCH_PHONE"]
            .astype(str)
            .str.match(r"^(111|0800|021111|111\d{6})", na=False)
        )
        uan_entries = df[df["BRANCH_PHONE"].notna() & uan_pattern]
        exc.add_df(
            label,
            "10b-UAN as Branch Phone",
            "MEDIUM",
            "B",
            "BRANCH_PHONE",
            "",
            uan_entries,
            bkey_col=None,
            branch_col="BRANCH_CODE",
            loan_col=None,
            detail="BRANCH_PHONE appears to be a UAN/central number, not a branch-specific number",
        )

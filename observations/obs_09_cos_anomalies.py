"""
OBS-09: Anomalies in C_OS (Owners/Shareholders)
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

OBSERVATION_ID   = "OBS-09"
LABEL            = "Obs9-COS-Anomalies"
DESCRIPTION      = "Anomalies in C_OS (Owners/Shareholders)"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    a) OWNER_TYPE = 'I' (individual) but looks like juridical entity (has CUIN/RegNo)
    b) OWNER_FATHER_NAME contains corporate-style names (heuristic)
    c) CNIC/NICOP/Passport entered for owners marked as corporate (OWNER_TYPE = 'C')
    """
    label = "Obs9-COS-Anomalies"

    if "C_OS" not in datasets:
        return
    df = datasets["C_OS"]
    bkey = "CORPORATE_BRWR_CODE"

    # 9a: OWNER_TYPE = 'I' but has CUIN or Registration No (should be 'C')
    if _col(df, "OWNER_TYPE"):
        # Marked as individual but has juridical identifiers
        if _col(df, "OWNER_CUIN") or _col(df, "OWNER_REGISTRATION_NO"):
            has_juridical = (
                (
                    df["OWNER_CUIN"].notna()
                    | df.get("OWNER_REGISTRATION_NO", pd.Series(dtype=object)).notna()
                )
                if "OWNER_CUIN" in df.columns
                else df.get("OWNER_REGISTRATION_NO", pd.Series(dtype=object)).notna()
            )
            wrong_type = df[(df["OWNER_TYPE"] == "I") & has_juridical]
            exc.add_df(
                label,
                "9a-Individual marked Corporate Entity",
                "HIGH",
                "C_OS",
                "OWNER_TYPE",
                "OWNER_CUIN",
                wrong_type,
                bkey_col=bkey,
                branch_col=None,
                detail="OWNER_TYPE='I' (natural person) but CUIN/RegistrationNo present — should be 'C'",
            )

    # 9b: OWNER_FATHER_NAME contains typical corporate suffixes
    corp_keywords = re.compile(
        r"\b(LIMITED|LTD|PRIVATE|PVT|CORPORATION|CORP|INDUSTRIES|"
        r"HOLDINGS|ASSOCIATES|ENTERPRISES|COMPANY|CO\.)\b",
        re.IGNORECASE,
    )
    if _col(df, "OWNER_FATHER_NAME"):
        corp_in_father = df[
            df["OWNER_FATHER_NAME"].astype(str).str.contains(corp_keywords, na=False)
        ]
        exc.add_df(
            label,
            "9b-Corporate Name in Father Name",
            "HIGH",
            "C_OS",
            "OWNER_FATHER_NAME",
            "OWNER_TYPE",
            corp_in_father,
            bkey_col=bkey,
            branch_col=None,
            detail="OWNER_FATHER_NAME contains corporate entity keywords — likely wrong field entry",
        )

    # 9c: CNIC/NICOP/Passport entered for corporate owners
    id_cols = [
        c
        for c in ["OWNER_CNIC", "OWNER_NICOP", "OWNER_NIC_OLD", "OWNER_PASSPORT_NO"]
        if c in df.columns
    ]
    if id_cols and _col(df, "OWNER_TYPE"):
        corp_owners = df[df["OWNER_TYPE"] == "C"]
        has_id = corp_owners[id_cols].notna().any(axis=1)
        exc.add_df(
            label,
            "9c-CNIC for Corporate Owner",
            "HIGH",
            "C_OS",
            "OWNER_TYPE",
            "OWNER_CNIC",
            corp_owners[has_id],
            bkey_col=bkey,
            branch_col=None,
            detail="CNIC/NICOP/Passport entered for owner marked as corporate (OWNER_TYPE='C')",
        )

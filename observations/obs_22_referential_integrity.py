"""
OBS-22: Referential Integrity Across Datasets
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

OBSERVATION_ID   = "OBS-22"
LABEL            = "Obs22-Referential-Integrity"
DESCRIPTION      = "Referential Integrity Across Datasets"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Cross-dataset foreign key validation."""
    label = "Obs22-Referential-Integrity"

    # I_LD → I_P
    for child_rt, parent_rt, child_key, parent_key in [
        ("I_LD", "I_P", "INDIVIDUAL_BRWR_CODE", "INDIVIDUAL_BRWR_CODE"),
        ("I_LW", "I_LD", "INDIVIDUAL_BRWR_CODE", "INDIVIDUAL_BRWR_CODE"),
        ("I_LC", "I_LD", "INDIVIDUAL_BRWR_CODE", "INDIVIDUAL_BRWR_CODE"),
        ("I_CB", "I_P", "INDIVIDUAL_BRWR_CODE", "INDIVIDUAL_BRWR_CODE"),
        ("I_EB", "I_P", "INDIVIDUAL_BRWR_CODE", "INDIVIDUAL_BRWR_CODE"),
        ("C_LD", "C_P", "CORPORATE_BRWR_CODE", "CORPORATE_BRWR_CODE"),
        ("C_LW", "C_LD", "CORPORATE_BRWR_CODE", "CORPORATE_BRWR_CODE"),
        ("C_LC", "C_LD", "CORPORATE_BRWR_CODE", "CORPORATE_BRWR_CODE"),
        ("C_D", "C_P", "CORPORATE_BRWR_CODE", "CORPORATE_BRWR_CODE"),
        ("C_OS", "C_P", "CORPORATE_BRWR_CODE", "CORPORATE_BRWR_CODE"),
        ("C_OGC", "C_P", "CORPORATE_BRWR_CODE", "CORPORATE_BRWR_CODE"),
    ]:
        if child_rt not in datasets or parent_rt not in datasets:
            continue
        child = datasets[child_rt]
        parent = datasets[parent_rt]
        if child_key not in child.columns or parent_key not in parent.columns:
            continue
        valid_keys = set(parent[parent_key].dropna().astype(str))
        orphan = child[
            ~child[child_key].astype(str).isin(valid_keys) & child[child_key].notna()
        ]
        exc.add_df(
            label,
            f"22-Orphan {child_rt}→{parent_rt}",
            "CRITICAL",
            child_rt,
            child_key,
            "",
            orphan,
            bkey_col=child_key,
            branch_col=None,
            detail=f"{child_rt} record references {parent_rt} key not found in {parent_rt}",
        )

"""
OBS-28: Invalid Code Values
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

OBSERVATION_ID   = "OBS-28"
LABEL            = "Obs28-Invalid-Codes"
DESCRIPTION      = "Invalid Code Values"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Flag values not conforming to SBP annexure codes."""
    label = "Obs28-Invalid-Codes"

    code_checks = [
        ("I_LD", "INDIVIDUAL_BRWR_CODE", "SECURED", {"S", "U"}),
        ("I_LD", "INDIVIDUAL_BRWR_CODE", "LOAN_CLASS", {"R", "O", "S", "D", "L"}),
        ("I_LD", "INDIVIDUAL_BRWR_CODE", "INTEREST_RATE_TYPE", {"F", "L"}),
        ("I_LD", "INDIVIDUAL_BRWR_CODE", "CLASSIFICATION_LOAN_TYPE", {"S", "O"}),
        ("I_LD", "INDIVIDUAL_BRWR_CODE", "FINANCIAL_MODE", {"1", "2"}),
        ("I_LD", "INDIVIDUAL_BRWR_CODE", "LOAN_TYPE", {"T", "E"}),
        (
            "I_LD",
            "INDIVIDUAL_BRWR_CODE",
            "PERIODICITY_OF_PAYMENT",
            {"M", "Q", "S", "A", "O"},
        ),
        ("C_LD", "CORPORATE_BRWR_CODE", "SECURED", {"S", "U"}),
        ("C_LD", "CORPORATE_BRWR_CODE", "LOAN_CLASS", {"R", "O", "S", "D", "L"}),
        ("C_LD", "CORPORATE_BRWR_CODE", "NATURE_OF_FACILITY", {"F", "N"}),
        ("C_LD", "CORPORATE_BRWR_CODE", "INTEREST_RATE_TYPE", {"F", "L"}),
        ("C_LD", "CORPORATE_BRWR_CODE", "LOAN_CLASSIFICATION_TYPE", {"S", "O"}),
        ("C_LD", "CORPORATE_BRWR_CODE", "FINANCIAL_MODE", {"1", "2"}),
        ("I_LW", "INDIVIDUAL_BRWR_CODE", "WRITEOFF_TYPE", {"F", "S"}),
        ("I_LW", "INDIVIDUAL_BRWR_CODE", "WRITEOFF_CATAGORY", {"1", "2"}),
        ("C_LW", "CORPORATE_BRWR_CODE", "WRITEOFF_TYPE", {"F", "S"}),
        ("C_LW", "CORPORATE_BRWR_CODE", "WRITEOFF_CATEGORY", {"1", "2"}),
        ("C_D", "CORPORATE_BRWR_CODE", "TYPE_OF_DIRECTOR", {"E", "N", "T"}),
    ]

    for rt, bkey, field, valid in code_checks:
        if rt not in datasets:
            continue
        df = datasets[rt]
        if not _col(df, field):
            continue
        non_null = df[df[field].notna()]
        invalid = non_null[~non_null[field].astype(str).str.strip().isin(valid)]
        exc.add_df(
            label,
            f"28-Invalid {field} ({rt})",
            "HIGH",
            rt,
            field,
            "",
            invalid,
            bkey_col=bkey,
            detail=f"Invalid {field} — expected {sorted(valid)} ({rt})",
        )

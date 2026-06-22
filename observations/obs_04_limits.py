"""
OBS-04: Discrepancies in Borrower Limit Reporting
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

OBSERVATION_ID   = "OBS-04"
LABEL            = "Obs4-Limits"
DESCRIPTION      = "Discrepancies in Borrower Limit Reporting"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    a) TOTAL_LIMIT = 1 despite non-zero principal (Individual)
    b) Limit not reported in subsequent month (cross-month)
    c) TOTAL_LIMIT < TOTAL_PRINCIPAL_OUTSTANDING (both segments)
    """
    label = "Obs4-Limits"

    # --- Individual ---
    if "I_LD" in datasets:
        df = datasets["I_LD"]
        bkey = "INDIVIDUAL_BRWR_CODE"
        limit_col = "TOTAL_LIMIT"
        prin_col = "TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT"

        # 4a: Limit = 1 with non-zero principal
        if _col(df, limit_col) and _col(df, prin_col):
            mask_a = (df[limit_col] == 1) & (df[prin_col] > 0)
            exc.add_df(
                label,
                "4a-Limit=1 (Ind)",
                "HIGH",
                "I_LD",
                limit_col,
                prin_col,
                df[mask_a],
                bkey_col=bkey,
                detail="TOTAL_LIMIT reported as '1' despite non-zero principal outstanding (Individual)",
            )

            # 4c: Limit < Principal
            mask_c = (
                df[limit_col].notna()
                & df[prin_col].notna()
                & (df[limit_col] < df[prin_col])
            )
            exc.add_df(
                label,
                "4c-Limit<Principal (Ind)",
                "HIGH",
                "I_LD",
                limit_col,
                prin_col,
                df[mask_c],
                bkey_col=bkey,
                detail="TOTAL_LIMIT is less than TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT (Individual)",
            )

    # --- Corporate ---
    if "C_LD" in datasets:
        df = datasets["C_LD"]
        bkey = "CORPORATE_BRWR_CODE"
        limit_col = "TOTAL_LIMIT_AMOUNT"
        prin_col = "TOTAL_PRINCIPAL_AMOUNT"

        if _col(df, limit_col) and _col(df, prin_col):
            mask_c = (
                df[limit_col].notna()
                & df[prin_col].notna()
                & (df[limit_col] < df[prin_col])
            )
            exc.add_df(
                label,
                "4c-Limit<Principal (Corp)",
                "HIGH",
                "C_LD",
                limit_col,
                prin_col,
                df[mask_c],
                bkey_col=bkey,
                detail="TOTAL_LIMIT_AMOUNT is less than TOTAL_PRINCIPAL_AMOUNT (Corporate)",
            )

    # 4b: Cross-month limit disappearance
    if months_data and len(months_data) > 1:
        month_keys = sorted(months_data.keys())
        for i in range(len(month_keys) - 1):
            m_cur, m_next = month_keys[i], month_keys[i + 1]
            for rt, bkey, lim in [
                ("I_LD", "INDIVIDUAL_BRWR_CODE", "TOTAL_LIMIT"),
                ("C_LD", "CORPORATE_BRWR_CODE", "TOTAL_LIMIT_AMOUNT"),
            ]:
                ds_c = months_data[m_cur]
                ds_n = months_data[m_next]
                if rt not in ds_c or rt not in ds_n:
                    continue
                c_df = ds_c[rt]
                n_df = ds_n[rt]
                if not _col(c_df, lim) or not _col(n_df, lim):
                    continue
                cur_loans = set(c_df[c_df[lim].notna()]["LOAN_ACCOUNT_NO"].dropna())
                next_loans = set(n_df[n_df[lim].notna()]["LOAN_ACCOUNT_NO"].dropna())
                dropped = cur_loans - next_loans
                if dropped:
                    drop_df = pd.DataFrame({"LOAN_ACCOUNT_NO": list(dropped)})
                    exc.add_df(
                        label,
                        f"4b-Limit Dropped ({m_cur}→{m_next})",
                        "HIGH",
                        rt,
                        lim,
                        "",
                        drop_df,
                        bkey_col=None,
                        branch_col=None,
                        detail=f"Loan with limit in {m_cur} not present in {m_next}",
                    )

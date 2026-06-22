"""
OBS-03: Collateral Value Anomalies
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

OBSERVATION_ID   = "OBS-03"
LABEL            = "Obs3-Collateral"
DESCRIPTION      = "Collateral Value Anomalies"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    a) Corporate collateral = Total Limit / < Total Limit / < Principal Outstanding
    b) Collateral not reported in subsequent month (cross-month)
    """
    label = "Obs3-Collateral"

    if "C_LD" in datasets and "C_LC" in datasets:
        ld = datasets["C_LD"]
        lc = datasets["C_LC"]
        bkey = "CORPORATE_BRWR_CODE"

        # Aggregate collateral per borrower+loan
        if _col(lc, "COLLATERAL_VALUE_AMOUNT"):
            coll = (
                lc.groupby([bkey, "LOAN_ACCOUNT_NO", "BRANCH_CODE"])[
                    "COLLATERAL_VALUE_AMOUNT"
                ]
                .sum()
                .reset_index()
                .rename(columns={"COLLATERAL_VALUE_AMOUNT": "TOTAL_COLLATERAL"})
            )

            merged = ld.merge(
                coll, on=[bkey, "LOAN_ACCOUNT_NO", "BRANCH_CODE"], how="left"
            )

            # 3a-i: Collateral = Total Limit
            if _col(merged, "TOTAL_LIMIT_AMOUNT"):
                eq_limit = merged[
                    merged["TOTAL_COLLATERAL"].notna()
                    & merged["TOTAL_LIMIT_AMOUNT"].notna()
                    & (merged["TOTAL_COLLATERAL"] == merged["TOTAL_LIMIT_AMOUNT"])
                ]
                exc.add_df(
                    label,
                    "3a-Collateral=TotalLimit",
                    "MEDIUM",
                    "C_LD/C_LC",
                    "COLLATERAL_VALUE_AMOUNT",
                    "TOTAL_LIMIT_AMOUNT",
                    eq_limit,
                    bkey_col=bkey,
                    detail="Collateral value exactly equals Total Limit Amount — verify accuracy",
                )

                # 3a-ii: Collateral < Total Limit
                lt_limit = merged[
                    merged["TOTAL_COLLATERAL"].notna()
                    & merged["TOTAL_LIMIT_AMOUNT"].notna()
                    & (merged["TOTAL_COLLATERAL"] < merged["TOTAL_LIMIT_AMOUNT"])
                ]
                exc.add_df(
                    label,
                    "3a-Collateral<TotalLimit",
                    "HIGH",
                    "C_LD/C_LC",
                    "COLLATERAL_VALUE_AMOUNT",
                    "TOTAL_LIMIT_AMOUNT",
                    lt_limit,
                    bkey_col=bkey,
                    detail="Collateral value is less than Total Limit Amount (undercollateralised against limit)",
                )

            # 3a-iii: Collateral < Principal Outstanding
            if _col(merged, "TOTAL_PRINCIPAL_AMOUNT"):
                lt_prin = merged[
                    merged["TOTAL_COLLATERAL"].notna()
                    & merged["TOTAL_PRINCIPAL_AMOUNT"].notna()
                    & (merged["TOTAL_COLLATERAL"] < merged["TOTAL_PRINCIPAL_AMOUNT"])
                ]
                exc.add_df(
                    label,
                    "3a-Collateral<Principal",
                    "HIGH",
                    "C_LD/C_LC",
                    "COLLATERAL_VALUE_AMOUNT",
                    "TOTAL_PRINCIPAL_AMOUNT",
                    lt_prin,
                    bkey_col=bkey,
                    detail="Collateral value is less than Principal Outstanding Amount",
                )

    # 3b: Cross-month collateral disappearance
    if months_data and len(months_data) > 1:
        month_keys = sorted(months_data.keys())
        for i in range(len(month_keys) - 1):
            m_cur = month_keys[i]
            m_next = month_keys[i + 1]
            ds_cur = months_data[m_cur]
            ds_next = months_data[m_next]
            for rt, bkey in [
                ("C_LC", "CORPORATE_BRWR_CODE"),
                ("I_LC", "INDIVIDUAL_BRWR_CODE"),
            ]:
                if rt not in ds_cur or rt not in ds_next:
                    continue
                cur_keys = set(
                    zip(
                        ds_cur[rt][bkey].dropna(),
                        ds_cur[rt]["LOAN_ACCOUNT_NO"].dropna(),
                    )
                )
                next_keys = set(
                    zip(
                        ds_next[rt][bkey].dropna(),
                        ds_next[rt]["LOAN_ACCOUNT_NO"].dropna(),
                    )
                )
                dropped = cur_keys - next_keys
                if dropped:
                    drop_df = pd.DataFrame(dropped, columns=[bkey, "LOAN_ACCOUNT_NO"])
                    drop_df["_from_month"] = m_cur
                    drop_df["_to_month"] = m_next
                    exc.add_df(
                        label,
                        f"3b-Collateral Dropped ({m_cur}→{m_next})",
                        "HIGH",
                        rt,
                        "COLLATERAL_VALUE_AMOUNT",
                        "",
                        drop_df,
                        bkey_col=bkey,
                        branch_col=None,
                        detail=f"Collateral present in {m_cur} not reported in {m_next}",
                    )

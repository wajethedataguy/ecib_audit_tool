"""
OBS-07: Write-Off Reporting Anomalies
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

OBSERVATION_ID   = "OBS-07"
LABEL            = "Obs7-WriteOff"
DESCRIPTION      = "Write-Off Reporting Anomalies"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    a) Same write-off markup+other amount repeated across months (Corporate)
    b) Same LOAN_ACCOUNT_NO against different CNICs in write-off (Individual)
    c) Write-off not reported in subsequent month (Individual, cross-month)
    """
    label = "Obs7-WriteOff"

    # 7a: Corporate — same WO markup+other repeated
    if months_data and len(months_data) > 1 and "C_LW" in list(months_data.values())[0]:
        frames = []
        for m, ds in months_data.items():
            if "C_LW" not in ds:
                continue
            df = ds["C_LW"].copy()
            if not (
                _col(df, "WRITEOFF_MARKUP_AMOUNT") and _col(df, "WRITEOFF_OTHER_AMOUNT")
            ):
                continue
            df["_month"] = m
            frames.append(
                df[
                    [
                        "CORPORATE_BRWR_CODE",
                        "LOAN_ACCOUNT_NO",
                        "WRITEOFF_MARKUP_AMOUNT",
                        "WRITEOFF_OTHER_AMOUNT",
                        "_month",
                    ]
                ]
            )
        if frames:
            combined = pd.concat(frames)
            grp = combined.groupby(
                [
                    "CORPORATE_BRWR_CODE",
                    "LOAN_ACCOUNT_NO",
                    "WRITEOFF_MARKUP_AMOUNT",
                    "WRITEOFF_OTHER_AMOUNT",
                ]
            )
            repeated = grp.filter(lambda x: len(x) > 1)
            exc.add_df(
                label,
                "7a-Corp WO Repeated",
                "HIGH",
                "C_LW",
                "WRITEOFF_MARKUP_AMOUNT",
                "WRITEOFF_OTHER_AMOUNT",
                repeated,
                bkey_col="CORPORATE_BRWR_CODE",
                detail="Same WO markup+other amount repeated across months (Corporate)",
            )

    # 7b: Same LOAN_ACCOUNT_NO against different CNICs in I_LW
    if "I_LW" in datasets and "I_P" in datasets:
        ilw = datasets["I_LW"]
        ip = datasets["I_P"]
        if _col(ilw, "INDIVIDUAL_BRWR_CODE") and _col(ip, "CNIC"):
            merged = ilw.merge(
                ip[["INDIVIDUAL_BRWR_CODE", "CNIC"]],
                on="INDIVIDUAL_BRWR_CODE",
                how="left",
            )
            if _col(merged, "CNIC"):
                grp = (
                    merged.groupby("LOAN_ACCOUNT_NO")["CNIC"]
                    .nunique()
                    .reset_index(name="DISTINCT_CNICS")
                )
                multi_cnic = grp[grp["DISTINCT_CNICS"] > 1]
                if not multi_cnic.empty:
                    detail_df = multi_cnic.merge(merged, on="LOAN_ACCOUNT_NO")
                    exc.add_df(
                        label,
                        "7b-IND WO Multi-CNIC Same LoanAccNo",
                        "HIGH",
                        "I_LW",
                        "LOAN_ACCOUNT_NO",
                        "CNIC",
                        detail_df,
                        bkey_col="INDIVIDUAL_BRWR_CODE",
                        detail="Same LOAN_ACCOUNT_NO in I_LW mapped to different CNICs",
                    )

    # 7c: Cross-month — I_LW entries not carried forward
    if months_data and len(months_data) > 1:
        month_keys = sorted(months_data.keys())
        for i in range(len(month_keys) - 1):
            m_cur, m_next = month_keys[i], month_keys[i + 1]
            ds_c = months_data[m_cur]
            ds_n = months_data[m_next]
            if "I_LW" not in ds_c or "I_LW" not in ds_n:
                continue
            cur_wo = set(
                zip(
                    ds_c["I_LW"]["INDIVIDUAL_BRWR_CODE"].dropna(),
                    ds_c["I_LW"]["LOAN_ACCOUNT_NO"].dropna(),
                )
            )
            next_wo = set(
                zip(
                    ds_n["I_LW"]["INDIVIDUAL_BRWR_CODE"].dropna(),
                    ds_n["I_LW"]["LOAN_ACCOUNT_NO"].dropna(),
                )
            )
            dropped = cur_wo - next_wo
            if dropped:
                drop_df = pd.DataFrame(
                    dropped, columns=["INDIVIDUAL_BRWR_CODE", "LOAN_ACCOUNT_NO"]
                )
                exc.add_df(
                    label,
                    f"7c-IND WO Dropped ({m_cur}→{m_next})",
                    "HIGH",
                    "I_LW",
                    "LOAN_ACCOUNT_NO",
                    "",
                    drop_df,
                    bkey_col="INDIVIDUAL_BRWR_CODE",
                    branch_col=None,
                    detail=f"Write-off in {m_cur} not present in {m_next} — omission detected",
                )

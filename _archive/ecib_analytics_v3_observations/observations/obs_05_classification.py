"""
OBS-05: Loan Classification vs Overdue / Provision Inconsistencies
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

OBSERVATION_ID   = "OBS-05"
LABEL            = "Obs5-Classification"
DESCRIPTION      = "Loan Classification vs Overdue / Provision Inconsistencies"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    a) Overdue 365+ days but LOAN_CLASS = Regular
    b) NPL classified but no overdue amounts reported
    c) LOAN_PROVISION_AMOUNT reported against Regular customers
    d) NPL classified but LOAN_PROVISION_AMOUNT = 0 or 1
    """
    label = "Obs5-Classification"

    for rt, bkey, prin_col, o365_cols in [
        (
            "I_LD",
            "INDIVIDUAL_BRWR_CODE",
            "TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT",
            ["OVERDUE_180_PLUS_AMOUNT"],
        ),  # I_LD has up to 180+ (proxy for 365+)
        (
            "C_LD",
            "CORPORATE_BRWR_CODE",
            "TOTAL_PRINCIPAL_AMOUNT",
            [
                "OVERDUE_365_PRINCIPAL_AMOUNT",
                "OVERDUE_365_MARKUP_AMOUNT",
                "OVERDUE_365_OTHER_AMOUNT",
            ],
        ),
    ]:
        if rt not in datasets:
            continue
        df = datasets[rt]

        # 5a: Overdue 365+ (or 180+ for I_LD) but Regular
        o365_present = [c for c in o365_cols if _col(df, c)]
        if o365_present and _col(df, "LOAN_CLASS"):
            overdue_total = df[o365_present].fillna(0).sum(axis=1)
            mask_a = (df["LOAN_CLASS"] == "R") & (overdue_total > 0)
            exc.add_df(
                label,
                "5a-Regular with 365d Overdue",
                "CRITICAL",
                rt,
                "LOAN_CLASS",
                o365_cols[0],
                df[mask_a],
                bkey_col=bkey,
                detail=f"LOAN_CLASS=Regular but overdue 365+ amount non-zero ({rt})",
            )

        # 5b: NPL class but all overdue buckets are zero/null
        if _col(df, "LOAN_CLASS"):
            npl_rows = df[df["LOAN_CLASS"].isin(NPL_CLASSES)]
            all_od_cols = [c for c in df.columns if "OVERDUE" in c and "AMOUNT" in c]
            if all_od_cols:
                od_total = npl_rows[all_od_cols].fillna(0).sum(axis=1)
                mask_b = od_total == 0
                exc.add_df(
                    label,
                    "5b-NPL No Overdue Amounts",
                    "HIGH",
                    rt,
                    "LOAN_CLASS",
                    "OVERDUE_*",
                    npl_rows[mask_b],
                    bkey_col=bkey,
                    detail=f"Classified NPL but no overdue amounts reported ({rt})",
                )

        # 5c: Provision against Regular
        if _col(df, "LOAN_CLASS") and _col(df, "LOAN_PROVISION_AMOUNT"):
            mask_c = (df["LOAN_CLASS"] == "R") & (df["LOAN_PROVISION_AMOUNT"] > 0)
            exc.add_df(
                label,
                "5c-Provision on Regular",
                "HIGH",
                rt,
                "LOAN_CLASS",
                "LOAN_PROVISION_AMOUNT",
                df[mask_c],
                bkey_col=bkey,
                detail=f"LOAN_PROVISION_AMOUNT > 0 for Regular classified loan ({rt})",
            )

        # 5d: NPL with provision = 0 or 1
        if _col(df, "LOAN_CLASS") and _col(df, "LOAN_PROVISION_AMOUNT"):
            mask_d = df["LOAN_CLASS"].isin(NPL_CLASSES) & df[
                "LOAN_PROVISION_AMOUNT"
            ].isin([0, 1])
            exc.add_df(
                label,
                "5d-NPL Prov=0or1",
                "HIGH",
                rt,
                "LOAN_CLASS",
                "LOAN_PROVISION_AMOUNT",
                df[mask_d],
                bkey_col=bkey,
                detail=f"NPL loan with LOAN_PROVISION_AMOUNT = 0 or 1 ({rt})",
            )

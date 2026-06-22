"""
OBS-02: Provisioning Discrepancies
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

OBSERVATION_ID   = "OBS-02"
LABEL            = "Obs2-Provisioning"
DESCRIPTION      = "Provisioning Discrepancies"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """
    a) LOAN_PROVISION_AMOUNT > TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT  (I_LD)
    b) LOAN_PROVISION_AMOUNT > 0 but TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT = 0  (I_LD)
    c) LOAN_CLASS in NPL but LOAN_PROVISION_AMOUNT = 0 or null  (I_LD + C_LD)
    """
    label = "Obs2-Provisioning"

    # --- Individual (I_LD) ---
    if "I_LD" in datasets:
        df = datasets["I_LD"]
        bkey = "INDIVIDUAL_BRWR_CODE"
        prin = "TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT"
        prov = "LOAN_PROVISION_AMOUNT"

        if _col(df, prin) and _col(df, prov):
            # 2a: Provision > Principal
            mask_a = df[prov].notna() & df[prin].notna() & (df[prov] > df[prin])
            exc.add_df(
                label,
                "2a-Prov>Principal (Ind)",
                "HIGH",
                "I_LD",
                prov,
                prin,
                df[mask_a],
                bkey_col=bkey,
                detail="LOAN_PROVISION_AMOUNT > TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT (Individual)",
            )

            # 2b: Provision held but principal is zero
            mask_b = df[prov].notna() & (df[prov] > 0) & (df[prin].fillna(0) == 0)
            exc.add_df(
                label,
                "2b-Prov with Zero Principal (Ind)",
                "HIGH",
                "I_LD",
                prov,
                prin,
                df[mask_b],
                bkey_col=bkey,
                detail="LOAN_PROVISION_AMOUNT > 0 but TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT = 0 (Individual)",
            )

        # 2c: NPL class, provision zero/null (Individual)
        if _col(df, "LOAN_CLASS") and _col(df, prov):
            mask_c = (df["LOAN_CLASS"].isin(NPL_CLASSES)) & (~(df[prov] > 0))
            exc.add_df(
                label,
                "2c-NPL No Provision (Ind)",
                "HIGH",
                "I_LD",
                "LOAN_CLASS",
                prov,
                df[mask_c],
                bkey_col=bkey,
                detail="Classified NPL (S/D/L) but LOAN_PROVISION_AMOUNT is zero or null (Individual)",
            )

    # --- Corporate (C_LD) ---
    if "C_LD" in datasets:
        df = datasets["C_LD"]
        bkey = "CORPORATE_BRWR_CODE"
        prin = "TOTAL_PRINCIPAL_AMOUNT"
        prov = "LOAN_PROVISION_AMOUNT"

        if _col(df, prin) and _col(df, prov):
            mask_a = df[prov].notna() & df[prin].notna() & (df[prov] > df[prin])
            exc.add_df(
                label,
                "2a-Prov>Principal (Corp)",
                "HIGH",
                "C_LD",
                prov,
                prin,
                df[mask_a],
                bkey_col=bkey,
                detail="LOAN_PROVISION_AMOUNT > TOTAL_PRINCIPAL_AMOUNT (Corporate)",
            )

            mask_b = df[prov].notna() & (df[prov] > 0) & (df[prin].fillna(0) == 0)
            exc.add_df(
                label,
                "2b-Prov with Zero Principal (Corp)",
                "HIGH",
                "C_LD",
                prov,
                prin,
                df[mask_b],
                bkey_col=bkey,
                detail="LOAN_PROVISION_AMOUNT > 0 but TOTAL_PRINCIPAL_AMOUNT = 0 (Corporate)",
            )

        if _col(df, "LOAN_CLASS") and _col(df, prov):
            mask_c = (df["LOAN_CLASS"].isin(NPL_CLASSES)) & (~(df[prov] > 0))
            exc.add_df(
                label,
                "2c-NPL No Provision (Corp)",
                "HIGH",
                "C_LD",
                "LOAN_CLASS",
                prov,
                df[mask_c],
                bkey_col=bkey,
                detail="Classified NPL (S/D/L) but LOAN_PROVISION_AMOUNT is zero or null (Corporate)",
            )

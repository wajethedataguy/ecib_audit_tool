"""
OBS-33: Bounce Cheque Field Validation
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

OBSERVATION_ID   = "OBS-33"
LABEL            = "Obs33-Bounce-Cheque"
DESCRIPTION      = "Bounce Cheque Field Validation"
CROSS_MONTH_ONLY = False

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """BOUNCE_CHEQUE > 100 is invalid per SBP validation rules."""
    label = "Obs33-Bounce-Cheque"

    for rt, bkey in [("I_LD", "INDIVIDUAL_BRWR_CODE"), ("C_LD", "CORPORATE_BRWR_CODE")]:
        if rt not in datasets:
            continue
        df = datasets[rt]
        if not _col(df, "BOUNCE_CHEQUE"):
            continue
        over100 = df[df["BOUNCE_CHEQUE"] > 100]
        exc.add_df(
            label,
            f"33-BounceCheque>100 ({rt})",
            "HIGH",
            rt,
            "BOUNCE_CHEQUE",
            "",
            over100,
            bkey_col=bkey,
            detail=f"BOUNCE_CHEQUE > 100 — invalid per SBP validation ({rt})",
        )

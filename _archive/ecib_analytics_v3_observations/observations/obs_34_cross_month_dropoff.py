"""
OBS-34: Borrower / Loan Drop-off Across Months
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

OBSERVATION_ID   = "OBS-34"
LABEL            = "Obs34-Cross-Month-Dropoff"
DESCRIPTION      = "Borrower / Loan Drop-off Across Months"
CROSS_MONTH_ONLY = True

def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:
    """Borrower or loan present in month N but absent in month N+1 (unexpected drop)."""
    label = "Obs34-Cross-Month-DropOff"

    months = sorted(datasets.keys())
    if len(months) < 2:
        return

    for i in range(len(months) - 1):
        m_cur, m_next = months[i], months[i + 1]
        ds_c, ds_n = datasets[m_cur], datasets[m_next]

        for rt, bkey in [
            ("I_LD", "INDIVIDUAL_BRWR_CODE"),
            ("C_LD", "CORPORATE_BRWR_CODE"),
        ]:
            if rt not in ds_c or rt not in ds_n:
                continue
            cur_loans = set(
                zip(
                    ds_c[rt][bkey].dropna(),
                    ds_c[rt].get("LOAN_ACCOUNT_NO", pd.Series()).dropna(),
                )
            )
            nxt_loans = set(
                zip(
                    ds_n[rt][bkey].dropna(),
                    ds_n[rt].get("LOAN_ACCOUNT_NO", pd.Series()).dropna(),
                )
            )
            dropped = cur_loans - nxt_loans
            if dropped:
                drop_df = pd.DataFrame(
                    list(dropped)[:1000], columns=[bkey, "LOAN_ACCOUNT_NO"]
                )
                exc_m = ExceptionLog(month=f"{m_cur}→{m_next}")
                exc_m.add_df(
                    label,
                    f"34-Loan DropOff ({rt} {m_cur}→{m_next})",
                    "MEDIUM",
                    rt,
                    "LOAN_ACCOUNT_NO",
                    bkey,
                    drop_df,
                    bkey_col=bkey,
                    branch_col=None,
                    detail=f"{len(dropped):,} loans in {m_cur} not present in {m_next} ({rt})",
                )
                # Transfer to main exc
                for row in exc_m._rows:
                    row["Month"] = f"{m_cur}→{m_next}"
                    exc._rows.append(row)

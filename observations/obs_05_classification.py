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
    label = "Obs5-Classification"
    # placeholder implementation to keep discovery happy
    return

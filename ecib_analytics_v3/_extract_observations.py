"""
One-time utility: extract all obs functions from ecib_analytics_v3.py into
individual files under observations/.

Run from the project root:
    python _extract_observations.py
"""

import re
import textwrap
from pathlib import Path

# ---------------------------------------------------------------------------
# Metadata for every observation (id, label, description, cross_month_only)
# ---------------------------------------------------------------------------
OBS_META = {
    "obs1_restructuring": (
        "OBS-01", "Obs1-Restructuring",
        "Repeated Restructuring Amount Reporting",
        False, "obs_01_restructuring",
    ),
    "obs2_provisioning": (
        "OBS-02", "Obs2-Provisioning",
        "Provisioning Discrepancies",
        False, "obs_02_provisioning",
    ),
    "obs3_collateral": (
        "OBS-03", "Obs3-Collateral",
        "Collateral Value Anomalies",
        False, "obs_03_collateral",
    ),
    "obs4_limits": (
        "OBS-04", "Obs4-Limits",
        "Discrepancies in Borrower Limit Reporting",
        False, "obs_04_limits",
    ),
    "obs5_classification": (
        "OBS-05", "Obs5-Classification",
        "Loan Classification vs Overdue / Provision Inconsistencies",
        False, "obs_05_classification",
    ),
    "obs6_duplicate_loan_accounts": (
        "OBS-06", "Obs6-Duplicate-Loan-Accounts",
        "Duplicate Loan Account Numbers Across Borrowers",
        False, "obs_06_duplicate_loan_accounts",
    ),
    "obs7_writeoff": (
        "OBS-07", "Obs7-WriteOff",
        "Write-Off Reporting Anomalies",
        False, "obs_07_writeoff",
    ),
    "obs8_clc_omission": (
        "OBS-08", "Obs8-CLC-Omission",
        "Corporate Loan Collateral Dataset Omitted",
        False, "obs_08_clc_omission",
    ),
    "obs9_cos_anomalies": (
        "OBS-09", "Obs9-COS-Anomalies",
        "Anomalies in C_OS (Owners/Shareholders)",
        False, "obs_09_cos_anomalies",
    ),
    "obs10_branch": (
        "OBS-10", "Obs10-Branch",
        "Anomalies in Branch Details",
        False, "obs_10_branch",
    ),
    "obs11_business_type": (
        "OBS-11", "Obs11-Business-Type",
        "Business/Industry Type Validation",
        False, "obs_11_business_type",
    ),
    "obs12_employment": (
        "OBS-12", "Obs12-Employment",
        "Employment Data Anomalies",
        False, "obs_12_employment",
    ),
    "obs13_loan_maturity_dates": (
        "OBS-13", "Obs13-Loan-Maturity-Dates",
        "Loan / Maturity Date Anomalies",
        False, "obs_13_loan_maturity_dates",
    ),
    "obs14_borrower_type": (
        "OBS-14", "Obs14-Borrower-Type",
        "Borrower Type Validation",
        False, "obs_14_borrower_type",
    ),
    "obs15_interim_updates": (
        "OBS-15", "Obs15-Interim-Updates",
        "Interim Profile Update Anomalies",
        False, "obs_15_interim_updates",
    ),
    "obs16_loan_applications": (
        "OBS-16", "Obs16-Loan-Applications",
        "Loan Application Data Issues",
        False, "obs_16_loan_applications",
    ),
    "obs17_data_validation": (
        "OBS-17", "Obs17-Data-Validation",
        "General Data Validation",
        False, "obs_17_data_validation",
    ),
    "obs18_ip_future_dates": (
        "OBS-18", "Obs18-IP-Future-Dates",
        "Future Dates in Individual Profile",
        False, "obs_18_ip_future_dates",
    ),
    "obs19_coborrower_dup": (
        "OBS-19", "Obs19-Coborrower-Dup",
        "Co-Borrower Duplication / Anomalies",
        False, "obs_19_coborrower_dup",
    ),
    "obs20_gender": (
        "OBS-20", "Obs20-Gender",
        "Gender / Title Mismatch",
        False, "obs_20_gender",
    ),
    "obs21_cnic_integrity": (
        "OBS-21", "Obs21-CNIC-Integrity",
        "CNIC Format, Duplicates and Missing Identity Keys",
        False, "obs_21_cnic_integrity",
    ),
    "obs22_referential_integrity": (
        "OBS-22", "Obs22-Referential-Integrity",
        "Referential Integrity Across Datasets",
        False, "obs_22_referential_integrity",
    ),
    "obs23_negative_amounts": (
        "OBS-23", "Obs23-Negative-Amounts",
        "Negative Amounts in Numeric Fields",
        False, "obs_23_negative_amounts",
    ),
    "obs24_director_details": (
        "OBS-24", "Obs24-Director-Details",
        "Director Details Anomalies",
        False, "obs_24_director_details",
    ),
    "obs25_unsecured_limit": (
        "OBS-25", "Obs25-Unsecured-Limit",
        "Unsecured Loan Limit Breach",
        False, "obs_25_unsecured_limit",
    ),
    "obs26_date_sequences": (
        "OBS-26", "Obs26-Date-Sequences",
        "Date Sequence Validation (Loan Lifecycle)",
        False, "obs_26_date_sequences",
    ),
    "obs27_mandatory_fields": (
        "OBS-27", "Obs27-Mandatory-Fields",
        "Mandatory Field Completeness",
        False, "obs_27_mandatory_fields",
    ),
    "obs28_invalid_codes": (
        "OBS-28", "Obs28-Invalid-Codes",
        "Invalid Code Values",
        False, "obs_28_invalid_codes",
    ),
    "obs29_writeoff_consistency": (
        "OBS-29", "Obs29-WriteOff-Consistency",
        "Write-Off Amount Consistency",
        False, "obs_29_writeoff_consistency",
    ),
    "obs30_overdue_buckets": (
        "OBS-30", "Obs30-Overdue-Buckets",
        "Overdue Bucket Escalation Logic",
        False, "obs_30_overdue_buckets",
    ),
    "obs31_unsecured_with_collateral": (
        "OBS-31", "Obs31-Unsecured-With-Collateral",
        "Unsecured Loans with Collateral Records",
        False, "obs_31_unsecured_with_collateral",
    ),
    "obs32_duplicate_loans": (
        "OBS-32", "Obs32-Duplicate-Loans",
        "Exact Duplicate Loan Records",
        False, "obs_32_duplicate_loans",
    ),
    "obs33_bounce_cheque": (
        "OBS-33", "Obs33-Bounce-Cheque",
        "Bounce Cheque Field Validation",
        False, "obs_33_bounce_cheque",
    ),
    "obs34_cross_month_dropoff": (
        "OBS-34", "Obs34-Cross-Month-Dropoff",
        "Borrower / Loan Drop-off Across Months",
        True, "obs_34_cross_month_dropoff",
    ),
}

FILE_HEADER = '''\
"""
{obs_id}: {description}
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

OBSERVATION_ID   = "{obs_id}"
LABEL            = "{label}"
DESCRIPTION      = "{description}"
CROSS_MONTH_ONLY = {cross_month}

'''

FUNC_RENAME_RE = re.compile(
    r"^def (obs\d+_\w+)\((datasets|all_datasets).*?\):"
)


def extract_functions(source: str) -> dict[str, str]:
    """
    Parse source and return {func_name: full_function_source} for every obs* function.
    """
    lines = source.splitlines(keepends=True)
    funcs: dict[str, str] = {}
    current_name: str | None = None
    current_lines: list[str] = []

    for line in lines:
        m = FUNC_RENAME_RE.match(line)
        if m:
            if current_name:
                funcs[current_name] = "".join(current_lines)
            current_name = m.group(1)
            current_lines = [line]
        elif current_name:
            # Stop if we hit a new top-level definition (non-obs function or class)
            if re.match(r"^(def |class )", line) and not re.match(r"^def obs", line):
                funcs[current_name] = "".join(current_lines)
                current_name = None
                current_lines = []
            else:
                current_lines.append(line)

    if current_name:
        funcs[current_name] = "".join(current_lines)

    return funcs


def rewrite_signature(func_source: str, orig_name: str, cross_month: bool) -> str:
    """
    Replace the original function signature with:
        def run(datasets, exc, months_data=None, **kwargs) -> None:
    For cross-month obs (obs34) which takes all_datasets, we still use datasets
    as the parameter name since the runner passes all_datasets as datasets.
    """
    # Replace the def line
    new_sig = "def run(datasets: dict, exc, months_data: dict = None, **kwargs) -> None:"
    result = FUNC_RENAME_RE.sub(new_sig, func_source, count=1)

    # obs34 uses all_datasets internally — rename it to datasets in the body
    if cross_month:
        result = re.sub(r"\ball_datasets\b", "datasets", result)

    # obs1/3/4/7 call months_data from their own parameter — keep as-is (already named)
    return result


def write_observation_file(out_dir: Path, orig_name: str, func_source: str):
    meta = OBS_META.get(orig_name)
    if not meta:
        print(f"  [SKIP] No metadata for {orig_name}")
        return

    obs_id, label, description, cross_month, filename = meta
    header = FILE_HEADER.format(
        obs_id=obs_id,
        label=label,
        description=description,
        cross_month=cross_month,
    )

    body = rewrite_signature(func_source, orig_name, cross_month)

    out_path = out_dir / f"{filename}.py"
    out_path.write_text(header + body, encoding="utf-8")
    print(f"  [{obs_id}] -> {out_path.name}")


def main():
    project_root = Path(__file__).parent
    engine_file = project_root / "ecib_analytics_v3.py"
    obs_dir = project_root / "observations"
    obs_dir.mkdir(exist_ok=True)

    print(f"Reading {engine_file.name} …")
    source = engine_file.read_text(encoding="utf-8")

    print("Extracting observation functions …")
    funcs = extract_functions(source)
    print(f"  Found {len(funcs)} obs functions")

    for name, body in funcs.items():
        write_observation_file(obs_dir, name, body)

    print(f"\nDone — {len(funcs)} files written to {obs_dir}")


if __name__ == "__main__":
    main()

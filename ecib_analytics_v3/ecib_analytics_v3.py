"""
=============================================================================
eCIB DATA ANALYTICS FRAMEWORK v2.0 — INTERNAL AUDIT
=============================================================================
Aligned to: eCIB_Column_Headers_Product_wise.xlsx (exact field names)
Covers    : All 20 observations from eCIB_Observations.txt
Regulatory: SBP BC&CPD Circular No. 06 of 2021 (Appendix-A)
            CPD Circular Letter No. 02 of 2024
            eCIB v2.0 Data File Specifications

Usage
-----
    python ecib_analytics_v2.py <ecib_flat_file.csv> [output.xlsx]

Or in notebook:
    from ecib_analytics_v2 import run_ecib_audit
    results = run_ecib_audit("ecib_export.csv", "eCIB_Audit_Findings.xlsx")

Input : Single eCIB v2.0 flat CSV (all datasets interleaved, one file per month)
        OR dict of {month_label: filepath} for multi-month trend analysis

Output: Excel workbook with:
        - Executive Summary
        - Exception Detail (all 20 observations)
        - Observation Summary (count per obs per month)
        - Portfolio Summary
        - NPL & Classification Summary
        - Write-Off Summary
        - Collateral Summary
=============================================================================
"""

import pandas as pd
import numpy as np
import re
import warnings
import os
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import types
import inspect

from engine.runner import run_all_observations
from _shared import SharedContext

warnings.filterwarnings("ignore")

# =============================================================================
# SCHEMA — EXACT COLUMN NAMES FROM eCIB_Column_Headers_Product_wise.xlsx
# =============================================================================

SCHEMA = {
    "H": ["RECORD_TYPE", "FI_CODE", "AS_OF_DATE", "VERSION"],
    "I_P": [
        "RECORD_TYPE",
        "INDIVIDUAL_BRWR_CODE",
        "CNIC",
        "NICOP",
        "NIC_OLD",
        "PASSPORT_NO",
        "POC",
        "NATIONALITY",
        "PASSPORT_COUNTRY_CODE",
        "TITLE",
        "NAME",
        "GENDER",
        "DATE_OF_BIRTH",
        "MARITAL_STATUS",
        "EDUCATION",
        "TAX_NO",
        "FATHER_NAME",
        "ADDRESS_HOME",
        "ADDRESS_STREET",
        "ADDRESS_MOHALLA",
        "ADDRESS_CITY",
        "PROVINCE_CODE",
        "RESIDENCE_TYPE",
        "PERMANENT_ADDRESS",
        "DEPENDENTS",
        "OCCUPATION",
        "BRWR_RATING_INTERNAL",
        "CREDIT_RELATIONSHIP_DATE",
        "INSTREF",
        "PROFILE_LAST_UPDATE_DATE",
        "BORROWER_TYPE",
    ],
    "I_EB": [
        "RECORD_TYPE",
        "INDIVIDUAL_BRWR_CODE",
        "EMP_BIZ_ID",
        "EMPLOYER_NAME",
        "EMPLOYER_TYPE",
        "EMPLOYER_ADDRESS",
        "EMPLOYER_STATUS",
        "EMPLOYEE_SINCE",
        "EMPLOYEE_DESIGNATION",
        "LENGTH_OF_SERVICE",
        "BUSINESS_NAME",
        "BUSINESS_CODE",
        "BUSINESS_TYPE",
        "BUSINESS_ADDRESS",
        "SHARHOLDING",
        "BUSINESS_ESTAB_DATE",
    ],
    "I_SC": [
        "RECORD_TYPE",
        "INDIVIDUAL_BRWR_CODE",
        "INDIVIDUAL_BRWR_SUP_ID",
        "SUP_CNIC",
        "SUP_NICOP",
        "SUP_NIC_OLD",
        "SUP_PASSPORT_NO",
        "SUP_POC",
        "SUP_NATIONALITY",
        "SUP_PASSPORT_COUNTRY_CODE",
        "SUP_NAME",
        "SUP_RELATION",
    ],
    "I_CB": [
        "RECORD_TYPE",
        "INDIVIDUAL_BRWR_CODE",
        "CO_BRWR_ID",
        "CO_BRWR_CNIC",
        "CO_BRWR_NICOP",
        "CO_BRWR_NIC_OLD",
        "CO_BRWR_PASSPORT_NO",
        "CO_BRWR_POC",
        "CO_BRWR_NATIONALITY",
        "CO_BRWR_PASSPORT_COUNTRY_CODE",
        "CO_BRWR_NAME",
        "CO_BRWR_RELATION",
        "CO_BRWR _DATE_OF_BIRTH",
        "CO_BRWR _GENDER",
    ],
    "I_LD": [
        "RECORD_TYPE",
        "INDIVIDUAL_BRWR_CODE",
        "BRANCH_CODE",
        "LOAN_ACCOUNT_NO",
        "PRODUCT_CODE",
        "CREDIT_RELATIONSHIP_DATE",
        "LOAN_DATE",
        "DISBURSEMENT_DATE",
        "LOAN_TYPE",
        "MATURITY_DATE",
        "SECURED",
        "TOTAL_LIMIT",
        "TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT",
        "TOTAL_MARKUP_AMOUNT",
        "TOTAL_OTHER_OUTSTANDING_AMOUNT",
        "PERIODICITY_OF_PAYMENT",
        "LAST_PAYMENT_DATE",
        "MINIMUM_AMOUNT_DUE",
        "OVERDUE_30_PLUS_AMOUNT",
        "OVERDUE_60_PLUS_AMOUNT",
        "OVERDUE_90_PLUS_AMOUNT",
        "OVERDUE_120_PLUS_AMOUNT",
        "OVERDUE_150_PLUS_AMOUNT",
        "OVERDUE_180_PLUS_AMOUNT",
        "DUE_SINCE",
        "RESTRUCTURED_AMOUNT",
        "LITIGATION_AMOUNT",
        "UNPAID_DAYS_LATE_CODE",
        "INTEREST_RATE_TYPE",
        "INTEREST_RATE",
        "CLASSIFICATION_LOAN_TYPE",
        "LOAN_CLASS",
        "LOAN_PROVISION_AMOUNT",
        "BOUNCE_CHEQUE",
        "FACILITY_RATING",
        "SBP_SCHEME_TYPE_CODE",
        "FINANCIAL_MODE",
        "LOAN_PAID_IN_FULL",
    ],
    "I_LC": [
        "RECORD_TYPE",
        "INDIVIDUAL_BRWR_CODE",
        "BRANCH_CODE",
        "LOAN_ACCOUNT_NO",
        "COLLATERAL_CODE",
        "COLLATERAL_VALUE_AMOUNT",
        "FORCED_SALE_VALUE_AMOUNT",
        "DATE_OF_RECOVERY",
        "RECOVERY_AMOUNT",
    ],
    "I_LW": [
        "RECORD_TYPE",
        "INDIVIDUAL_BRWR_CODE",
        "BRANCH_CODE",
        "LOAN_ACCOUNT_NO",
        "WRITEOFF_DATE",
        "WRITEOFF_CATAGORY",  # NOTE: typo in actual data (CATAGORY)
        "WRITEOFF_TYPE",
        "WRITEOFF_PRINCIPAL_AMOUNT",
        "WRITEOFF_MARKUP_AMOUNT",
        "WRITEOFF_OTHER_AMOUNT",
        "WRITEOFF_RECOVERY_AMOUNT",
        "WRITEOFF_RECOVERY_DATE",
    ],
    "C_P": [
        "RECORD_TYPE",
        "CORPORATE_BRWR_CODE",
        "CORPORATE_BRWR_CUIN",
        "BRWR_REGISTRATION_NO",
        "NAME",
        "BORROWER_TYPE",
        "GROUP_NAME",
        "ADDRESS_HOME",
        "ADDRESS_STREET",
        "ADDRESS_MOHALLA",
        "ADDRESS_CITY",
        "PROVINCE_CODE",
        "TAX_NO",
        "BUSINESS_CODE",
        "CREDIT_RELATIONSHIP_DATE",
        "BRWR_CREDIT_RATING",
        "INTERNAL_OR_EXTERNAL_RATED",
        "BRWR_RATI NG_INTERNAL",  # NOTE: space in actual header
        "BRWR_RATING_EXTERNAL",
        "PROFILE_LAST_UPDATE_DATE",
        "CORPORATE_ESTAB_DATE",
        "WOMAN_SHAREHOLDING_PATTERN",
    ],
    "C_D": [
        "RECORD_TYPE",
        "CORPORATE_BRWR_CODE",
        "DIRECTOR_ID",
        "TYPE_OF_DIRECTOR",
        "DIRECTOR_SHAREHOLDING",
        "DIRECTOR_NOMINATING_TYPE",
        "NOMINATING_AGENCY_CODE",
        "NOMINATING_AGENCY_NAME",
        "DIRECTOR_RESIDENTIAL_ADDRESS",
        "DIRECTOR_CNIC",
        "DIRECTOR_NICOP",
        "DIRECTOR_NIC_OLD",
        "DIRECTOR_PASSPORT_NO",
        "DIRECTOR_POC",
        "DIRECTOR_NATIONALITY",
        "DIRECTOR_PASSPORT_COUNTRY_CODE",
        "DIRECTOR_NAME",
        "DIRECTOR_FATHER_NAME",
        "DIRECTOR_APPOINTMENT_DATE",
        "DIRECTOR_RETIREMENT_DATE",
    ],
    "C_OS": [
        "RECORD_TYPE",
        "CORPORATE_BRWR_CODE",
        "OWNER_ID",
        "OWNER_NAME",
        "OWNER_TYPE",
        "OWNER_BRWR_CODE",
        "OWNER_CUIN",
        "OWNER_REGISTRATION_NO",
        "OWNER_FATHER_NAME",
        "OWNER_CNIC",
        "OWNER_NICOP",
        "OWNER_NIC_OLD",
        "OWNER_PASSPORT_NO",
        "OWNER_POC",
        "OWNER_NATIONALITY",
        "OWNER_PASSPORT_COUNTRY_CODE",
        "OWNER_TAX_NO",
        "OWNER_ADDRESS",
        "OWNER_SHAREHOLDING",
    ],
    "C_OGC": [
        "RECORD_TYPE",
        "CORPORATE_BRWR_CODE",
        "GROUP_COMPANY_BRWR_CODE",
        "GROUP_COMPANY_BRWR_CUIN",
        "GROUP_COMPANY_REGISTRATION_NO",
        "GROUP_COMPANY_NAME",
        "GROUP_COMPANY_TAX_NO",
        "GROUP_COMPANY_ADDRESS",
    ],
    "C_LD": [
        "RECORD_TYPE",
        "CORPORATE_BRWR_CODE",
        "BRANCH_CODE",
        "LOAN_ACCOUNT_NO",
        "PRODUCT_CODE",
        "LOAN_DATE",
        "DISBURSEMENT_DATE",
        "NATURE_OF_FACILITY",
        "MATURITY_DATE",
        "SECURED",
        "TOTAL_LIMIT_AMOUNT",
        "TOTAL_PRINCIPAL_AMOUNT",
        "TOTAL_MARKUP_AMOUNT",
        "TOTAL_OTHER_OUTSTANDING_AMOUNT",
        "INTEREST_RATE_TYPE",
        "INTEREST_RATE",
        "LOAN_CLASSIFICATION_TYPE",
        "DATE_FIRST_OBJECTIVE_CLASSIFICATION",
        "LOAN_CLASS",
        "LOAN_PROVISION_AMOUNT",
        "OVERDUE_30_PRINCIPAL_AMOUNT",
        "OVERDUE_30_MARKUP_AMOUNT",
        "OVERDUE_30_OTHER_AMOUNT",
        "OVERDUE_60_PRINCIPAL_AMOUNT",
        "OVERDUE_60_MARKUP_AMOUNT",
        "OVERDUE_60_OTHER_AMOUNT",
        "OVERDUE_90_PRINCIPAL_AMOUNT",
        "OVERDUE_90_MARKUP_AMOUNT",
        "OVERDUE_90_OTHER_AMOUNT",
        "OVERDUE_180_PRINCIPAL_AMOUNT",
        "OVERDUE_180_MARKUP_AMOUNT",
        "OVERDUE_180_OTHER_AMOUNT",
        "OVERDUE_365_PRINCIPAL_AMOUNT",
        "OVERDUE_365_MARKUP_AMOUNT",
        "OVERDUE_365_OTHER_AMOUNT",
        "BRWR_EQUITY",
        "DUE_SINCE",
        "RESTRUCTURED_AMOUNT",
        "LITIGATION_AMOUNT",
        "BOUNCE_CHEQUE",
        "FACILITY_RATING",
        "SBP_SCHEME_TYPE_CODE",
        "FINANCIAL_MODE",
    ],
    "C_LC": [
        "RECORD_TYPE",
        "CORPORATE_BRWR_CODE",
        "BRANCH_CODE",
        "LOAN_ACCOUNT_NO",
        "COLLATERAL_CODE",
        "COLLATERAL_VALUE_AMOUNT",
        "FORCED_SALE_VALUE_AMOUNT",
        "DATE_OF_RECOVERY",
        "RECOVERY_AMOUNT",
    ],
    "C_LW": [
        "RECORD_TYPE",
        "CORPORATE_BRWR_CODE",
        "BRANCH_CODE",
        "LOAN_ACCOUNT_NO",
        "WRITEOFF_DATE",
        "WRITEOFF_CATEGORY",
        "WRITEOFF_TYPE",
        "WRITEOFF_PRINCIPAL_AMOUNT",
        "WRITEOFF_MARKUP_AMOUNT",
        "WRITEOFF_OTHER_AMOUNT",
        "WRITEOFF_RECOVERY_AMOUNT",
        "WRITEOFF_RECOVERY_DATE",
    ],
    "B": [
        "RECORD_TYPE",
        "PROVINCE_CODE",
        "ZONE_CODE",
        "ZONE_DESCRIPTION",
        "BRANCH_CODE",
        "BRANCH_DESCRIPTION",
        "BRANCH_ADDRESS",
        "BRANCH_PHONE",
    ],
}

# Valid code sets
NPL_CLASSES = {"S", "D", "L"}
ALL_CLASSES = {"R", "O", "S", "D", "L"}
VALID_SECURED = {"S", "U"}
VALID_NAT_FAC = {"F", "N"}
VALID_FIN_MODE = {"1", "2"}
VALID_INT_TYPE = {"F", "L"}
VALID_WO_TYPE = {"F", "S"}
VALID_WO_CAT = {"1", "2"}
VALID_GENDER = {"M", "F"}
VALID_OWNER_TYPE = {"I", "C"}  # Individual vs Corporate (juridical)
CNIC_RE = re.compile(r"^\d{5}-\d{7}-\d$")


# =============================================================================
# CSV SPLITTER — Extract per-dataset files from raw eCIB flat CSV
# =============================================================================


def split_ecib_csv(raw_csv_path: str, output_dir: str = None) -> dict:
    """
    Splits a raw eCIB flat CSV file into individual per-dataset CSV files.

    The raw file is a single CSV with interleaved datasets:
    - Header row for dataset X (RECORD_TYPE, field1, field2, ...)
    - Data rows for dataset X
    - Header row for dataset Y
    - Data rows for dataset Y
    - ... etc

    Parameters
    ----------
    raw_csv_path : str
        Path to raw eCIB CSV e.g. 'eCIB_Data_27_July_2025.csv'
    output_dir : str, optional
        Directory to write split files. Defaults to same dir as input with
        a subfolder named after the input file.

    Returns
    -------
    dict : {record_type: output_filepath}
    """
    from pathlib import Path

    raw_path = Path(raw_csv_path)
    if output_dir is None:
        output_dir = raw_path.parent / f"{raw_path.stem}_split"
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    print(f"[Splitter] Input  : {raw_path.name}")
    print(f"[Splitter] Output : {out_path}")

    known_rt = set(SCHEMA.keys())
    current_rt = None
    current_header = None
    file_handles = {}
    output_files = {}

    try:
        with open(raw_csv_path, "r", encoding="utf-8-sig", errors="replace") as fh:
            for line_no, raw_line in enumerate(fh, 1):
                raw_line = raw_line.strip()
                if not raw_line:
                    continue

                # Quick parse first token
                first_token = ""
                in_q = False
                for ch in raw_line:
                    if ch == '"':
                        in_q = not in_q
                        continue
                    if ch == "," and not in_q:
                        break
                    first_token += ch
                first_token = first_token.strip().upper()

                # Detect header row: first token is RECORD_TYPE (column name)
                if first_token == "RECORD_TYPE":
                    # Peek at data to determine which dataset this header belongs to
                    current_header = raw_line
                    current_rt = None
                    continue

                # Data row: first token is a known record type
                if first_token in known_rt:
                    if current_rt != first_token:
                        current_rt = first_token
                        # Open file if not already open
                        if current_rt not in file_handles:
                            fpath = out_path / f"{current_rt}.csv"
                            file_handles[current_rt] = open(
                                fpath, "w", encoding="utf-8"
                            )
                            output_files[current_rt] = str(fpath)
                            # Write header
                            if current_header:
                                file_handles[current_rt].write(current_header + "\n")
                            elif current_rt in SCHEMA:
                                file_handles[current_rt].write(
                                    ",".join(f'"{c}"' for c in SCHEMA[current_rt])
                                    + "\n"
                                )

                    file_handles[current_rt].write(raw_line + "\n")

    finally:
        for fh in file_handles.values():
            fh.close()

    for rt, fpath in sorted(output_files.items()):
        # Count lines (minus header)
        with open(fpath, "r", encoding="utf-8-sig", errors="replace") as f:
            count = sum(1 for _ in f) - 1
        print(f"  {rt:8s} → {count:>8,} records → {Path(fpath).name}")

    return output_files


def load_split_files(split_dir: str) -> dict:
    """
    Load pre-split per-dataset CSV files from a directory into DataFrames.
    Expected filenames: I_P.csv, I_LD.csv, C_P.csv, C_LD.csv, etc.
    """
    from pathlib import Path

    datasets = {}
    split_path = Path(split_dir)

    for rt, schema_cols in SCHEMA.items():
        fpath = split_path / f"{rt}.csv"
        if not fpath.exists():
            continue
        try:
            df = pd.read_csv(
                fpath,
                dtype=str,
                keep_default_na=False,
                quotechar='"',
                skipinitialspace=True,
            )
            # Strip column names
            df.columns = [c.strip().strip('"') for c in df.columns]
            # Strip values
            df = df.apply(
                lambda col: col.map(
                    lambda v: v.strip().strip('"').strip() if isinstance(v, str) else v
                )
            )
            df.replace("", np.nan, inplace=True)

            # Remove RECORD_TYPE column if it exists (redundant, we know the type)
            # but keep it for traceability

            datasets[rt] = df
        except Exception as e:
            print(f"  [WARN] Could not load {fpath.name}: {e}")

    # Cast types
    date_kw = ("_DATE", "DATE", "_SINCE", "AS_OF_DATE")
    amt_kw = (
        "_AMOUNT",
        "_AMT",
        "TOTAL_LIMIT",
        "TOTAL_PRINCIPAL",
        "TOTAL_MARKUP",
        "BRWR_EQUITY",
        "INTEREST_RATE",
        "SHAREHOLDING",
        "BOUNCE_CHEQUE",
        "LENGTH_OF_SERVICE",
        "FORCED_SALE",
    )
    for rt, df in datasets.items():
        for col in df.columns:
            cu = col.upper()
            if any(cu.endswith(k) or k in cu for k in date_kw):
                df[col] = pd.to_datetime(df[col], errors="coerce", format="%Y-%m-%d")
            elif any(k in cu for k in amt_kw):
                df[col] = pd.to_numeric(df[col], errors="coerce")

    print(f"\n[Loader] Loaded {len(datasets)} datasets from {split_dir}")
    for rt, df in sorted(datasets.items()):
        print(f"  {rt:8s} → {len(df):>8,} records")

    return datasets


# Big-value thresholds
BIG_WO_IND = 20_000_000  # PKR 2 Crore
BIG_WO_CORP = 1_000_000_000  # PKR 100 Crore


# =============================================================================
# FILE PARSER
# =============================================================================


class eCIBParser:
    """
    Parses the eCIB v2.0 flat CSV export into per-dataset DataFrames.
    The file contains interleaved datasets each preceded by its own header row.
    """

    KNOWN_RT = set(SCHEMA.keys())

    def __init__(self, filepath: str):
        self.filepath = filepath
        self._blocks: dict[str, list] = defaultdict(list)
        self._headers: dict[str, list] = {}

    def parse(self) -> dict[str, pd.DataFrame]:
        print(f"\n[Parser] {Path(self.filepath).name}")
        self._read_raw()
        datasets = {}
        for rt, rows in self._blocks.items():
            header = self._headers.get(rt, SCHEMA.get(rt, []))
            n = len(header)
            padded = [r[:n] + [""] * max(0, n - len(r)) for r in rows]
            df = pd.DataFrame(padded, columns=header)
            # Clean strings
            df = df.apply(
                lambda col: col.map(
                    lambda v: v.strip().strip('"').strip() if isinstance(v, str) else v
                )
            )
            df.replace("", np.nan, inplace=True)
            datasets[rt] = df

        # Cast types
        date_kw = ("_DATE", "DATE", "_SINCE", "AS_OF_DATE")
        amt_kw = (
            "_AMOUNT",
            "_AMT",
            "TOTAL_LIMIT",
            "TOTAL_PRINCIPAL",
            "TOTAL_MARKUP",
            "BRWR_EQUITY",
            "_RATE",
            "_PERCENT",
            "SHAREHOLDING",
            "BOUNCE_CHEQUE",
            "LENGTH_OF_SERVICE",
        )
        for rt, df in datasets.items():
            for col in df.columns:
                cu = col.upper()
                if any(cu.endswith(k.upper()) or k.upper() in cu for k in date_kw):
                    df[col] = pd.to_datetime(
                        df[col], errors="coerce", format="%Y-%m-%d"
                    )
                elif any(k.upper() in cu for k in amt_kw):
                    df[col] = pd.to_numeric(df[col], errors="coerce")

        for rt, df in datasets.items():
            print(f"  {rt:8s} → {len(df):>8,} records")
        return datasets

    def _read_raw(self):
        current_rt, current_hdr = None, None
        with open(self.filepath, "r", encoding="utf-8-sig", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                tokens = self._tok(line)
                if not tokens:
                    continue
                first = tokens[0].strip().strip('"').upper()

                # Header row: RECORD_TYPE is the first column name
                if first == "RECORD_TYPE" and len(tokens) > 1:
                    current_hdr = [t.strip().strip('"') for t in tokens]
                    current_rt = None
                    continue

                # Dataset boundary: first token is a known RECORD_TYPE value
                # AND second token is "RECORD_TYPE" (it's the header row for that block)
                if first in self.KNOWN_RT and len(tokens) > 1:
                    second = tokens[1].strip().strip('"').upper()
                    if second == "RECORD_TYPE":
                        current_rt = first
                        current_hdr = [t.strip().strip('"') for t in tokens[1:]]
                        self._headers[current_rt] = current_hdr
                        continue

                # Data row
                if first in self.KNOWN_RT:
                    current_rt = first
                    if current_rt not in self._headers and current_hdr:
                        self._headers[current_rt] = current_hdr
                    self._blocks[current_rt].append(
                        [t.strip().strip('"') for t in tokens]
                    )

    @staticmethod
    def _tok(line: str) -> list[str]:
        tokens, cur, in_q = [], [], False
        i = 0
        while i < len(line):
            c = line[i]
            if c == '"':
                if in_q and i + 1 < len(line) and line[i + 1] == '"':
                    cur.append('"')
                    i += 2
                    continue
                in_q = not in_q
            elif c == "," and not in_q:
                tokens.append("".join(cur))
                cur = []
                i += 1
                continue
            else:
                cur.append(c)
            i += 1
        tokens.append("".join(cur))
        return tokens


# =============================================================================
# EXCEPTION LOG
# =============================================================================


class ExceptionLog:
    COLS = [
        "Observation",
        "Obs_Label",
        "Severity",
        "Record_Type",
        "Field_1",
        "Field_2",
        "Value_1",
        "Value_2",
        "Borrower_Key",
        "Branch_Code",
        "Loan_Account_No",
        "Detail",
        "Month",
    ]

    def __init__(self, month: str = ""):
        self._rows: list[dict] = []
        self.month = month

    def add(
        self,
        obs: str,
        label: str,
        severity: str,
        rt: str,
        f1: str,
        f2: str,
        bkey: str,
        branch: str,
        loan_no: str,
        detail: str,
        v1: str = "",
        v2: str = "",
    ):
        self._rows.append(
            {
                "Observation": obs,
                "Obs_Label": label,
                "Severity": severity,
                "Record_Type": rt,
                "Field_1": f1,
                "Field_2": f2,
                "Value_1": v1,
                "Value_2": v2,
                "Borrower_Key": str(bkey) if pd.notna(bkey) else "",
                "Branch_Code": str(branch) if pd.notna(branch) else "",
                "Loan_Account_No": str(loan_no) if pd.notna(loan_no) else "",
                "Detail": detail,
                "Month": self.month,
            }
        )

    def add_df(
        self,
        obs: str,
        label: str,
        severity: str,
        rt: str,
        f1: str,
        f2: str,
        df: pd.DataFrame,
        bkey_col: str = None,
        branch_col: str = "BRANCH_CODE",
        loan_col: str = "LOAN_ACCOUNT_NO",
        detail: str = "",
    ):
        if df is None or df.empty:
            return
        for _, row in df.iterrows():
            # Extract values for the specified fields if present
            try:
                v1 = ""
                v2 = ""
                if f1 and f1 in df.columns:
                    v1 = row.get(f1, "")
                if f2 and f2 in df.columns:
                    v2 = row.get(f2, "")
            except Exception:
                v1 = ""
                v2 = ""

            self.add(
                obs,
                label,
                severity,
                rt,
                f1,
                f2,
                row.get(bkey_col, "") if bkey_col else "",
                row.get(branch_col, "") if branch_col in df.columns else "",
                row.get(loan_col, "") if loan_col in df.columns else "",
                detail,
                v1 if pd.notna(v1) else "",
                v2 if pd.notna(v2) else "",
            )

    def to_df(self) -> pd.DataFrame:
        return pd.DataFrame(self._rows, columns=self.COLS)

    def summary(self) -> pd.DataFrame:
        df = self.to_df()
        if df.empty:
            return df
        return (
            df.groupby(
                ["Observation", "Obs_Label", "Severity", "Record_Type", "Detail"]
            )
            .size()
            .reset_index(name="Count")
            .sort_values(["Observation", "Count"], ascending=[True, False])
        )


# =============================================================================
# HELPERS
# =============================================================================


def _col(df: pd.DataFrame, name: str) -> bool:
    """True if column exists and has at least one non-null value."""
    return name in df.columns and df[name].notna().any()


def _safe(df: pd.DataFrame, col: str) -> pd.Series:
    """Return column or empty Series."""
    return df[col] if col in df.columns else pd.Series(dtype=object, index=df.index)


def portfolio_summary(datasets: dict) -> dict:
    """Returns portfolio metrics dict for Excel export."""
    summary = {}

    if "I_LD" in datasets:
        df = datasets["I_LD"]
        summary["ind_loan_count"] = len(df)
        summary["ind_total_limit"] = (
            df["TOTAL_LIMIT"].sum() if "TOTAL_LIMIT" in df.columns else 0
        )
        summary["ind_total_prin_os"] = (
            df["TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT"].sum()
            if "TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT" in df.columns
            else 0
        )
        if "LOAN_CLASS" in df.columns:
            summary["ind_class_dist"] = df["LOAN_CLASS"].value_counts().to_dict()
        if "FINANCIAL_MODE" in df.columns:
            summary["ind_mode_dist"] = df["FINANCIAL_MODE"].value_counts().to_dict()

    if "C_LD" in datasets:
        df = datasets["C_LD"]
        summary["corp_loan_count"] = len(df)
        summary["corp_total_limit"] = (
            df["TOTAL_LIMIT_AMOUNT"].sum() if "TOTAL_LIMIT_AMOUNT" in df.columns else 0
        )
        summary["corp_total_prin_os"] = (
            df["TOTAL_PRINCIPAL_AMOUNT"].sum()
            if "TOTAL_PRINCIPAL_AMOUNT" in df.columns
            else 0
        )
        if "LOAN_CLASS" in df.columns:
            summary["corp_class_dist"] = df["LOAN_CLASS"].value_counts().to_dict()
        if "NATURE_OF_FACILITY" in df.columns:
            summary["corp_nature_dist"] = (
                df["NATURE_OF_FACILITY"].value_counts().to_dict()
            )
    return summary


# =============================================================================
# EXCEL EXPORT
# =============================================================================


def export_to_excel(
    all_exc: list[ExceptionLog], datasets: dict, meta: dict, output_path: str
):
    """
    Exports multi-sheet findings workbook.
    all_exc: list of ExceptionLog objects (one per month, or single)
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    print(f"\n[Export] Writing → {output_path}")

    # Combine all exceptions
    full_df = (
        pd.concat([e.to_df() for e in all_exc], ignore_index=True)
        if all_exc
        else pd.DataFrame()
    )

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:

        # ── Sheet 1: Executive Summary ──────────────────────────────────────
        exec_rows = [
            ("FI Code", meta.get("fi_code", "N/A")),
            ("Reporting Period", str(meta.get("as_of_date", "N/A"))),
            ("File Version", meta.get("version", "N/A")),
            ("Report Generated", datetime.now().strftime("%Y-%m-%d %H:%M")),
            ("Total Exceptions", len(full_df)),
            (
                "CRITICAL",
                (
                    len(full_df[full_df["Severity"] == "CRITICAL"])
                    if not full_df.empty
                    else 0
                ),
            ),
            (
                "HIGH",
                len(full_df[full_df["Severity"] == "HIGH"]) if not full_df.empty else 0,
            ),
            (
                "MEDIUM",
                (
                    len(full_df[full_df["Severity"] == "MEDIUM"])
                    if not full_df.empty
                    else 0
                ),
            ),
            (
                "LOW",
                len(full_df[full_df["Severity"] == "LOW"]) if not full_df.empty else 0,
            ),
            ("", ""),
            ("Full Detail Folder", str(Path(output_path).stem) + "_DETAIL/"),
            (
                "Note",
                "Excel has sample (top 100/obs). Full detail in per-observation CSVs above.",
            ),
        ]
        pd.DataFrame(exec_rows, columns=["Item", "Value"]).to_excel(
            writer, sheet_name="Executive Summary", index=False
        )

        # ── Sheet 2: Observation Summary ────────────────────────────────────
        if not full_df.empty:
            obs_summ = (
                full_df.groupby(
                    ["Observation", "Obs_Label", "Severity", "Record_Type", "Month"]
                )
                .size()
                .reset_index(name="Exception_Count")
                .sort_values(["Observation", "Month"])
            )
            obs_summ.to_excel(writer, sheet_name="Observation Summary", index=False)

        # ── Sheet 3: Exception Detail (sample per observation) ───────────
        #    Full detail goes to CSV (Excel row limit is ~1M, we may have millions)
        if not full_df.empty:
            # Write top 100 examples per observation to Excel for quick review
            sample_frames = []
            for obs_name, obs_grp in full_df.groupby("Observation"):
                sample_frames.append(obs_grp.head(100))
            sample_df = pd.concat(sample_frames, ignore_index=True)
            sample_df.to_excel(
                writer, sheet_name="Exception Detail (Sample)", index=False
            )

            # Write per-observation CSV files into a subfolder
            detail_dir = Path(output_path).stem + "_DETAIL"
            detail_path = Path(output_path).parent / detail_dir
            detail_path.mkdir(parents=True, exist_ok=True)
            print(f"[Export] Writing per-observation CSVs → {detail_path}/")
            for obs_name, obs_grp in full_df.groupby("Observation"):
                # Clean observation name for filename
                safe_name = re.sub(r"[^\w\-]", "_", str(obs_name))
                csv_path = detail_path / f"{safe_name}.csv"
                obs_grp.to_csv(csv_path, index=False, encoding="utf-8-sig")
                print(f"  {safe_name:45s} → {len(obs_grp):>10,} rows")

        # ── Sheet 3b: Pivot — Observation × Month ──────────────────────────
        if not full_df.empty and "Month" in full_df.columns:
            pivot = (
                full_df.groupby(["Observation", "Obs_Label", "Severity", "Month"])
                .size()
                .reset_index(name="Count")
            )
            try:
                pivot_wide = pivot.pivot_table(
                    index=["Observation", "Obs_Label", "Severity"],
                    columns="Month",
                    values="Count",
                    fill_value=0,
                    aggfunc="sum",
                ).reset_index()
                pivot_wide.to_excel(writer, sheet_name="Obs x Month Pivot", index=False)
            except Exception:
                pivot.to_excel(writer, sheet_name="Obs x Month Pivot", index=False)

        # ── Sheet 4: Portfolio Summary ───────────────────────────────────────
        port = portfolio_summary(datasets)
        port_rows = []
        for k, v in port.items():
            if isinstance(v, dict):
                for sk, sv in v.items():
                    port_rows.append({"Metric": f"{k} | {sk}", "Value": sv})
            else:
                port_rows.append({"Metric": k, "Value": v})
        if port_rows:
            pd.DataFrame(port_rows).to_excel(
                writer, sheet_name="Portfolio Summary", index=False
            )

        # ── Sheet 5: NPL Summary ─────────────────────────────────────────────
        npl_rows = []
        for rt, seg, bkey, prin in [
            (
                "I_LD",
                "Individual",
                "INDIVIDUAL_BRWR_CODE",
                "TOTAL_PRINCIPAL_OUTSTANDING_AMOUNT",
            ),
            ("C_LD", "Corporate", "CORPORATE_BRWR_CODE", "TOTAL_PRINCIPAL_AMOUNT"),
        ]:
            if rt not in datasets or "LOAN_CLASS" not in datasets[rt].columns:
                continue
            df = datasets[rt]
            grp_cols = {"Count": (bkey, "count")}
            if prin in df.columns:
                grp_cols["Total_Principal"] = (prin, "sum")
            if "LOAN_PROVISION_AMOUNT" in df.columns:
                grp_cols["Total_Provision"] = ("LOAN_PROVISION_AMOUNT", "sum")
            grp = df.groupby("LOAN_CLASS").agg(**grp_cols).reset_index()
            grp["Segment"] = seg
            npl_rows.append(grp)
        if npl_rows:
            pd.concat(npl_rows).to_excel(writer, sheet_name="NPL Summary", index=False)

        # ── Sheet 6: Write-Off Summary ───────────────────────────────────────
        wo_rows = []
        for rt, bkey, seg in [
            ("I_LW", "INDIVIDUAL_BRWR_CODE", "Individual"),
            ("C_LW", "CORPORATE_BRWR_CODE", "Corporate"),
        ]:
            if rt not in datasets:
                continue
            df = datasets[rt].copy()
            for c in [
                "WRITEOFF_PRINCIPAL_AMOUNT",
                "WRITEOFF_MARKUP_AMOUNT",
                "WRITEOFF_OTHER_AMOUNT",
                "WRITEOFF_RECOVERY_AMOUNT",
            ]:
                if c not in df.columns:
                    df[c] = np.nan
            df["TOTAL_WRITEOFF"] = (
                df["WRITEOFF_PRINCIPAL_AMOUNT"].fillna(0)
                + df["WRITEOFF_MARKUP_AMOUNT"].fillna(0)
                + df["WRITEOFF_OTHER_AMOUNT"].fillna(0)
            )
            wo_type_col = "WRITEOFF_TYPE" if "WRITEOFF_TYPE" in df.columns else None
            if wo_type_col:
                grp = (
                    df.groupby(wo_type_col)
                    .agg(
                        Count=(bkey, "count"),
                        Total_WriteOff=("TOTAL_WRITEOFF", "sum"),
                        Total_Recovery=("WRITEOFF_RECOVERY_AMOUNT", "sum"),
                    )
                    .reset_index()
                )
                grp["Segment"] = seg
                wo_rows.append(grp)
        if wo_rows:
            pd.concat(wo_rows).to_excel(
                writer, sheet_name="WriteOff Summary", index=False
            )

    # Apply basic formatting
    _format_workbook(output_path)
    print(f"[Export] Complete → {output_path}")


def _format_workbook(path: str):
    """Apply header formatting to all sheets."""
    from openpyxl import load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    HDR_FILL = PatternFill("solid", start_color="1F4E79")
    HDR_FONT = Font(bold=True, color="FFFFFF", size=10)
    SEV_COLORS = {
        "CRITICAL": "C00000",
        "HIGH": "FF0000",
        "MEDIUM": "FFC000",
        "LOW": "92D050",
    }

    wb = load_workbook(path)
    for ws in wb.worksheets:
        # Header row
        for cell in ws[1]:
            cell.font = HDR_FONT
            cell.fill = HDR_FILL
            cell.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.row_dimensions[1].height = 30

        # Auto-width columns (cap at 60)
        for col_idx, col in enumerate(ws.columns, 1):
            max_len = max((len(str(c.value or "")) for c in col), default=10)
            ws.column_dimensions[get_column_letter(col_idx)].width = min(
                max_len + 4, 60
            )

        # Colour Severity column if present
        if ws.title in ("Exception Detail (Sample)", "Observation Summary"):
            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    if (
                        cell.column_letter
                        and ws.cell(1, cell.column).value == "Severity"
                    ):
                        sev = str(cell.value or "")
                        if sev in SEV_COLORS:
                            cell.fill = PatternFill(
                                "solid", start_color=SEV_COLORS[sev]
                            )
                            cell.font = Font(bold=True, color="FFFFFF", size=9)

        # Freeze header row
        ws.freeze_panes = "A2"
    wb.save(path)


# =============================================================================
# MAIN ORCHESTRATOR
# =============================================================================


def run_ecib_audit(
    ecib_files,  # str (single file) OR dict {month_label: filepath}
    output_path: str = "eCIB_Audit_Findings.xlsx",
) -> dict:
    """
    Run the complete eCIB audit framework against one or multiple monthly files.

    This refactored entry point delegates observation execution to
    engine.runner.run_all_observations. Legacy observation modules under
    the observations/ package (which expect run(datasets, exc, months_data=None))
    are wrapped with lightweight adapters that translate ExceptionLog outputs
    into the standardized list-of-dicts expected by the runner.

    Returns
    -------
    dict with keys: datasets, exceptions, meta, portfolio
    """
    print("=" * 70)
    print("eCIB INTERNAL AUDIT ANALYTICS FRAMEWORK v2.0")
    print(f"Run : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # Load legacy observation plug-ins from the observations/ folder
    try:
        # Preferred top-level helper
        from observations import load_observations  # type: ignore
    except Exception:
        load_observations = None

    legacy_modules = []
    if callable(load_observations):
        try:
            legacy_modules = load_observations()
        except Exception:
            legacy_modules = []
    else:
        # As a fallback, use the runner's discovery across the known package
        try:
            from engine import runner as _runner

            legacy_modules = _runner._discover(pkgs=("observations",))
        except Exception:
            legacy_modules = []

    print(f"Observations loaded : {len(legacy_modules)} modules from observations/")

    # Normalise input
    if isinstance(ecib_files, str):
        months_map = {"Single": ecib_files}
    else:
        months_map = ecib_files

    # First pass: load all datasets for all months (needed for cross-month checks)
    all_datasets: dict[str, dict] = {}
    for month_lbl, filepath in months_map.items():
        print(f"\n{'─'*60}")
        print(f"Processing load : {month_lbl} — {Path(filepath).name}")
        print(f"{'─'*60}")

        if os.path.isdir(filepath):
            datasets = load_split_files(filepath)
        else:
            datasets = eCIBParser(filepath).parse()
        all_datasets[month_lbl] = datasets

    # Header meta (from first/only month)
    meta: dict = {}
    for month_lbl, datasets in all_datasets.items():
        if not meta and "H" in datasets and not datasets["H"].empty:
            h = datasets["H"].iloc[0]
            meta = {
                "fi_code": h.get("FI_CODE", "N/A"),
                "as_of_date": h.get("AS_OF_DATE", "N/A"),
                "version": h.get("VERSION", "N/A"),
            }
            print(
                f"  FI_CODE : {meta['fi_code']}  |  "
                f"AS_OF_DATE : {meta['as_of_date']}  |  "
                f"VERSION : {meta['version']}"
            )
            break

    # Build adapter wrappers for legacy modules so they conform to the new runner
    def make_wrapper(mod):
        name = getattr(mod, "__name__", getattr(mod, "OBSERVATION_ID", str(mod)))
        wrapper = types.SimpleNamespace()
        wrapper.__name__ = name
        wrapper.CROSS_MONTH_ONLY = getattr(mod, "CROSS_MONTH_ONLY", False)

        def wrapper_run(datasets, shared: SharedContext, months_data=None):
            # Legacy modules write into ExceptionLog instances - create one per call
            # Inject ExceptionLog into module namespace for legacy code that references it
            if not hasattr(mod, "ExceptionLog"):
                setattr(mod, "ExceptionLog", ExceptionLog)
            exc = ExceptionLog(month=str(shared.config.get("current_month", "")))
            try:
                # Call legacy signature: run(datasets, exc, months_data=None)
                sig = inspect.signature(getattr(mod, "run"))
                if len(sig.parameters) >= 3:
                    mod.run(datasets, exc, months_data=months_data)
                else:
                    mod.run(datasets, exc)
            except Exception as e:
                # Convert crash into a single critical observation row
                shared.logger.exception("Legacy observation %s failed", name)
                return [
                    {
                        "Observation": getattr(mod, "OBSERVATION_ID", name),
                        "Obs_Label": getattr(mod, "LABEL", ""),
                        "Severity": "CRITICAL",
                        "Record_Type": "",
                        "Field_1": "",
                        "Field_2": "",
                        "Borrower_Key": "",
                        "Branch_Code": "",
                        "Loan_Account_No": "",
                        "Detail": f"Observation crashed: {e}",
                        "Month": exc.month,
                    }
                ]

            df = exc.to_df()
            out = []
            if df is None or df.empty:
                return out
            for _, row in df.iterrows():
                out.append({col: row.get(col, "") for col in ExceptionLog.COLS})
            return out

        wrapper.run = wrapper_run
        return wrapper

    wrappers = [make_wrapper(m) for m in legacy_modules]

    # Initialize shared context for runner
    shared = SharedContext()

    all_exc: list[ExceptionLog] = []

    # Run per-month observations
    per_month_wrappers = [
        w
        for w, m in zip(wrappers, legacy_modules)
        if not getattr(m, "CROSS_MONTH_ONLY", False)
    ]
    for month_lbl, datasets in all_datasets.items():
        print(f"\n{'─'*60}")
        print(f"Running observations for : {month_lbl}")
        print(f"{'─'*60}")
        shared.config["current_month"] = month_lbl

        results = run_all_observations(
            datasets,
            shared=shared,
            months_data=all_datasets,
            modules=per_month_wrappers,
        )

        # Convert runner results back into ExceptionLog for compatibility with export
        exc = ExceptionLog(month=month_lbl)
        for r in results:
            exc._rows.append({col: r.get(col, "") for col in ExceptionLog.COLS})

        exc_df = exc.to_df()
        print(f"\n  Exceptions logged : {len(exc_df):,}")
        if not exc_df.empty:
            try:
                print(exc_df.groupby("Severity").size().to_string())
            except Exception:
                pass

        all_exc.append(exc)

    # Cross-month observations
    cross_wrappers = [
        w
        for w, m in zip(wrappers, legacy_modules)
        if getattr(m, "CROSS_MONTH_ONLY", False)
    ]
    if len(all_datasets) > 1 and cross_wrappers:
        print(f"\n{'─'*60}")
        print(f"Running cross-month observations ({len(all_datasets)} months)")
        print(f"{'─'*60}")
        shared.config["current_month"] = "Cross-Month"

        results = run_all_observations(
            all_datasets,
            shared=shared,
            months_data=all_datasets,
            modules=cross_wrappers,
        )

        cross_exc = ExceptionLog(month="Cross-Month")
        for r in results:
            cross_exc._rows.append({col: r.get(col, "") for col in ExceptionLog.COLS})
        all_exc.append(cross_exc)

    # Use last month's datasets as reference for export
    last_month = list(all_datasets.keys())[-1]
    datasets = all_datasets[last_month]

    # Export
    export_to_excel(all_exc, datasets, meta, output_path)

    # Console summary
    combined = pd.concat([e.to_df() for e in all_exc], ignore_index=True)
    print(f"\n{'='*70}")
    print("COMBINED EXCEPTION SUMMARY")
    print(f"{'='*70}")
    if not combined.empty:
        summ = (
            combined.groupby(["Observation", "Obs_Label", "Severity"])
            .size()
            .reset_index(name="Count")
            .sort_values(["Observation", "Count"], ascending=[True, False])
        )
        print(summ.to_string(index=False))
    print(f"\nTotal exceptions : {len(combined):,}")
    print(f"Output           : {output_path}")
    print("=" * 70)

    return {
        "datasets": datasets,
        "exceptions": all_exc,
        "meta": meta,
        "portfolio": portfolio_summary(datasets),
    }


# =============================================================================
# IMPALA SQL — aligned to exact column names
# =============================================================================

IMPALA_SQL = """
-- ================================================================
-- eCIB AUDIT SQL QUERIES (Impala/Hive compatible)
-- Table names: ecib_<record_type_lower> e.g. ecib_i_ld, ecib_c_ld
-- All field names from eCIB_Column_Headers_Product_wise.xlsx
-- ================================================================

-- OBS2a: Provision > Principal (Individual)
SELECT individual_brwr_code, branch_code, loan_account_no,
       loan_class, loan_provision_amount, total_principal_outstanding_amount
FROM ecib_i_ld
WHERE loan_provision_amount > total_principal_outstanding_amount
  AND loan_provision_amount IS NOT NULL
  AND total_principal_outstanding_amount IS NOT NULL
ORDER BY loan_provision_amount DESC;

-- OBS2b: Provision held, Principal = 0 (Individual)
SELECT individual_brwr_code, branch_code, loan_account_no,
       loan_provision_amount, total_principal_outstanding_amount
FROM ecib_i_ld
WHERE loan_provision_amount > 0
  AND COALESCE(total_principal_outstanding_amount, 0) = 0;

-- OBS2c: NPL with zero/null provision (both segments)
SELECT 'Individual' AS segment, individual_brwr_code AS brwr_code,
       loan_account_no, loan_class, loan_provision_amount,
       total_principal_outstanding_amount AS principal_os
FROM ecib_i_ld
WHERE loan_class IN ('S','D','L')
  AND COALESCE(loan_provision_amount, 0) = 0
UNION ALL
SELECT 'Corporate', corporate_brwr_code, loan_account_no,
       loan_class, loan_provision_amount, total_principal_amount
FROM ecib_c_ld
WHERE loan_class IN ('S','D','L')
  AND COALESCE(loan_provision_amount, 0) = 0
ORDER BY segment, loan_class;

-- OBS3: Collateral < Principal Outstanding (Corporate)
SELECT ld.corporate_brwr_code, ld.loan_account_no, ld.branch_code,
       ld.secured, ld.total_principal_amount AS principal_os,
       COALESCE(SUM(lc.collateral_value_amount),0) AS total_collateral,
       ROUND(COALESCE(SUM(lc.collateral_value_amount),0)
             / NULLIF(ld.total_principal_amount,0), 4) AS lctv_ratio
FROM ecib_c_ld ld
LEFT JOIN ecib_c_lc lc
  ON ld.corporate_brwr_code = lc.corporate_brwr_code
 AND ld.loan_account_no     = lc.loan_account_no
 AND ld.branch_code         = lc.branch_code
WHERE ld.secured = 'S'
GROUP BY ld.corporate_brwr_code, ld.loan_account_no,
         ld.branch_code, ld.secured, ld.total_principal_amount
HAVING total_collateral < principal_os
ORDER BY lctv_ratio ASC;

-- OBS4a: TOTAL_LIMIT = 1 with non-zero principal (Individual)
SELECT individual_brwr_code, branch_code, loan_account_no,
       total_limit, total_principal_outstanding_amount
FROM ecib_i_ld
WHERE total_limit = 1
  AND total_principal_outstanding_amount > 0;

-- OBS4c: Limit < Principal (Corporate)
SELECT corporate_brwr_code, branch_code, loan_account_no,
       total_limit_amount, total_principal_amount,
       ROUND((total_principal_amount - total_limit_amount)/1e7, 2) AS excess_crore
FROM ecib_c_ld
WHERE total_principal_amount > total_limit_amount
  AND total_principal_amount IS NOT NULL
  AND total_limit_amount IS NOT NULL
ORDER BY excess_crore DESC;

-- OBS5a: Regular class with 365+ overdue (Corporate)
SELECT corporate_brwr_code, branch_code, loan_account_no, loan_class,
       overdue_365_principal_amount, overdue_365_markup_amount,
       overdue_365_other_amount, due_since
FROM ecib_c_ld
WHERE loan_class = 'R'
  AND (COALESCE(overdue_365_principal_amount,0) +
       COALESCE(overdue_365_markup_amount,0) +
       COALESCE(overdue_365_other_amount,0)) > 0
ORDER BY overdue_365_principal_amount DESC;

-- OBS5b: NPL with no overdue amounts (Individual)
SELECT individual_brwr_code, branch_code, loan_account_no, loan_class,
       overdue_30_plus_amount, overdue_60_plus_amount,
       overdue_90_plus_amount, overdue_180_plus_amount
FROM ecib_i_ld
WHERE loan_class IN ('S','D','L')
  AND COALESCE(overdue_30_plus_amount,0) = 0
  AND COALESCE(overdue_60_plus_amount,0) = 0
  AND COALESCE(overdue_90_plus_amount,0) = 0
  AND COALESCE(overdue_180_plus_amount,0) = 0;

-- OBS5c: Provision on Regular loans
SELECT individual_brwr_code AS brwr_code, loan_account_no,
       loan_class, loan_provision_amount, 'Individual' AS segment
FROM ecib_i_ld
WHERE loan_class = 'R' AND loan_provision_amount > 0
UNION ALL
SELECT corporate_brwr_code, loan_account_no,
       loan_class, loan_provision_amount, 'Corporate'
FROM ecib_c_ld
WHERE loan_class = 'R' AND loan_provision_amount > 0;

-- OBS6: Duplicate LOAN_ACCOUNT_NO across multiple borrowers (Individual)
SELECT branch_code, loan_account_no,
       COUNT(DISTINCT individual_brwr_code) AS distinct_borrowers,
       GROUP_CONCAT(individual_brwr_code, ', ') AS borrower_list
FROM ecib_i_ld
GROUP BY branch_code, loan_account_no
HAVING COUNT(DISTINCT individual_brwr_code) > 1
ORDER BY distinct_borrowers DESC;

-- OBS13: Loan Date = Maturity Date
SELECT 'Individual' AS segment,
       individual_brwr_code AS brwr_code, loan_account_no,
       loan_date, maturity_date
FROM ecib_i_ld
WHERE loan_date = maturity_date
  AND loan_date IS NOT NULL
UNION ALL
SELECT 'Corporate', corporate_brwr_code, loan_account_no,
       loan_date, maturity_date
FROM ecib_c_ld
WHERE loan_date = maturity_date
  AND loan_date IS NOT NULL;

-- OBS16: Application status date before application date
SELECT individual_brwr_code, loan_account_no, branch_code,
       application_date, status_date, status, amount
FROM ecib_i_a
WHERE status_date < application_date
  AND status_date IS NOT NULL
  AND application_date IS NOT NULL
ORDER BY application_date;

-- OBS20: Gender-Title mismatch (Individual)
SELECT individual_brwr_code, name, title, gender, cnic
FROM ecib_i_p
WHERE (title = 'MR' AND gender = 'F')
   OR (title IN ('MRS','MS','MISS','MST') AND gender = 'M')
ORDER BY title;

-- Portfolio NPL summary by class
SELECT loan_class, financial_mode,
       COUNT(*) AS facility_count,
       ROUND(SUM(total_principal_outstanding_amount)/1e7, 2) AS os_crore,
       ROUND(SUM(loan_provision_amount)/1e7, 2) AS prov_crore,
       ROUND(SUM(loan_provision_amount)
             / NULLIF(SUM(total_principal_outstanding_amount),0) * 100, 2) AS coverage_pct
FROM ecib_i_ld
GROUP BY loan_class, financial_mode
ORDER BY loan_class, financial_mode;
"""


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) >= 2 and sys.argv[1] == "split":
        if len(sys.argv) < 3:
            print(
                "Usage: python ecib_analytics_v3.py split <raw_ecib.csv> [output_dir]"
            )
            sys.exit(0)
        out_d = sys.argv[3] if len(sys.argv) > 3 else None
        split_ecib_csv(sys.argv[2], out_d)
        sys.exit(0)

    if len(sys.argv) >= 2 and sys.argv[1] == "load-split":
        if len(sys.argv) < 3:
            print(
                "Usage: python ecib_analytics_v3.py load-split <split_dir> [output.xlsx]"
            )
            sys.exit(0)
        ds = load_split_files(sys.argv[2])
        out = sys.argv[3] if len(sys.argv) > 3 else "eCIB_Audit_Findings.xlsx"
        # Wrap in single-month run
        from pathlib import Path

        run_ecib_audit({Path(sys.argv[2]).name: sys.argv[2]}, out)
        sys.exit(0)

    if len(sys.argv) < 2:
        print("Usage:")
        print("  Single file : python ecib_analytics_v3.py <file.csv> [output.xlsx]")
        print(
            "  Multi-month : python ecib_analytics_v3.py Jul-25:jul.csv Aug-25:aug.csv [output.xlsx]"
        )
        print(
            "  Split raw   : python ecib_analytics_v3.py split <raw_ecib.csv> [output_dir]"
        )
        sys.exit(0)

    args = sys.argv[1:]
    output = "eCIB_Audit_Findings.xlsx"

    # Detect if last arg is an output file (no colon separator)
    if not args[-1].endswith(".csv") and ":" not in args[-1]:
        output = args[-1]
        args = args[:-1]

    if len(args) == 1 and ":" not in args[0]:
        # Single file
        run_ecib_audit(args[0], output)
    else:
        # Multi-month dict
        months = {}
        for arg in args:
            if ":" in arg:
                lbl, path = arg.split(":", 1)
                months[lbl.strip()] = path.strip()
            else:
                months[Path(arg).stem] = arg
        run_ecib_audit(months, output)

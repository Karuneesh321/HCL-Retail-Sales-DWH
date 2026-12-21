
"""
Retail Sales Data Warehouse - Customer Cleaning

Project: HCL Model Hackathon - Day 01
Author: Deekshith R

Purpose:
    Clean customer master data while preserving
    customer identifiers and maintaining an audit trail.
"""

import logging
from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORT_DIR = ROOT_DIR / "reports" / "etl"

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

REQUIRED_COLUMNS = [
    "customer_id",
    "customer_name",
    "Email",
    "City",
    "State",
    "registration_date",
]

CITY_STATE_MAP = {
    "Bengaluru": "Karnataka",
    "Mysuru": "Karnataka",
    "Belagavi": "Karnataka",
    "Mumbai": "Maharashtra",
    "Pune": "Maharashtra",
    "Chennai": "Tamil Nadu",
    "Coimbatore": "Tamil Nadu",
    "Hyderabad": "Telangana",
    "Kochi": "Kerala",
    "Ahmedabad": "Gujarat",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# 2. CUSTOMER CLEANING FUNCTION
# ============================================================

def clean_customers(raw_df):

    df = raw_df.copy()

    missing_columns = (
        set(REQUIRED_COLUMNS) - set(df.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing customer columns: {missing_columns}"
        )

    audit = []
    rejected_records = []

    initial_rows = len(df)

    # --------------------------------------------------------
    # Audit helper
    # --------------------------------------------------------

    def record_change(
        index,
        column,
        old_value,
        new_value,
        action,
    ):

        audit.append({
            "row_index": index,
            "customer_id": df.at[index, "customer_id"],
            "column": column,
            "old_value": old_value,
            "new_value": new_value,
            "action": action,
        })

    # --------------------------------------------------------
    # 3. Remove exact duplicates
    # --------------------------------------------------------

    duplicate_mask = df.duplicated()

    for index in df.index[duplicate_mask]:

        record_change(
            index,
            "ALL",
            "Duplicate record",
            None,
            "REMOVE_EXACT_DUPLICATE",
        )

    df = df.loc[~duplicate_mask].copy()

    # --------------------------------------------------------
    # 4. Normalize text fields
    # --------------------------------------------------------

    for column in [
        "customer_id",
        "customer_name",
        "Email",
        "City",
        "State",
    ]:

        original = df[column].astype("string")

        normalized = original.str.strip()

        normalized = normalized.replace("", pd.NA)

        if column in ["City", "State"]:
            normalized = normalized.str.title()

        if column == "Email":
            normalized = normalized.str.lower()

        changed = (
            original.fillna("") != normalized.fillna("")
        )

        for index in df.index[changed]:

            record_change(
                index,
                column,
                original.loc[index],
                normalized.loc[index],
                "NORMALIZE_TEXT",
            )

        df[column] = normalized

    # --------------------------------------------------------
    # 5. Handle missing customer names
    # --------------------------------------------------------

    missing_names = df["customer_name"].isna()

    for index in df.index[missing_names]:

        record_change(
            index,
            "customer_name",
            None,
            "Unknown Customer",
            "FILL_MISSING_NAME",
        )

    df["customer_name"] = df[
        "customer_name"
    ].fillna("Unknown Customer")

    # --------------------------------------------------------
    # 6. Validate email addresses
    # --------------------------------------------------------

    invalid_email = (
        df["Email"].notna()
        & ~df["Email"].str.fullmatch(
            EMAIL_PATTERN,
            na=False,
        )
    )

    for index in df.index[invalid_email]:

        record_change(
            index,
            "Email",
            df.at[index, "Email"],
            None,
            "NULL_INVALID_EMAIL",
        )

    df.loc[invalid_email, "Email"] = pd.NA

    # --------------------------------------------------------
    # 7. Flag inconsistent city-state combinations
    # --------------------------------------------------------

    expected_state = df["City"].map(CITY_STATE_MAP)

    inconsistent_location = (
        expected_state.notna()
        & df["State"].notna()
        & (df["State"] != expected_state)
    )

    for index in df.index[inconsistent_location]:

        record_change(
            index,
            "State",
            df.at[index, "State"],
            None,
            "FLAG_LOCATION_FOR_REVIEW",
        )

    # Do not automatically overwrite location values.
    # The original correct city or state is uncertain.

    # --------------------------------------------------------
    # 8. Validate registration dates
    # --------------------------------------------------------

    parsed_dates = pd.to_datetime(
        df["registration_date"],
        format="%Y-%m-%d",
        errors="coerce",
    )

    invalid_dates = parsed_dates.isna()

    missing_ids = df["customer_id"].isna()

    reject_mask = invalid_dates | missing_ids

    for index in df.index[reject_mask]:

        reasons = []

        if missing_ids.loc[index]:
            reasons.append("Missing customer ID")

        if invalid_dates.loc[index]:
            reasons.append("Invalid registration date")

        record = df.loc[index].to_dict()

        record["source_row_index"] = index
        record["rejection_reason"] = "; ".join(reasons)

        rejected_records.append(record)

        record_change(
            index,
            "ALL",
            "Invalid customer record",
            None,
            "REJECT_INVALID_RECORD",
        )

    df["registration_date"] = (
        parsed_dates.dt.strftime("%Y-%m-%d")
    )

    df = df.loc[~reject_mask].copy()

    # --------------------------------------------------------
    # 9. Resolve remaining duplicate customer IDs
    # --------------------------------------------------------

    # Prefer records with more populated fields.
    # Preserve source order when completeness is equal.

    df["_completeness"] = (
        df[REQUIRED_COLUMNS].notna().sum(axis=1)
    )

    df = df.sort_values(
        "_completeness",
        ascending=False,
        kind="stable",
    )

    duplicate_ids = df.duplicated(
        subset=["customer_id"],
        keep="first",
    )

    for index in df.index[duplicate_ids]:

        record = df.loc[index, REQUIRED_COLUMNS].to_dict()

        record["source_row_index"] = index
        record["rejection_reason"] = (
            "Duplicate customer business key"
        )

        rejected_records.append(record)

        record_change(
            index,
            "customer_id",
            df.at[index, "customer_id"],
            None,
            "REMOVE_DUPLICATE_CUSTOMER_ID",
        )

    df = df.loc[~duplicate_ids].copy()

    df = df.drop(columns=["_completeness"])

    # --------------------------------------------------------
    # 10. Final quality checks
    # --------------------------------------------------------

    df = df[REQUIRED_COLUMNS]

    df = df.sort_values(
        "customer_id"
    ).reset_index(drop=True)

    if df["customer_id"].isna().any():
        raise ValueError("Missing customer IDs remain")

    if df["customer_id"].duplicated().any():
        raise ValueError("Duplicate customer IDs remain")

    if df["customer_name"].isna().any():
        raise ValueError("Missing customer names remain")

    valid_emails = df["Email"].dropna()

    if not valid_emails.str.fullmatch(
        EMAIL_PATTERN
    ).all():
        raise ValueError("Invalid email addresses remain")

    audit_df = pd.DataFrame(
        audit,
        columns=[
            "row_index",
            "customer_id",
            "column",
            "old_value",
            "new_value",
            "action",
        ],
    )

    rejected_df = pd.DataFrame(
        rejected_records,
        columns=REQUIRED_COLUMNS + [
            "source_row_index",
            "rejection_reason",
        ],
    )

    summary = {
        "raw_records": initial_rows,
        "clean_records": len(df),
        "removed_exact_duplicates": int(
            duplicate_mask.sum()
        ),
        "rejected_records": len(rejected_df),
        "missing_names_filled": int(
            missing_names.sum()
        ),
        "invalid_emails_nullified": int(
            invalid_email.sum()
        ),
        "location_review_flags": int(
            inconsistent_location.sum()
        ),
        "remaining_missing_emails": int(
            df["Email"].isna().sum()
        ),
        "audit_events": len(audit_df),
    }

    if (
        initial_rows
        != len(df)
        + int(duplicate_mask.sum())
        + len(rejected_df)
    ):
        raise ValueError(
            "Customer record reconciliation failed"
        )

    return df, audit_df, rejected_df, summary


# ============================================================
# 11. MAIN EXECUTION
# ============================================================

def main():

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    logger.info("Starting customer data cleaning")

    raw_df = pd.read_csv(
        RAW_DIR / "customers.csv"
    )

    clean_df, audit_df, rejected_df, summary = (
        clean_customers(raw_df)
    )

    clean_df.to_csv(
        PROCESSED_DIR / "customers_clean.csv",
        index=False,
    )

    audit_df.to_csv(
        REPORT_DIR / "customer_cleaning_audit.csv",
        index=False,
    )

    rejected_df.to_csv(
        REPORT_DIR / "customer_rejected_records.csv",
        index=False,
    )

    pd.DataFrame([summary]).to_csv(
        REPORT_DIR / "customer_cleaning_summary.csv",
        index=False,
    )

    print("\n" + "=" * 65)
    print("CUSTOMER DATA CLEANING SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        label = key.replace("_", " ").title()

        print(f"{label:<40}: {value}")

    print("=" * 65)

    print("PASS: Customer record reconciliation")
    print("PASS: Customer ID uniqueness")
    print("PASS: Non-null customer IDs")
    print("PASS: Email format for populated emails")

    logger.info(
        "Customer cleaning completed successfully"
    )


if __name__ == "__main__":
    main()

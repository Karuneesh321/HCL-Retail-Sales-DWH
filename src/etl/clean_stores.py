
"""
Retail Sales Data Warehouse - Store Cleaning

Project: HCL Model Hackathon - Day 01
Author: Deekshith R

Purpose:
    Clean and validate store master data,
    standardize location information,
    and maintain an auditable cleaning process.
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

REQUIRED_COLUMNS = [
    "store_id",
    "store_name",
    "city",
    "state",
    "store_manager",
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
# 2. STORE CLEANING FUNCTION
# ============================================================

def clean_stores(raw_df):

    df = raw_df.copy()

    missing_columns = (
        set(REQUIRED_COLUMNS) - set(df.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing store columns: {missing_columns}"
        )

    initial_rows = len(df)

    audit = []
    rejected_records = []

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
            "store_id": df.at[index, "store_id"],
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

    normalized_ids = df["store_id"].astype("string").str.strip().replace("", pd.NA)
    duplicate_ids = normalized_ids.notna() & normalized_ids.duplicated(keep=False)

    for index in df.index[duplicate_ids]:

        record = df.loc[index].to_dict()

        record["source_row_index"] = index

        record["rejection_reason"] = (
            "Conflicting store business key"
        )

        rejected_records.append(record)

        record_change(
            index,
            "store_id",
            df.at[index, "store_id"],
            None,
            "REJECT_CONFLICTING_STORE_ID",
        )

    df = df.loc[~duplicate_ids].copy()

    # --------------------------------------------------------
    # 4. Normalize text fields
    # --------------------------------------------------------

    for column in REQUIRED_COLUMNS:

        original = df[column].astype("string")

        normalized = original.str.strip()

        normalized = normalized.replace(
            "",
            pd.NA,
        )

        if column in ["city", "state"]:
            normalized = normalized.str.title()

        changed = (
            original.fillna("")
            != normalized.fillna("")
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
    # 5. Handle missing store names
    # --------------------------------------------------------

    missing_names = df["store_name"].isna()

    for index in df.index[missing_names]:

        record_change(
            index,
            "store_name",
            None,
            "Unknown Store",
            "FILL_MISSING_STORE_NAME",
        )

    df["store_name"] = df[
        "store_name"
    ].fillna("Unknown Store")

    # --------------------------------------------------------
    # 6. Handle missing store managers
    # --------------------------------------------------------

    missing_managers = df["store_manager"].isna()

    for index in df.index[missing_managers]:

        record_change(
            index,
            "store_manager",
            None,
            "Unknown Manager",
            "FILL_MISSING_MANAGER",
        )

    df["store_manager"] = df[
        "store_manager"
    ].fillna("Unknown Manager")

    # --------------------------------------------------------
    # 7. Validate mandatory fields
    # --------------------------------------------------------

    missing_ids = df["store_id"].isna()

    missing_cities = df["city"].isna()

    missing_states = df["state"].isna()

    reject_mask = (
        missing_ids
        | missing_cities
        | missing_states
    )

    for index in df.index[reject_mask]:

        reasons = []

        if missing_ids.loc[index]:
            reasons.append("Missing store ID")

        if missing_cities.loc[index]:
            reasons.append("Missing city")

        if missing_states.loc[index]:
            reasons.append("Missing state")

        record = raw_df.loc[index].to_dict()

        record["source_row_index"] = index

        record["rejection_reason"] = "; ".join(
            reasons
        )

        rejected_records.append(record)

        record_change(
            index,
            "ALL",
            "Invalid store record",
            None,
            "REJECT_INVALID_RECORD",
        )

    df = df.loc[~reject_mask].copy()

    # --------------------------------------------------------
    # 8. Conflicting store ID resolution completed
    # --------------------------------------------------------

    # Conflicting IDs quarantined earlier.

    # --------------------------------------------------------
    # 9. Validate city-state relationships
    # --------------------------------------------------------

    expected_states = df["city"].map(
        CITY_STATE_MAP
    )

    location_mismatch = (
        expected_states.notna()
        & (df["state"] != expected_states)
    )

    unknown_cities = expected_states.isna()

    for index in df.index[location_mismatch]:

        record_change(
            index,
            "state",
            df.at[index, "state"],
            df.at[index, "state"],
            "FLAG_LOCATION_MISMATCH",
        )

    for index in df.index[unknown_cities]:

        record_change(
            index,
            "city",
            df.at[index, "city"],
            df.at[index, "city"],
            "FLAG_UNKNOWN_CITY",
        )

    # --------------------------------------------------------
    # 10. Final quality checks
    # --------------------------------------------------------

    df = df[REQUIRED_COLUMNS]

    df = df.sort_values(
        "store_id"
    ).reset_index(drop=True)

    if df["store_id"].isna().any():
        raise ValueError(
            "Missing store IDs remain"
        )

    if df["store_id"].duplicated().any():
        raise ValueError(
            "Duplicate store IDs remain"
        )

    if df[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError(
            "Missing mandatory store values remain"
        )

    # --------------------------------------------------------
    # 11. Generate audit and summary reports
    # --------------------------------------------------------

    audit_df = pd.DataFrame(
        audit,
        columns=[
            "row_index",
            "store_id",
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
        "conflicting_id_records": int(duplicate_ids.sum()),
        "missing_names_filled": int(
            missing_names.sum()
        ),
        "missing_managers_filled": int(
            missing_managers.sum()
        ),
        "location_review_flags": int(
            location_mismatch.sum()
            + unknown_cities.sum()
        ),
        "remaining_missing_values": int(
            df.isna().sum().sum()
        ),
        "remaining_duplicate_ids": int(
            df["store_id"].duplicated().sum()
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
            "Store record reconciliation failed"
        )

    return df, audit_df, rejected_df, summary


# ============================================================
# 12. MAIN EXECUTION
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

    logger.info("Starting store data cleaning")

    raw_df = pd.read_csv(
        RAW_DIR / "stores.csv"
    )

    clean_df, audit_df, rejected_df, summary = (
        clean_stores(raw_df)
    )

    clean_df.to_csv(
        PROCESSED_DIR / "stores_clean.csv",
        index=False,
    )

    audit_df.to_csv(
        REPORT_DIR / "store_cleaning_audit.csv",
        index=False,
    )

    rejected_df.to_csv(
        REPORT_DIR / "store_rejected_records.csv",
        index=False,
    )

    pd.DataFrame([summary]).to_csv(
        REPORT_DIR / "store_cleaning_summary.csv",
        index=False,
    )

    print("\n" + "=" * 65)
    print("STORE DATA CLEANING SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        label = key.replace("_", " ").title()

        print(f"{label:<40}: {value}")

    print("=" * 65)

    print("PASS: Store record reconciliation")
    print("PASS: Store ID uniqueness")
    print("PASS: Non-null store IDs")
    print("PASS: Mandatory store fields")

    if summary["location_review_flags"] == 0:
        print("PASS: City-state consistency")
    else:
        print(
            "WARNING: Store locations require review"
        )

    logger.info(
        "Store cleaning completed successfully"
    )


if __name__ == "__main__":
    main()


"""
Retail Sales Data Warehouse - Product Cleaning

Project: HCL Model Hackathon - Day 01
Author: Deekshith R

Purpose:
    Clean product master data, handle missing values,
    correct invalid prices through documented imputation,
    and maintain a record-level audit trail.
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORT_DIR = ROOT_DIR / "reports" / "etl"

REQUIRED_COLUMNS = [
    "product_id",
    "product_name",
    "category",
    "unit_price",
    "supplier_name",
]

VALID_CATEGORIES = {
    "Electronics",
    "Clothing",
    "Groceries",
    "Home Appliances",
    "Personal Care",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# 2. PRODUCT CLEANING FUNCTION
# ============================================================

def clean_products(raw_df):

    df = raw_df.copy()

    missing_columns = (
        set(REQUIRED_COLUMNS) - set(df.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing product columns: {missing_columns}"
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
            "product_id": df.at[index, "product_id"],
            "column": column,
            "old_value": old_value,
            "new_value": new_value,
            "action": action,
        })

    # --------------------------------------------------------
    # 3. Remove exact duplicate records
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

    normalized_ids = df["product_id"].astype("string").str.strip().replace("", pd.NA)
    duplicate_ids = normalized_ids.notna() & normalized_ids.duplicated(keep=False)

    for index in df.index[duplicate_ids]:

        record = df.loc[index].to_dict()

        record["source_row_index"] = index
        record["rejection_reason"] = (
            "Conflicting product business key"
        )

        rejected_records.append(record)

        record_change(
            index,
            "product_id",
            df.at[index, "product_id"],
            None,
            "REJECT_CONFLICTING_PRODUCT_ID",
        )

    df = df.loc[~duplicate_ids].copy()

    # --------------------------------------------------------
    # 4. Normalize text fields
    # --------------------------------------------------------

    for column in [
        "product_id",
        "product_name",
        "category",
        "supplier_name",
    ]:

        original = df[column].astype("string")

        normalized = original.str.strip()

        normalized = normalized.replace("", pd.NA)

        if column == "category":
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
    # 5. Handle missing product names
    # --------------------------------------------------------

    missing_names = df["product_name"].isna()

    for index in df.index[missing_names]:

        record_change(
            index,
            "product_name",
            None,
            "Unknown Product",
            "FILL_MISSING_PRODUCT_NAME",
        )

    df["product_name"] = df[
        "product_name"
    ].fillna("Unknown Product")

    # --------------------------------------------------------
    # 6. Handle missing supplier names
    # --------------------------------------------------------

    missing_suppliers = df["supplier_name"].isna()

    for index in df.index[missing_suppliers]:

        record_change(
            index,
            "supplier_name",
            None,
            "Unknown Supplier",
            "FILL_MISSING_SUPPLIER",
        )

    df["supplier_name"] = df[
        "supplier_name"
    ].fillna("Unknown Supplier")

    # --------------------------------------------------------
    # 7. Validate product IDs and categories
    # --------------------------------------------------------

    missing_ids = df["product_id"].isna()

    invalid_categories = (
        ~df["category"].isin(VALID_CATEGORIES)
    )

    reject_mask = (
        missing_ids | invalid_categories
    )

    for index in df.index[reject_mask]:

        reasons = []

        if missing_ids.loc[index]:
            reasons.append("Missing product ID")

        if invalid_categories.loc[index]:
            reasons.append("Invalid product category")

        record = df.loc[index].to_dict()

        record["source_row_index"] = index
        record["rejection_reason"] = "; ".join(reasons)

        rejected_records.append(record)

        record_change(
            index,
            "ALL",
            "Invalid product record",
            None,
            "REJECT_INVALID_RECORD",
        )

    df = df.loc[~reject_mask].copy()

    # --------------------------------------------------------
    # 8. Validate and impute product prices
    # --------------------------------------------------------

    original_prices = df["unit_price"].copy()

    df["unit_price"] = pd.to_numeric(
        df["unit_price"],
        errors="coerce",
    ).astype(float)

    valid_price_mask = (
        df["unit_price"].notna()
        & np.isfinite(df["unit_price"])
        & (df["unit_price"] > 0)
    )

    invalid_price_mask = ~valid_price_mask

    valid_products = df.loc[valid_price_mask]

    category_medians = (
        valid_products.groupby("category")[
            "unit_price"
        ].median()
    )

    global_median = (
        valid_products["unit_price"].median()
    )

    imputed_count = 0
    price_rejections = []

    for index in df.index[invalid_price_mask]:

        category = df.at[index, "category"]

        replacement = category_medians.get(
            category,
            global_median,
        )

        if pd.isna(replacement) or replacement <= 0:

            record = df.loc[index].to_dict()

            record["source_row_index"] = index
            record["rejection_reason"] = (
                "No valid price available for imputation"
            )

            rejected_records.append(record)

            price_rejections.append(index)

            record_change(
                index,
                "unit_price",
                original_prices.loc[index],
                None,
                "REJECT_UNRESOLVED_PRICE",
            )

            continue

        replacement = round(float(replacement), 2)

        action = (
            "IMPUTE_CATEGORY_MEDIAN_PRICE"
            if category in category_medians.index
            else "IMPUTE_GLOBAL_MEDIAN_PRICE"
        )

        record_change(
            index,
            "unit_price",
            original_prices.loc[index],
            replacement,
            action,
        )

        df.at[index, "unit_price"] = replacement

        imputed_count += 1

    df = df.drop(index=price_rejections)

    df["unit_price"] = df["unit_price"].round(2)

    # --------------------------------------------------------
    # 9. Conflicting product ID resolution completed
    # --------------------------------------------------------

    # Conflicting IDs quarantined earlier.

    # --------------------------------------------------------
    # 10. Final quality checks
    # --------------------------------------------------------

    df = df[REQUIRED_COLUMNS]

    df = df.sort_values(
        "product_id"
    ).reset_index(drop=True)

    if df["product_id"].isna().any():
        raise ValueError("Missing product IDs remain")

    if df["product_id"].duplicated().any():
        raise ValueError("Duplicate product IDs remain")

    if df["product_name"].isna().any():
        raise ValueError("Missing product names remain")

    if (
        df["unit_price"].isna().any()
        or not np.isfinite(df["unit_price"]).all()
        or (df["unit_price"] <= 0).any()
    ):
        raise ValueError("Invalid product prices remain")

    if not df["category"].isin(
        VALID_CATEGORIES
    ).all():
        raise ValueError("Invalid categories remain")

    if df["supplier_name"].isna().any():
        raise ValueError("Missing supplier names remain")

    # --------------------------------------------------------
    # 11. Prepare audit and summary reports
    # --------------------------------------------------------

    audit_df = pd.DataFrame(
        audit,
        columns=[
            "row_index",
            "product_id",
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
        "missing_suppliers_filled": int(
            missing_suppliers.sum()
        ),
        "invalid_prices_detected": int(
            invalid_price_mask.sum()
        ),
        "prices_imputed": imputed_count,
        "remaining_invalid_prices": int(
            (
                df["unit_price"].isna()
                | (df["unit_price"] <= 0)
            ).sum()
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
            "Product record reconciliation failed"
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

    logger.info("Starting product data cleaning")

    raw_df = pd.read_csv(
        RAW_DIR / "products.csv"
    )

    clean_df, audit_df, rejected_df, summary = (
        clean_products(raw_df)
    )

    clean_df.to_csv(
        PROCESSED_DIR / "products_clean.csv",
        index=False,
        float_format="%.2f",
    )

    audit_df.to_csv(
        REPORT_DIR / "product_cleaning_audit.csv",
        index=False,
    )

    rejected_df.to_csv(
        REPORT_DIR / "product_rejected_records.csv",
        index=False,
    )

    pd.DataFrame([summary]).to_csv(
        REPORT_DIR / "product_cleaning_summary.csv",
        index=False,
    )

    print("\n" + "=" * 65)
    print("PRODUCT DATA CLEANING SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        label = key.replace("_", " ").title()

        print(f"{label:<40}: {value}")

    print("=" * 65)

    print("PASS: Product record reconciliation")
    print("PASS: Product ID uniqueness")
    print("PASS: Non-null product IDs")
    print("PASS: Valid positive product prices")
    print("PASS: Valid product categories")
    print("PASS: Non-null product and supplier names")

    logger.info(
        "Product cleaning completed successfully"
    )


if __name__ == "__main__":
    main()


"""
Retail Sales Data Warehouse - Sales Cleaning

Project: HCL Model Hackathon - Day 01
Author: Deekshith R

Purpose:
    Clean sales transaction lines, enforce referential
    integrity, calculate financial measures, and maintain
    detailed rejection and reconciliation reports.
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
    "transaction_id",
    "customer_id",
    "product_id",
    "store_id",
    "transaction_date",
    "quantity",
    "unit_price",
    "discount",
    "payment_mode",
]

BUSINESS_KEY = [
    "transaction_id",
    "product_id",
]

VALID_PAYMENT_MODES = {
    "UPI",
    "Cash",
    "Credit Card",
    "Debit Card",
}

PAYMENT_MODE_MAP = {
    mode.lower(): mode
    for mode in VALID_PAYMENT_MODES
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# 2. SALES CLEANING FUNCTION
# ============================================================

def clean_sales(
    raw_df,
    customers_df,
    products_df,
    stores_df,
):

    df = raw_df.copy().reset_index(drop=True)

    source_df = df.copy()

    missing_columns = (
        set(REQUIRED_COLUMNS) - set(df.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing sales columns: {missing_columns}"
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
            "transaction_id": df.at[
                index, "transaction_id"
            ],
            "product_id": df.at[
                index, "product_id"
            ],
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

    exact_duplicates_removed = int(
        duplicate_mask.sum()
    )

    df = df.loc[~duplicate_mask].copy()

    # --------------------------------------------------------
    # 4. Normalize text fields
    # --------------------------------------------------------

    text_columns = [
        "transaction_id",
        "customer_id",
        "product_id",
        "store_id",
        "payment_mode",
    ]

    for column in text_columns:

        original = df[column].astype("string")

        normalized = (
            original.str.strip()
            .replace("", pd.NA)
        )

        if column == "payment_mode":

            mapped = normalized.str.lower().map(
                PAYMENT_MODE_MAP
            )

            normalized = mapped.fillna(normalized)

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
    # 5. Convert numeric fields
    # --------------------------------------------------------

    numeric_columns = [
        "quantity",
        "unit_price",
        "discount",
    ]

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        ).astype(float)

    # --------------------------------------------------------
    # 6. Parse transaction dates
    # --------------------------------------------------------

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        format="%Y-%m-%d",
        errors="coerce",
    )

    # --------------------------------------------------------
    # 7. Prepare dimension business keys
    # --------------------------------------------------------

    valid_customer_ids = set(
        customers_df["customer_id"]
        .dropna()
        .astype(str)
    )

    valid_product_ids = set(
        products_df["product_id"]
        .dropna()
        .astype(str)
    )

    valid_store_ids = set(
        stores_df["store_id"]
        .dropna()
        .astype(str)
    )

    # --------------------------------------------------------
    # 8. Calculate provisional gross sales
    # --------------------------------------------------------

    gross_sales = (
        df["quantity"] * df["unit_price"]
    ).round(2)

    # --------------------------------------------------------
    # 9. Define business validation rules
    # --------------------------------------------------------

    rules = {

        "MISSING_TRANSACTION_ID":
            df["transaction_id"].isna(),

        "INVALID_CUSTOMER_ID":
            ~df["customer_id"].isin(
                valid_customer_ids
            ),

        "INVALID_PRODUCT_ID":
            ~df["product_id"].isin(
                valid_product_ids
            ),

        "INVALID_STORE_ID":
            ~df["store_id"].isin(
                valid_store_ids
            ),

        "INVALID_QUANTITY":
            (
                df["quantity"].isna()
                | ~np.isfinite(df["quantity"])
                | (df["quantity"] <= 0)
                | (
                    df["quantity"]
                    != np.floor(df["quantity"])
                )
            ),

        "INVALID_UNIT_PRICE":
            (
                df["unit_price"].isna()
                | ~np.isfinite(df["unit_price"])
                | (df["unit_price"] <= 0)
            ),

        "INVALID_DISCOUNT":
            (
                df["discount"].isna()
                | ~np.isfinite(df["discount"])
                | (df["discount"] < 0)
            ),

        "DISCOUNT_EXCEEDS_GROSS":
            (
                (df["quantity"] > 0)
                & (df["unit_price"] > 0)
                & (df["discount"] > gross_sales)
            ),

        "INVALID_TRANSACTION_DATE":
            df["transaction_date"].isna(),

        "INVALID_PAYMENT_MODE":
            ~df["payment_mode"].isin(
                VALID_PAYMENT_MODES
            ),
    }

    # --------------------------------------------------------
    # 10. Identify rejected records
    # --------------------------------------------------------

    rejection_reasons = {
        index: []
        for index in df.index
    }

    rule_summary = []

    for rule_name, mask in rules.items():

        mask = mask.fillna(False)

        affected_indices = df.index[mask]

        rule_summary.append({
            "rule": rule_name,
            "affected_records": len(
                affected_indices
            ),
        })

        for index in affected_indices:

            rejection_reasons[index].append(
                rule_name
            )

    invalid_indices = [
        index
        for index, reasons
        in rejection_reasons.items()
        if reasons
    ]

    for index in invalid_indices:

        reasons = "; ".join(
            rejection_reasons[index]
        )

        record = source_df.loc[index].to_dict()

        record["source_row_index"] = index

        record["rejection_reason"] = reasons

        rejected_records.append(record)

        record_change(
            index,
            "ALL",
            reasons,
            None,
            "REJECT_INVALID_SALES_RECORD",
        )

    df = df.drop(index=invalid_indices)

    # --------------------------------------------------------
    # 11. Reject conflicting transaction-product keys
    # --------------------------------------------------------

    # Exact duplicates were already removed.
    # Conflicting valid lines sharing the same business
    # key are ambiguous, so reject all conflicting lines.

    conflicting_keys = df.duplicated(
        subset=BUSINESS_KEY,
        keep=False,
    )

    conflicting_indices = df.index[
        conflicting_keys
    ]

    for index in conflicting_indices:

        record = source_df.loc[index].to_dict()

        record["source_row_index"] = index

        record["rejection_reason"] = (
            "CONFLICTING_TRANSACTION_PRODUCT_KEY"
        )

        rejected_records.append(record)

        record_change(
            index,
            "transaction_id+product_id",
            "Conflicting business key",
            None,
            "REJECT_CONFLICTING_SALES_LINE",
        )

    rule_summary.append({
        "rule": "CONFLICTING_TRANSACTION_PRODUCT_KEY",
        "affected_records": len(
            conflicting_indices
        ),
    })

    df = df.loc[~conflicting_keys].copy()

    # --------------------------------------------------------
    # 12. Validate transaction header consistency
    # --------------------------------------------------------

    # All surviving lines of a transaction should share
    # customer, store, date and payment mode.

    header_columns = [
        "customer_id",
        "store_id",
        "transaction_date",
        "payment_mode",
    ]

    header_counts = df.groupby(
        "transaction_id"
    )[header_columns].nunique()

    inconsistent_ids = header_counts.index[
        (header_counts > 1).any(axis=1)
    ]

    inconsistent_mask = df[
        "transaction_id"
    ].isin(inconsistent_ids)

    inconsistent_indices = df.index[
        inconsistent_mask
    ]

    for index in inconsistent_indices:

        record = source_df.loc[index].to_dict()

        record["source_row_index"] = index

        record["rejection_reason"] = (
            "INCONSISTENT_TRANSACTION_HEADER"
        )

        rejected_records.append(record)

        record_change(
            index,
            "ALL",
            "Inconsistent transaction header",
            None,
            "REJECT_INCONSISTENT_TRANSACTION",
        )

    rule_summary.append({
        "rule": "INCONSISTENT_TRANSACTION_HEADER",
        "affected_records": len(
            inconsistent_indices
        ),
    })

    df = df.loc[~inconsistent_mask].copy()

    # --------------------------------------------------------
    # 13. Derive financial measures
    # --------------------------------------------------------

    df["quantity"] = df[
        "quantity"
    ].astype("int64")

    df["unit_price"] = df[
        "unit_price"
    ].round(2)

    df["discount"] = df[
        "discount"
    ].round(2)

    df["gross_sales"] = (
        df["quantity"] * df["unit_price"]
    ).round(2)

    df["net_sales"] = (
        df["gross_sales"] - df["discount"]
    ).round(2)

    # --------------------------------------------------------
    # 14. Prepare final output
    # --------------------------------------------------------

    output_columns = REQUIRED_COLUMNS + [
        "gross_sales",
        "net_sales",
    ]

    df = df[output_columns]

    df = df.sort_values(
        [
            "transaction_date",
            "transaction_id",
            "product_id",
        ]
    ).reset_index(drop=True)

    # --------------------------------------------------------
    # 15. Final data quality checks
    # --------------------------------------------------------

    if df.isna().any().any():
        raise ValueError(
            "Missing values remain in cleaned sales"
        )

    if df.duplicated(
        subset=BUSINESS_KEY
    ).any():
        raise ValueError(
            "Duplicate transaction-product keys remain"
        )

    if not df["customer_id"].isin(
        valid_customer_ids
    ).all():
        raise ValueError(
            "Invalid customer references remain"
        )

    if not df["product_id"].isin(
        valid_product_ids
    ).all():
        raise ValueError(
            "Invalid product references remain"
        )

    if not df["store_id"].isin(
        valid_store_ids
    ).all():
        raise ValueError(
            "Invalid store references remain"
        )

    if (df["quantity"] <= 0).any():
        raise ValueError(
            "Invalid quantities remain"
        )

    if (df["unit_price"] <= 0).any():
        raise ValueError(
            "Invalid prices remain"
        )

    if not np.isfinite(
        df[
            [
                "unit_price",
                "discount",
                "gross_sales",
                "net_sales",
            ]
        ].to_numpy()
    ).all():
        raise ValueError(
            "Non-finite financial values remain"
        )

    if (
        (df["discount"] < 0).any()
        or (
            df["discount"] > df["gross_sales"]
        ).any()
    ):
        raise ValueError(
            "Invalid discounts remain"
        )

    if (df["net_sales"] < 0).any():
        raise ValueError(
            "Negative net sales remain"
        )

    if not np.allclose(
        df["gross_sales"],
        df["quantity"] * df["unit_price"],
        atol=0.005,
        rtol=0,
    ):
        raise ValueError(
            "Gross sales calculation mismatch"
        )

    if not np.allclose(
        df["net_sales"],
        df["gross_sales"] - df["discount"],
        atol=0.005,
        rtol=0,
    ):
        raise ValueError(
            "Net sales calculation mismatch"
        )

    # --------------------------------------------------------
    # 16. Generate audit and rejection reports
    # --------------------------------------------------------

    audit_df = pd.DataFrame(
        audit,
        columns=[
            "row_index",
            "transaction_id",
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

    rule_summary_df = pd.DataFrame(
        rule_summary
    )

    # --------------------------------------------------------
    # 17. Record reconciliation
    # --------------------------------------------------------

    if (
        initial_rows
        != len(df)
        + exact_duplicates_removed
        + len(rejected_df)
    ):
        raise ValueError(
            "Sales record reconciliation failed"
        )

    # --------------------------------------------------------
    # 18. Financial reconciliation
    # --------------------------------------------------------

    total_gross_sales = round(
        float(df["gross_sales"].sum()),
        2,
    )

    total_discount = round(
        float(df["discount"].sum()),
        2,
    )

    total_net_sales = round(
        float(df["net_sales"].sum()),
        2,
    )

    if not np.isclose(
        total_gross_sales - total_discount,
        total_net_sales,
        atol=0.005,
        rtol=0,
    ):
        raise ValueError(
            "Financial reconciliation failed"
        )

    summary = {
        "raw_records": initial_rows,

        "clean_records": len(df),

        "removed_exact_duplicates":
            exact_duplicates_removed,

        "rejected_records":
            len(rejected_df),

        "record_retention_percent": round(
            len(df) / initial_rows * 100,
            2,
        ) if initial_rows else 0,

        "unique_transactions": int(
            df["transaction_id"].nunique()
        ),

        "total_quantity": int(
            df["quantity"].sum()
        ),

        "total_gross_sales":
            total_gross_sales,

        "total_discount":
            total_discount,

        "total_net_sales":
            total_net_sales,

        "remaining_missing_values": int(
            df.isna().sum().sum()
        ),

        "remaining_duplicate_keys": int(
            df.duplicated(
                subset=BUSINESS_KEY
            ).sum()
        ),

        "audit_events":
            len(audit_df),
    }

    return (
        df,
        audit_df,
        rejected_df,
        rule_summary_df,
        summary,
    )


# ============================================================
# 19. MAIN EXECUTION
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

    logger.info("Starting sales data cleaning")

    raw_df = pd.read_csv(
        RAW_DIR / "sales.csv"
    )

    customers_df = pd.read_csv(
        PROCESSED_DIR / "customers_clean.csv"
    )

    products_df = pd.read_csv(
        PROCESSED_DIR / "products_clean.csv"
    )

    stores_df = pd.read_csv(
        PROCESSED_DIR / "stores_clean.csv"
    )

    (
        clean_df,
        audit_df,
        rejected_df,
        rule_summary_df,
        summary,
    ) = clean_sales(
        raw_df,
        customers_df,
        products_df,
        stores_df,
    )

    clean_df.to_csv(
        PROCESSED_DIR / "sales_clean.csv",
        index=False,
        float_format="%.2f",
        date_format="%Y-%m-%d",
    )

    audit_df.to_csv(
        REPORT_DIR / "sales_cleaning_audit.csv",
        index=False,
    )

    rejected_df.to_csv(
        REPORT_DIR / "sales_rejected_records.csv",
        index=False,
    )

    rule_summary_df.to_csv(
        REPORT_DIR / "sales_rejection_rule_summary.csv",
        index=False,
    )

    pd.DataFrame([summary]).to_csv(
        REPORT_DIR / "sales_cleaning_summary.csv",
        index=False,
    )

    print("\n" + "=" * 65)
    print("SALES DATA CLEANING SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        label = key.replace("_", " ").title()

        if key in [
            "total_gross_sales",
            "total_discount",
            "total_net_sales",
        ]:

            print(
                f"{label:<40}: INR {value:,.2f}"
            )

        else:

            print(f"{label:<40}: {value}")

    print("=" * 65)

    print("PASS: Sales record reconciliation")
    print("PASS: Transaction-product key uniqueness")
    print("PASS: Customer referential integrity")
    print("PASS: Product referential integrity")
    print("PASS: Store referential integrity")
    print("PASS: Quantity and price validation")
    print("PASS: Discount validation")
    print("PASS: Gross sales calculation")
    print("PASS: Net sales calculation")
    print("PASS: Financial reconciliation")
    print("PASS: No remaining missing values")

    logger.info(
        "Sales cleaning completed successfully"
    )


if __name__ == "__main__":
    main()

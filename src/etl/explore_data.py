
"""
Retail Sales Data Warehouse - Data Profiling Module

Project: HCL Model Hackathon - Day 01
Author: Deekshith R

Purpose:
    Inspect raw retail datasets and generate automated
    data profiling and quality assessment reports.
"""

import logging
from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

RAW_DIR = ROOT_DIR / "data" / "raw"
REPORT_DIR = ROOT_DIR / "reports" / "etl"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

DATASET_NAMES = [
    "customers",
    "products",
    "stores",
    "sales",
]

EXPECTED_COLUMNS = {
    "customers": [
        "customer_id",
        "customer_name",
        "Email",
        "City",
        "State",
        "registration_date",
    ],
    "products": [
        "product_id",
        "product_name",
        "category",
        "unit_price",
        "supplier_name",
    ],
    "stores": [
        "store_id",
        "store_name",
        "city",
        "state",
        "store_manager",
    ],
    "sales": [
        "transaction_id",
        "customer_id",
        "product_id",
        "store_id",
        "transaction_date",
        "quantity",
        "unit_price",
        "discount",
        "payment_mode",
    ],
}

VALID_PAYMENT_MODES = {
    "UPI",
    "Cash",
    "Credit Card",
    "Debit Card",
}

VALID_CATEGORIES = {
    "Electronics",
    "Clothing",
    "Groceries",
    "Home Appliances",
    "Personal Care",
}

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# 2. LOAD DATASETS
# ============================================================

def load_datasets():
    """Load and verify all required raw CSV datasets."""

    datasets = {}

    for name in DATASET_NAMES:

        file_path = RAW_DIR / f"{name}.csv"

        if not file_path.exists():
            raise FileNotFoundError(
                f"Required dataset not found: {file_path}"
            )

        df = pd.read_csv(file_path)

        missing_columns = (
            set(EXPECTED_COLUMNS[name]) - set(df.columns)
        )

        if missing_columns:
            raise ValueError(
                f"{name}: missing columns {missing_columns}"
            )

        datasets[name] = df

        logger.info(
            "Loaded %s: %s rows, %s columns",
            name,
            len(df),
            len(df.columns),
        )

    return datasets


# ============================================================
# 3. DATASET-LEVEL PROFILING
# ============================================================

def profile_datasets(datasets):
    """Generate dataset-level profiling statistics."""

    records = []

    for name, df in datasets.items():

        total_cells = df.shape[0] * df.shape[1]
        missing_count = int(df.isna().sum().sum())
        duplicate_count = int(df.duplicated().sum())

        records.append({
            "dataset": name,
            "rows": df.shape[0],
            "columns": df.shape[1],
            "total_cells": total_cells,
            "missing_values": missing_count,
            "missing_percentage": round(
                missing_count / total_cells * 100, 4
            ) if total_cells else 0,
            "duplicate_rows": duplicate_count,
            "duplicate_percentage": round(
                duplicate_count / len(df) * 100, 4
            ) if len(df) else 0,
            "memory_usage_kb": round(
                df.memory_usage(deep=True).sum() / 1024,
                2,
            ),
        })

    return pd.DataFrame(records)


# ============================================================
# 4. COLUMN-LEVEL PROFILING
# ============================================================

def profile_columns(datasets):
    """Inspect column types, nulls and unique values."""

    records = []

    for name, df in datasets.items():

        for column in df.columns:

            missing_count = int(df[column].isna().sum())

            records.append({
                "dataset": name,
                "column": column,
                "data_type": str(df[column].dtype),
                "non_null_count": int(
                    df[column].notna().sum()
                ),
                "missing_count": missing_count,
                "missing_percentage": round(
                    missing_count / len(df) * 100, 4
                ) if len(df) else 0,
                "unique_values": int(
                    df[column].nunique()
                ),
            })

    return pd.DataFrame(records)


# ============================================================
# 5. NUMERICAL STATISTICS
# ============================================================

def profile_numeric_columns(datasets):
    """Generate descriptive statistics for numeric columns."""

    records = []

    for name, df in datasets.items():

        numeric_df = df.select_dtypes(include="number")

        for column in numeric_df.columns:

            values = numeric_df[column]

            records.append({
                "dataset": name,
                "column": column,
                "count": int(values.count()),
                "minimum": values.min(),
                "maximum": values.max(),
                "mean": values.mean(),
                "median": values.median(),
                "standard_deviation": values.std(),
                "q1": values.quantile(0.25),
                "q3": values.quantile(0.75),
            })

    return pd.DataFrame(records)


# ============================================================
# 6. BUSINESS RULE VALIDATION
# ============================================================

def validate_business_rules(datasets):
    """Identify raw records violating business rules."""

    customers = datasets["customers"]
    products = datasets["products"]
    stores = datasets["stores"]
    sales = datasets["sales"]

    results = []
    issue_details = []

    def check(dataset, rule, mask, severity="HIGH"):
        """Record validation results and affected rows."""

        mask = mask.fillna(False)

        df = datasets[dataset]
        count = int(mask.sum())

        results.append({
            "dataset": dataset,
            "validation_rule": rule,
            "severity": severity,
            "affected_rows": count,
            "status": "FAIL" if count else "PASS",
        })

        for index in df.index[mask]:

            issue_details.append({
                "dataset": dataset,
                "row_index": index,
                "csv_line_number": index + 2,
                "validation_rule": rule,
                "severity": severity,
            })

    # --------------------------------------------------------
    # Customer validation
    # --------------------------------------------------------

    check(
        "customers",
        "Exact duplicate customer rows",
        customers.duplicated(),
    )

    check(
        "customers",
        "Duplicate customer IDs",
        customers.duplicated(subset=["customer_id"]),
    )

    check(
        "customers",
        "Missing customer ID",
        customers["customer_id"].isna(),
    )

    check(
        "customers",
        "Missing customer name",
        customers["customer_name"].isna(),
        "MEDIUM",
    )

    # Email is optional, but populated values must be valid.
    emails = (
        customers["Email"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
    )

    invalid_email = (
        emails.notna()
        & ~emails.str.fullmatch(
            EMAIL_PATTERN,
            na=False,
        )
    )

    check(
        "customers",
        "Invalid populated email",
        invalid_email,
        "MEDIUM",
    )

    for column in ["City", "State"]:

        values = customers[column].astype("string")

        check(
            "customers",
            f"Non-standard {column} formatting",
            values.notna() & (
                values != values.str.strip().str.title()
            ),
            "MEDIUM",
        )

    check(
        "customers",
        "Invalid registration date",
        pd.to_datetime(
            customers["registration_date"],
            format="%Y-%m-%d",
            errors="coerce",
        ).isna(),
    )

    # --------------------------------------------------------
    # Product validation
    # --------------------------------------------------------

    check(
        "products",
        "Exact duplicate product rows",
        products.duplicated(),
    )

    check(
        "products",
        "Duplicate product IDs",
        products.duplicated(subset=["product_id"]),
    )

    check(
        "products",
        "Missing product ID",
        products["product_id"].isna(),
    )

    check(
        "products",
        "Missing product name",
        products["product_name"].isna(),
        "MEDIUM",
    )

    product_prices = pd.to_numeric(
        products["unit_price"],
        errors="coerce",
    )

    check(
        "products",
        "Invalid product master price",
        product_prices.isna() | (product_prices <= 0),
    )

    check(
        "products",
        "Invalid product category",
        ~products["category"].isin(VALID_CATEGORIES),
    )

    # --------------------------------------------------------
    # Store validation
    # --------------------------------------------------------

    check(
        "stores",
        "Exact duplicate store rows",
        stores.duplicated(),
    )

    check(
        "stores",
        "Duplicate store IDs",
        stores.duplicated(subset=["store_id"]),
    )

    check(
        "stores",
        "Missing store ID",
        stores["store_id"].isna(),
    )

    for column in [
        "store_name",
        "city",
        "state",
        "store_manager",
    ]:

        check(
            "stores",
            f"Missing {column}",
            stores[column].isna(),
            "MEDIUM",
        )

    # --------------------------------------------------------
    # Sales validation
    # --------------------------------------------------------

    check(
        "sales",
        "Exact duplicate sales rows",
        sales.duplicated(),
    )

    check(
        "sales",
        "Duplicate transaction-product business key",
        sales["transaction_id"].notna()
        & sales["product_id"].notna()
        & sales.duplicated(
            subset=["transaction_id", "product_id"]
        ),
    )

    check(
        "sales",
        "Missing transaction ID",
        sales["transaction_id"].isna(),
    )

    quantity = pd.to_numeric(
        sales["quantity"],
        errors="coerce",
    )

    unit_price = pd.to_numeric(
        sales["unit_price"],
        errors="coerce",
    )

    discount = pd.to_numeric(
        sales["discount"],
        errors="coerce",
    )

    gross_sales = quantity * unit_price

    check(
        "sales",
        "Invalid quantity",
        quantity.isna()
        | (quantity <= 0)
        | (quantity % 1 != 0),
    )

    check(
        "sales",
        "Invalid transaction unit price",
        unit_price.isna() | (unit_price <= 0),
    )

    check(
        "sales",
        "Missing or negative discount",
        discount.isna() | (discount < 0),
    )

    check(
        "sales",
        "Discount exceeds gross sales",
        (quantity > 0)
        & (unit_price > 0)
        & (discount > gross_sales.round(2)),
    )

    check(
        "sales",
        "Invalid or missing transaction date",
        pd.to_datetime(
            sales["transaction_date"],
            format="%Y-%m-%d",
            errors="coerce",
        ).isna(),
    )

    check(
        "sales",
        "Invalid or missing payment mode",
        ~sales["payment_mode"].isin(
            VALID_PAYMENT_MODES
        ),
        "MEDIUM",
    )

    # --------------------------------------------------------
    # Foreign key validation
    # --------------------------------------------------------

    relationships = {
        "customer_id": customers,
        "product_id": products,
        "store_id": stores,
    }

    for key, master in relationships.items():

        valid_keys = master[key].dropna()

        check(
            "sales",
            f"Missing or unknown {key}",
            sales[key].isna()
            | ~sales[key].isin(valid_keys),
        )

    return (
        pd.DataFrame(results),
        pd.DataFrame(
            issue_details,
            columns=[
                "dataset",
                "row_index",
                "csv_line_number",
                "validation_rule",
                "severity",
            ],
        ),
    )


# ============================================================
# 7. EXPORT PROFILING REPORTS
# ============================================================

def export_reports(reports):
    """Save all profiling reports as CSV files."""

    for filename, df in reports.items():

        output_path = REPORT_DIR / filename

        df.to_csv(
            output_path,
            index=False,
            encoding="utf-8",
        )

        logger.info("Report saved: %s", output_path)


# ============================================================
# 8. DISPLAY SUMMARY
# ============================================================

def display_summary(summary, validation, issues):
    """Display profiling results in the terminal."""

    print("\n" + "=" * 80)
    print("RETAIL SALES - DATA PROFILING SUMMARY")
    print("=" * 80)

    print(summary.to_string(index=False))

    print("\n" + "=" * 80)
    print("BUSINESS RULE VALIDATION RESULTS")
    print("=" * 80)

    print(validation.to_string(index=False))

    total_rules = len(validation)

    passed_rules = int(
        (validation["status"] == "PASS").sum()
    )

    failed_rules = total_rules - passed_rules

    unique_affected_rows = len(
        issues.drop_duplicates(
            subset=["dataset", "row_index"]
        )
    )

    print("\n" + "=" * 80)
    print("OVERALL QUALITY ASSESSMENT")
    print("=" * 80)

    print(f"Total raw records: {summary['rows'].sum()}")
    print(
        f"Total missing values: "
        f"{summary['missing_values'].sum()}"
    )
    print(
        f"Total exact duplicate rows: "
        f"{summary['duplicate_rows'].sum()}"
    )
    print(f"Validation rules executed: {total_rules}")
    print(f"Rules passed: {passed_rules}")
    print(f"Rules failed: {failed_rules}")
    print(f"Detected rule violations: {len(issues)}")
    print(
        f"Unique affected records: "
        f"{unique_affected_rows}"
    )

    print("=" * 80)


# ============================================================
# 9. MAIN EXECUTION
# ============================================================

def main():

    logger.info("Starting automated data profiling")

    datasets = load_datasets()

    summary = profile_datasets(datasets)

    columns = profile_columns(datasets)

    statistics = profile_numeric_columns(datasets)

    validation, issues = validate_business_rules(
        datasets
    )

    reports = {
        "dataset_profile_summary.csv": summary,
        "column_profile_report.csv": columns,
        "numeric_statistics_report.csv": statistics,
        "raw_data_quality_report.csv": validation,
        "raw_data_quality_issues.csv": issues,
    }

    export_reports(reports)

    display_summary(
        summary,
        validation,
        issues,
    )

    logger.info(
        "Automated data profiling completed successfully"
    )


if __name__ == "__main__":
    main()

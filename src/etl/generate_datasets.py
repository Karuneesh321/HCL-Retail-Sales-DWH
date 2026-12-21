
"""
HCL Model Hackathon - Day 01
Project: Retail Sales Data Warehouse
Module: Synthetic Dataset Generation
Contributor: Deekshith R

Generates reproducible retail datasets with controlled
data quality issues for ETL development and testing.
"""

import random
import logging
from pathlib import Path
from datetime import date, timedelta

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

SEED = 42

NUM_CUSTOMERS = 1000
NUM_PRODUCTS = 200
NUM_STORES = 20
NUM_SALES = 10000

ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT_DIR / "data" / "raw"
REPORT_DIR = ROOT_DIR / "reports" / "etl"

rng = random.Random(SEED)

LOCATIONS = [
    ("Bengaluru", "Karnataka"),
    ("Mysuru", "Karnataka"),
    ("Belagavi", "Karnataka"),
    ("Mumbai", "Maharashtra"),
    ("Pune", "Maharashtra"),
    ("Chennai", "Tamil Nadu"),
    ("Coimbatore", "Tamil Nadu"),
    ("Hyderabad", "Telangana"),
    ("Kochi", "Kerala"),
    ("Ahmedabad", "Gujarat"),
]

CATEGORIES = {
    "Electronics": ["Headphones", "Keyboard", "Mouse", "Speaker"],
    "Clothing": ["Shirt", "Jeans", "Jacket", "T-Shirt"],
    "Groceries": ["Rice", "Tea", "Coffee", "Cooking Oil"],
    "Home Appliances": ["Mixer", "Iron", "Fan", "Kettle"],
    "Personal Care": ["Shampoo", "Soap", "Face Wash", "Lotion"],
}

PAYMENT_MODES = [
    "UPI",
    "Cash",
    "Credit Card",
    "Debit Card",
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def random_date(start, end):
    """Generate a date within the specified date range."""
    days = (end - start).days
    return (
        start + timedelta(days=rng.randint(0, days))
    ).isoformat()


# ============================================================
# 3. CUSTOMER DATASET
# ============================================================

def generate_customers():
    """Generate fictional customer master records."""

    records = []

    for i in range(1, NUM_CUSTOMERS + 1):

        city, state = rng.choice(LOCATIONS)

        records.append({
            "customer_id": f"CUST{i:05d}",
            "customer_name": f"Customer {i:05d}",
            "Email": f"customer{i}@example.com",
            "City": city,
            "State": state,
            "registration_date": random_date(
                date(2021, 1, 1),
                date(2024, 12, 31),
            ),
        })

    return pd.DataFrame(records)


# ============================================================
# 4. PRODUCT DATASET
# ============================================================

def generate_products():
    """Generate retail product master records."""

    records = []

    for i in range(1, NUM_PRODUCTS + 1):

        category = rng.choice(list(CATEGORIES))
        product = rng.choice(CATEGORIES[category])

        records.append({
            "product_id": f"PROD{i:04d}",
            "product_name": f"{product} - Model {i:03d}",
            "category": category,
            "unit_price": round(rng.uniform(50, 15000), 2),
            "supplier_name": f"Supplier {rng.randint(1, 25):02d}",
        })

    return pd.DataFrame(records)


# ============================================================
# 5. STORE DATASET
# ============================================================

def generate_stores():
    """Generate retail store master records."""

    records = []

    for i in range(1, NUM_STORES + 1):

        city, state = LOCATIONS[(i - 1) % len(LOCATIONS)]

        records.append({
            "store_id": f"STORE{i:03d}",
            "store_name": f"Retail Store {i:03d}",
            "city": city,
            "state": state,
            "store_manager": f"Manager {i:03d}",
        })

    return pd.DataFrame(records)


# ============================================================
# 6. SALES DATASET
# ============================================================

def generate_sales(customers, products, stores):
    """Generate sales at transaction-product line grain."""

    records = []

    # Reserve customers and products for no-purchase
    # and never-sold analytical queries.
    customer_ids = customers["customer_id"].tolist()[:-50]
    product_ids = products["product_id"].tolist()[:-10]
    store_ids = stores["store_id"].tolist()

    prices = products.set_index("product_id")[
        "unit_price"
    ].to_dict()

    transaction_number = 1

    while len(records) < NUM_SALES:

        transaction_id = f"TXN{transaction_number:06d}"

        customer_id = rng.choice(customer_ids)
        store_id = rng.choice(store_ids)
        payment_mode = rng.choice(PAYMENT_MODES)

        transaction_date = random_date(
            date(2025, 1, 1),
            date(2025, 12, 31),
        )

        line_count = min(
            rng.randint(1, 4),
            NUM_SALES - len(records),
        )

        selected_products = rng.sample(
            product_ids, line_count
        )

        for product_id in selected_products:

            quantity = rng.randint(1, 10)

            # Allow historical transaction prices to
            # differ from current product master prices.
            unit_price = round(
                prices[product_id] * rng.uniform(0.90, 1.10),
                2,
            )

            gross_sales = quantity * unit_price

            discount = round(
                gross_sales * rng.choice(
                    [0, 0.05, 0.10, 0.15, 0.20]
                ),
                2,
            )

            records.append({
                "transaction_id": transaction_id,
                "customer_id": customer_id,
                "product_id": product_id,
                "store_id": store_id,
                "transaction_date": transaction_date,
                "quantity": quantity,
                "unit_price": unit_price,
                "discount": discount,
                "payment_mode": payment_mode,
            })

        transaction_number += 1

    return pd.DataFrame(records)


# ============================================================
# 7. CONTROLLED DATA QUALITY ISSUES
# ============================================================

def inject_data_quality_issues(datasets):
    """Introduce documented errors for ETL testing."""

    issues = []

    def modify(dataset, column, value, count, issue):

        frame = datasets[dataset]

        indices = rng.sample(
            list(frame.index), count
        )

        for index in indices:

            original = frame.at[index, column]
            frame.at[index, column] = value

            issues.append({
                "dataset": dataset,
                "row_index": index,
                "column": column,
                "original_value": original,
                "modified_value": value,
                "issue": issue,
            })

    modify(
        "customers", "Email", "invalid-email",
        15, "Invalid email",
    )

    modify(
        "customers", "customer_name", None,
        10, "Missing customer name",
    )

    modify(
        "customers", "City", " bengaluru ",
        10, "Non-standard city",
    )

    modify(
        "customers", "State", "karnataka",
        10, "Non-standard state",
    )

    modify(
        "products", "product_name", None,
        5, "Missing product name",
    )

    modify(
        "products", "unit_price", -100.0,
        5, "Negative product price",
    )

    modify(
        "sales", "quantity", -2,
        20, "Negative quantity",
    )

    modify(
        "sales", "unit_price", 0.0,
        20, "Invalid sales price",
    )

    modify(
        "sales", "discount", -50.0,
        10, "Negative discount",
    )

    modify(
        "sales", "discount", 9999999.0,
        10, "Excessive discount",
    )

    modify(
        "sales", "customer_id", "CUST99999",
        15, "Unknown customer ID",
    )

    modify(
        "sales", "product_id", "PROD9999",
        15, "Unknown product ID",
    )

    modify(
        "sales", "store_id", "STORE999",
        10, "Unknown store ID",
    )

    modify(
        "sales", "transaction_date", None,
        10, "Missing transaction date",
    )

    modify(
        "sales", "transaction_id", None,
        10, "Missing transaction ID",
    )

    modify(
        "sales", "payment_mode", None,
        10, "Missing payment mode",
    )

    # Introduce exact duplicate rows.
    for dataset, count in [
        ("customers", 20),
        ("sales", 30),
    ]:

        frame = datasets[dataset]

        indices = rng.sample(
            list(frame.index), count
        )

        duplicates = frame.loc[indices].copy()

        datasets[dataset] = pd.concat(
            [frame, duplicates],
            ignore_index=True,
        )

        for offset, index in enumerate(indices):

            issues.append({
                "dataset": dataset,
                "row_index": len(frame) + offset,
                "column": "ALL",
                "original_value": index,
                "modified_value": "Duplicate row",
                "issue": "Exact duplicate",
            })

    return pd.DataFrame(issues)


# ============================================================
# 8. EXPORT DATASETS AND REPORTS
# ============================================================

def export_datasets(datasets, issues):
    """Save raw CSV files and generation reports."""

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    summary = []

    for name, frame in datasets.items():

        output_path = RAW_DIR / f"{name}.csv"

        frame.to_csv(
            output_path,
            index=False,
            encoding="utf-8",
        )

        summary.append({
            "dataset": name,
            "rows": len(frame),
            "columns": len(frame.columns),
            "missing_values": int(
                frame.isna().sum().sum()
            ),
            "duplicate_rows": int(
                frame.duplicated().sum()
            ),
            "source": "Synthetic",
            "random_seed": SEED,
        })

        logger.info(
            "%s.csv generated | Rows: %s | Columns: %s",
            name,
            len(frame),
            len(frame.columns),
        )

    summary_df = pd.DataFrame(summary)

    summary_df.to_csv(
        REPORT_DIR / "dataset_generation_summary.csv",
        index=False,
    )

    issues.to_csv(
        REPORT_DIR / "injected_data_quality_issues.csv",
        index=False,
    )

    print("\nDATASET GENERATION SUMMARY")
    print("=" * 75)
    print(summary_df.to_string(index=False))
    print("=" * 75)

    logger.info(
        "Total raw records: %s",
        summary_df["rows"].sum(),
    )

    logger.info(
        "Intentional error injection events: %s",
        len(issues),
    )


# ============================================================
# 9. MAIN EXECUTION
# ============================================================

def main():

    rng.seed(SEED)

    logger.info("Starting synthetic dataset generation")

    customers = generate_customers()
    products = generate_products()
    stores = generate_stores()

    sales = generate_sales(
        customers, products, stores
    )

    datasets = {
        "customers": customers,
        "products": products,
        "stores": stores,
        "sales": sales,
    }

    issues = inject_data_quality_issues(datasets)

    export_datasets(datasets, issues)

    logger.info("Dataset generation completed successfully")


if __name__ == "__main__":
    main()

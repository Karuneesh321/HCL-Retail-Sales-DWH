
"""
Retail Sales Data Warehouse - Automated ETL Tests

Project: HCL Model Hackathon - Day 01
Author: Deekshith R

Framework: Pytest
"""

import sys
from pathlib import Path

import pandas as pd
import pytest


# ============================================================
# 1. IMPORT ETL MODULES
# ============================================================

ETL_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ETL_DIR))

from clean_customers import clean_customers
from clean_products import clean_products
from clean_stores import clean_stores
from clean_sales import clean_sales


# ============================================================
# 2. TEST FIXTURES
# ============================================================

@pytest.fixture
def customers():

    return pd.DataFrame([
        {
            "customer_id": "CUST00001",
            "customer_name": "Test Customer",
            "Email": "customer@example.com",
            "City": "Bengaluru",
            "State": "Karnataka",
            "registration_date": "2024-01-01",
        }
    ])


@pytest.fixture
def products():

    return pd.DataFrame([
        {
            "product_id": "PROD0001",
            "product_name": "Test Product",
            "category": "Electronics",
            "unit_price": 1000.0,
            "supplier_name": "Test Supplier",
        }
    ])


@pytest.fixture
def stores():

    return pd.DataFrame([
        {
            "store_id": "STORE001",
            "store_name": "Test Store",
            "city": "Bengaluru",
            "state": "Karnataka",
            "store_manager": "Test Manager",
        }
    ])


@pytest.fixture
def sales():

    return pd.DataFrame([
        {
            "transaction_id": "TXN000001",
            "customer_id": "CUST00001",
            "product_id": "PROD0001",
            "store_id": "STORE001",
            "transaction_date": "2025-01-01",
            "quantity": 3,
            "unit_price": 1000.0,
            "discount": 300.0,
            "payment_mode": "UPI",
        }
    ])


# ============================================================
# 3. CUSTOMER CLEANING TESTS
# ============================================================

def test_customer_valid_record(customers):

    clean, audit, rejected, summary = (
        clean_customers(customers)
    )

    assert len(clean) == 1
    assert len(rejected) == 0


def test_customer_duplicate_removal(customers):

    raw = pd.concat(
        [customers, customers],
        ignore_index=True,
    )

    clean, audit, rejected, summary = (
        clean_customers(raw)
    )

    assert len(clean) == 1

    assert summary[
        "removed_exact_duplicates"
    ] == 1


def test_customer_missing_name(customers):

    customers.loc[0, "customer_name"] = None

    clean, audit, rejected, summary = (
        clean_customers(customers)
    )

    assert (
        clean.loc[0, "customer_name"]
        == "Unknown Customer"
    )


def test_customer_invalid_email(customers):

    customers.loc[0, "Email"] = "invalid-email"

    clean, audit, rejected, summary = (
        clean_customers(customers)
    )

    assert pd.isna(clean.loc[0, "Email"])

    assert summary[
        "invalid_emails_nullified"
    ] == 1


def test_customer_location_normalization(customers):

    customers.loc[0, "City"] = " bengaluru "
    customers.loc[0, "State"] = "karnataka"

    clean, audit, rejected, summary = (
        clean_customers(customers)
    )

    assert clean.loc[0, "City"] == "Bengaluru"

    assert clean.loc[0, "State"] == "Karnataka"


# ============================================================
# 4. PRODUCT CLEANING TESTS
# ============================================================

def test_product_valid_record(products):

    clean, audit, rejected, summary = (
        clean_products(products)
    )

    assert len(clean) == 1
    assert len(rejected) == 0


def test_product_missing_name(products):

    products.loc[0, "product_name"] = None

    clean, audit, rejected, summary = (
        clean_products(products)
    )

    assert (
        clean.loc[0, "product_name"]
        == "Unknown Product"
    )


def test_product_invalid_price_imputation(products):

    invalid_product = products.copy()

    invalid_product.loc[
        0, "product_id"
    ] = "PROD0002"

    invalid_product.loc[
        0, "unit_price"
    ] = -100.0

    raw = pd.concat(
        [products, invalid_product],
        ignore_index=True,
    )

    clean, audit, rejected, summary = (
        clean_products(raw)
    )

    assert len(clean) == 2

    assert (clean["unit_price"] > 0).all()

    assert summary["prices_imputed"] == 1

    assert (
        clean.loc[
            clean["product_id"] == "PROD0002",
            "unit_price",
        ].iloc[0]
        == 1000.0
    )


def test_product_invalid_category(products):

    products.loc[
        0, "category"
    ] = "Invalid Category"

    clean, audit, rejected, summary = (
        clean_products(products)
    )

    assert len(clean) == 0
    assert len(rejected) == 1


def test_product_missing_supplier(products):

    products.loc[0, "supplier_name"] = None

    clean, audit, rejected, summary = (
        clean_products(products)
    )

    assert (
        clean.loc[0, "supplier_name"]
        == "Unknown Supplier"
    )


# ============================================================
# 5. STORE CLEANING TESTS
# ============================================================

def test_store_valid_record(stores):

    clean, audit, rejected, summary = (
        clean_stores(stores)
    )

    assert len(clean) == 1
    assert len(audit) == 0


def test_store_duplicate_removal(stores):

    raw = pd.concat(
        [stores, stores],
        ignore_index=True,
    )

    clean, audit, rejected, summary = (
        clean_stores(raw)
    )

    assert len(clean) == 1

    assert summary[
        "removed_exact_duplicates"
    ] == 1


def test_store_missing_id(stores):

    stores.loc[0, "store_id"] = None

    clean, audit, rejected, summary = (
        clean_stores(stores)
    )

    assert len(clean) == 0
    assert len(rejected) == 1


def test_store_location_mismatch(stores):

    stores.loc[0, "state"] = "Maharashtra"

    clean, audit, rejected, summary = (
        clean_stores(stores)
    )

    assert len(clean) == 1

    assert summary[
        "location_review_flags"
    ] == 1


def test_store_missing_manager(stores):

    stores.loc[0, "store_manager"] = None

    clean, audit, rejected, summary = (
        clean_stores(stores)
    )

    assert (
        clean.loc[0, "store_manager"]
        == "Unknown Manager"
    )


# ============================================================
# 6. SALES CLEANING TESTS
# ============================================================

def test_sales_valid_record(
    sales, customers, products, stores
):

    clean, audit, rejected, rules, summary = (
        clean_sales(
            sales, customers, products, stores
        )
    )

    assert len(clean) == 1
    assert len(rejected) == 0


def test_sales_financial_calculation(
    sales, customers, products, stores
):

    clean, audit, rejected, rules, summary = (
        clean_sales(
            sales, customers, products, stores
        )
    )

    assert clean.loc[0, "gross_sales"] == 3000.0

    assert clean.loc[0, "net_sales"] == 2700.0

    assert summary["total_net_sales"] == 2700.0


def test_sales_duplicate_removal(
    sales, customers, products, stores
):

    raw = pd.concat(
        [sales, sales],
        ignore_index=True,
    )

    clean, audit, rejected, rules, summary = (
        clean_sales(
            raw, customers, products, stores
        )
    )

    assert len(clean) == 1

    assert summary[
        "removed_exact_duplicates"
    ] == 1


@pytest.mark.parametrize(
    "column,value,expected_reason",
    [
        ("quantity", -2, "INVALID_QUANTITY"),
        ("quantity", 0, "INVALID_QUANTITY"),
        ("quantity", 1.5, "INVALID_QUANTITY"),
        ("unit_price", 0, "INVALID_UNIT_PRICE"),
        ("unit_price", -100, "INVALID_UNIT_PRICE"),
        ("discount", -50, "INVALID_DISCOUNT"),
        (
            "discount",
            999999,
            "DISCOUNT_EXCEEDS_GROSS",
        ),
        (
            "customer_id",
            "UNKNOWN",
            "INVALID_CUSTOMER_ID",
        ),
        (
            "product_id",
            "UNKNOWN",
            "INVALID_PRODUCT_ID",
        ),
        (
            "store_id",
            "UNKNOWN",
            "INVALID_STORE_ID",
        ),
        (
            "transaction_id",
            None,
            "MISSING_TRANSACTION_ID",
        ),
        (
            "transaction_date",
            "invalid-date",
            "INVALID_TRANSACTION_DATE",
        ),
        (
            "payment_mode",
            "Unknown",
            "INVALID_PAYMENT_MODE",
        ),
    ],
)
def test_sales_invalid_records(
    sales,
    customers,
    products,
    stores,
    column,
    value,
    expected_reason,
):

    if column == "quantity":
        sales[column] = sales[column].astype(float)

    sales.loc[0, column] = value

    clean, audit, rejected, rules, summary = (
        clean_sales(
            sales, customers, products, stores
        )
    )

    assert len(clean) == 0

    assert len(rejected) == 1

    assert expected_reason in (
        rejected.loc[0, "rejection_reason"]
    )


def test_sales_payment_normalization(
    sales, customers, products, stores
):

    sales.loc[0, "payment_mode"] = " upi "

    clean, audit, rejected, rules, summary = (
        clean_sales(
            sales, customers, products, stores
        )
    )

    assert clean.loc[0, "payment_mode"] == "UPI"


def test_sales_multiple_products_per_transaction(
    sales, customers, products, stores
):

    second_product = products.copy()

    second_product.loc[
        0, "product_id"
    ] = "PROD0002"

    all_products = pd.concat(
        [products, second_product],
        ignore_index=True,
    )

    second_sale = sales.copy()

    second_sale.loc[
        0, "product_id"
    ] = "PROD0002"

    raw = pd.concat(
        [sales, second_sale],
        ignore_index=True,
    )

    clean, audit, rejected, rules, summary = (
        clean_sales(
            raw, customers, all_products, stores
        )
    )

    assert len(clean) == 2

    assert summary["unique_transactions"] == 1

    assert len(rejected) == 0


def test_sales_conflicting_business_key(
    sales, customers, products, stores
):

    conflicting_sale = sales.copy()

    conflicting_sale.loc[0, "quantity"] = 5

    raw = pd.concat(
        [sales, conflicting_sale],
        ignore_index=True,
    )

    clean, audit, rejected, rules, summary = (
        clean_sales(
            raw, customers, products, stores
        )
    )

    assert len(clean) == 0

    assert len(rejected) == 2


def test_sales_record_reconciliation(
    sales, customers, products, stores
):

    invalid_sale = sales.copy()

    invalid_sale.loc[
        0, "transaction_id"
    ] = "TXN000002"

    invalid_sale.loc[0, "quantity"] = -1

    raw = pd.concat(
        [sales, sales, invalid_sale],
        ignore_index=True,
    )

    clean, audit, rejected, rules, summary = (
        clean_sales(
            raw, customers, products, stores
        )
    )

    assert len(raw) == (
        len(clean)
        + summary["removed_exact_duplicates"]
        + len(rejected)
    )


# ============================================================
# 7. SCHEMA VALIDATION TESTS
# ============================================================

def test_customer_missing_column(customers):

    raw = customers.drop(columns=["customer_id"])

    with pytest.raises(ValueError):
        clean_customers(raw)


def test_product_missing_column(products):

    raw = products.drop(columns=["unit_price"])

    with pytest.raises(ValueError):
        clean_products(raw)


def test_store_missing_column(stores):

    raw = stores.drop(columns=["store_id"])

    with pytest.raises(ValueError):
        clean_stores(raw)


def test_sales_missing_column(
    sales, customers, products, stores
):

    raw = sales.drop(columns=["quantity"])

    with pytest.raises(ValueError):

        clean_sales(
            raw, customers, products, stores
        )


# ============================================================
# PR REVIEW: NULLABLE EMAIL PROFILING REGRESSION TESTS
# ============================================================

@pytest.mark.parametrize(
    "email, expected_violations",
    [
        ("customer@example.com", 0),
        (None, 0),
        (pd.NA, 0),
        ("", 0),
        ("   ", 0),
        (" customer@example.com ", 0),
        ("invalid-email", 1),
        ("customer@example", 1),
    ],
    ids=[
        "valid_email",
        "none_email",
        "pandas_missing_email",
        "empty_email",
        "whitespace_email",
        "trimmed_valid_email",
        "malformed_email",
        "missing_domain_extension",
    ],
)
def test_nullable_email_profiling(
    customers,
    products,
    stores,
    sales,
    email,
    expected_violations,
):
    from explore_data import validate_business_rules

    customers["Email"] = pd.Series(
        [email],
        dtype="string",
    )

    datasets = {
        "customers": customers,
        "products": products,
        "stores": stores,
        "sales": sales,
    }

    results, issues = validate_business_rules(datasets)

    email_result = results.loc[
        (results["dataset"] == "customers")
        & (
            results["validation_rule"]
            == "Invalid populated email"
        )
    ]

    assert len(email_result) == 1

    assert (
        email_result.iloc[0]["affected_rows"]
        == expected_violations
    )

    expected_status = (
        "FAIL" if expected_violations else "PASS"
    )

    assert (
        email_result.iloc[0]["status"]
        == expected_status
    )

    email_issues = issues.loc[
        (issues["dataset"] == "customers")
        & (
            issues["validation_rule"]
            == "Invalid populated email"
        )
    ]

    assert len(email_issues) == expected_violations

    if expected_violations:
        assert email_issues.iloc[0]["row_index"] == 0
        assert email_issues.iloc[0]["csv_line_number"] == 2
# ============================================================
# PR REVIEW: CONFLICTING BUSINESS KEY REGRESSION TESTS
# ============================================================

@pytest.mark.parametrize(
    "entity",
    ["product", "store"],
)
@pytest.mark.parametrize(
    "scenario",
    [
        "exact_duplicate",
        "conflicting_attributes",
        "reversed_order",
        "whitespace_id",
        "invalid_attribute",
        "foreign_key_rejection",
    ],
)
def test_master_business_key_handling(
    customers,
    products,
    stores,
    sales,
    entity,
    scenario,
):

    if entity == "product":
        original = products.copy()
        cleaner = clean_products
        key = "product_id"
        attribute = "product_name"
    else:
        original = stores.copy()
        cleaner = clean_stores
        key = "store_id"
        attribute = "store_name"

    conflicting = original.copy()

    if scenario != "exact_duplicate":
        conflicting.loc[0, attribute] = "Conflicting Name"

    if scenario == "whitespace_id":
        conflicting.loc[0, key] = (
            " " + conflicting.loc[0, key] + " "
        )

    if scenario == "invalid_attribute":
        if entity == "product":
            conflicting.loc[0, "unit_price"] = -100
        else:
            conflicting.loc[0, "city"] = None

    raw = pd.concat(
        [original, conflicting],
        ignore_index=True,
    )

    if scenario == "reversed_order":
        raw = raw.iloc[::-1].reset_index(drop=True)

    clean, audit, rejected, summary = cleaner(raw)

    if scenario == "exact_duplicate":

        assert len(clean) == 1
        assert len(rejected) == 0
        assert summary["removed_exact_duplicates"] == 1
        assert summary["conflicting_id_records"] == 0

    else:

        assert len(clean) == 0
        assert len(rejected) == 2
        assert summary["conflicting_id_records"] == 2

        assert rejected["rejection_reason"].str.contains(
            "Conflicting"
        ).all()

        assert (
            audit["action"]
            == f"REJECT_CONFLICTING_{entity.upper()}_ID"
        ).sum() == 2

    assert len(raw) == (
        len(clean)
        + len(rejected)
        + summary["removed_exact_duplicates"]
    )

    if scenario == "foreign_key_rejection":

        if entity == "product":
            products = clean
        else:
            stores = clean

        clean_sales_df, sales_audit, sales_rejected, rules, sales_summary = (
            clean_sales(
                sales,
                customers,
                products,
                stores,
            )
        )

        assert len(clean_sales_df) == 0
        assert len(sales_rejected) == 1# ============================================================
# PR REVIEW: TRANSACTION HEADER CONSISTENCY TESTS
# ============================================================

@pytest.mark.parametrize(
    "conflicting_field",
    [
        None,
        "customer_id",
        "store_id",
        "transaction_date",
        "payment_mode",
    ],
    ids=[
        "consistent_header",
        "conflicting_customer",
        "conflicting_store",
        "conflicting_date",
        "conflicting_payment",
    ],
)
def test_transaction_header_consistency(
    customers,
    products,
    stores,
    sales,
    conflicting_field,
):

    second_customer = customers.copy()
    second_customer.loc[0, "customer_id"] = "CUST00002"

    customers = pd.concat(
        [customers, second_customer],
        ignore_index=True,
    )

    second_product = products.copy()
    second_product.loc[0, "product_id"] = "PROD0002"

    products = pd.concat(
        [products, second_product],
        ignore_index=True,
    )

    second_store = stores.copy()
    second_store.loc[0, "store_id"] = "STORE002"

    stores = pd.concat(
        [stores, second_store],
        ignore_index=True,
    )

    first_line = sales.copy()

    second_line = sales.copy()
    second_line.loc[0, "product_id"] = "PROD0002"

    conflicting_values = {
        "customer_id": "CUST00002",
        "store_id": "STORE002",
        "transaction_date": "2025-01-02",
        "payment_mode": "Cash",
    }

    if conflicting_field is not None:

        second_line.loc[0, conflicting_field] = (
            conflicting_values[conflicting_field]
        )

    # Independent transaction must remain unaffected.
    independent_line = sales.copy()
    independent_line.loc[0, "transaction_id"] = "TXN000002"

    raw = pd.concat(
        [
            first_line,
            second_line,
            independent_line,
        ],
        ignore_index=True,
    )

    clean, audit, rejected, rules, summary = clean_sales(
        raw,
        customers,
        products,
        stores,
    )

    if conflicting_field is None:

        assert len(clean) == 3
        assert len(rejected) == 0

        assert (
            clean["transaction_id"] == "TXN000001"
        ).sum() == 2

    else:

        assert len(clean) == 1
        assert len(rejected) == 2

        assert (
            rejected["transaction_id"] == "TXN000001"
        ).all()

        assert (
            clean.iloc[0]["transaction_id"]
            == "TXN000002"
        )

    assert len(raw) == (
        len(clean)
        + len(rejected)
        + summary["removed_exact_duplicates"]
    )
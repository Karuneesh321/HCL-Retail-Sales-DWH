
# Retail Sales Data Warehouse - Data Dictionary

## 1. Document Information

- Project: HCL Model Hackathon - Day 01
- Contributor: Deekshith R
- GitHub: deekshithr01
- Module: Python ETL and Data Cleaning
- Version: 1.0
- Date: 21 December 2026

## 2. Dataset Overview

All datasets are synthetically generated using Python
with random seed 42.

The datasets contain fictional retail information and
intentional data quality issues for ETL testing.

- Format: CSV
- Encoding: UTF-8
- Currency: INR
- Sales period: January to December 2025
- Geography: India
- Source: Synthetic data generator

| Dataset | Baseline Rows | Raw Rows |
|---|---:|---:|
| Customers | 1000 | 1020 |
| Products | 200 | 200 |
| Stores | 20 | 20 |
| Sales | 10000 | 10030 |
| Total | 11220 | 11270 |

## 3. Customers Dataset

File: data/raw/customers.csv

Grain: One record per customer in the intended
clean customer master.

| Column | Logical Type | Description | Business Rule |
|---|---|---|---|
| customer_id | VARCHAR(20) | Customer identifier | Unique and mandatory after cleaning |
| customer_name | VARCHAR(100) | Fictional customer name | Non-empty after cleaning |
| Email | VARCHAR(150) | Customer email address | Valid format when present |
| City | VARCHAR(100) | Customer city | Standardized spelling |
| State | VARCHAR(100) | Customer state | Standardized spelling |
| registration_date | DATE | Customer registration date | Valid ISO date |

## 4. Products Dataset

File: data/raw/products.csv

Grain: One record per product.

| Column | Logical Type | Description | Business Rule |
|---|---|---|---|
| product_id | VARCHAR(20) | Product identifier | Unique and mandatory |
| product_name | VARCHAR(150) | Product description | Non-empty after cleaning |
| category | VARCHAR(100) | Product category | Valid category |
| unit_price | DECIMAL(12,2) | Product master price | Greater than zero |
| supplier_name | VARCHAR(100) | Supplier name | Non-empty |

## 5. Stores Dataset

File: data/raw/stores.csv

Grain: One record per retail store.

| Column | Logical Type | Description | Business Rule |
|---|---|---|---|
| store_id | VARCHAR(20) | Store identifier | Unique and mandatory |
| store_name | VARCHAR(100) | Retail store name | Non-empty |
| city | VARCHAR(100) | Store city | Standardized spelling |
| state | VARCHAR(100) | Store state | Standardized spelling |
| store_manager | VARCHAR(100) | Fictional manager name | Non-empty |

## 6. Sales Dataset

File: data/raw/sales.csv

Grain: One product line within a sales transaction.

| Column | Logical Type | Description | Business Rule |
|---|---|---|---|
| transaction_id | VARCHAR(20) | Transaction identifier | Mandatory |
| customer_id | VARCHAR(20) | Customer reference | Must exist in cleaned customers |
| product_id | VARCHAR(20) | Product reference | Must exist in cleaned products |
| store_id | VARCHAR(20) | Store reference | Must exist in cleaned stores |
| transaction_date | DATE | Purchase date | Valid and mandatory |
| quantity | INTEGER | Units purchased | Greater than zero |
| unit_price | DECIMAL(12,2) | Transaction unit price | Greater than zero |
| discount | DECIMAL(14,2) | Total line discount in INR | Between zero and gross sales |
| payment_mode | VARCHAR(30) | Payment method | Valid supported value |

### Transaction Grain

A transaction may contain multiple products.

Therefore, repeated transaction_id values are not
necessarily duplicate records.

The intended business key for this synthetic dataset
is the combination of transaction_id and product_id.

## 7. Derived Sales Measures

### Gross Sales

gross_sales = quantity * unit_price

### Net Sales

net_sales = gross_sales - discount

### Discount Percentage

discount_percentage = (discount / gross_sales) * 100

The discount percentage is an optional derived measure.

The discount column represents a monetary amount,
not a percentage.

Transaction prices must not automatically be replaced
with current product master prices.

## 8. Dataset Relationships

- Customers.customer_id -> Sales.customer_id
- Products.product_id -> Sales.product_id
- Stores.store_id -> Sales.store_id

Each master record can relate to multiple sales lines.

Foreign key violations are intentionally present
in the raw sales dataset for ETL testing.

## 9. Supported Values

### Product Categories

- Electronics
- Clothing
- Groceries
- Home Appliances
- Personal Care

### Payment Modes

- UPI
- Cash
- Credit Card
- Debit Card

## 10. Initial Data Quality Results

| Dataset | Missing Values | Exact Duplicate Rows |
|---|---:|---:|
| Customers | 10 | 20 |
| Products | 5 | 0 |
| Stores | 0 | 0 |
| Sales | 30 | 30 |
| Total | 45 | 50 |

Total intentional error injection events: 235.

Injection events may overlap on individual records.

## 11. Data Quality Issues

- Exact duplicate customer records
- Exact duplicate sales records
- Invalid customer email addresses
- Missing customer names
- Inconsistent city and state values
- Missing product names
- Negative product master prices
- Negative sales quantities
- Invalid transaction prices
- Negative and excessive discounts
- Unknown customer identifiers
- Unknown product identifiers
- Unknown store identifiers
- Missing transaction dates
- Missing transaction identifiers
- Missing payment modes

## 12. Data Lineage

Synthetic Dataset Generator
    -> Raw CSV Datasets
    -> Data Profiling
    -> Data Cleaning
    -> Data Transformation
    -> Processed CSV Datasets
    -> MySQL Data Warehouse
    -> SQL Analytics
    -> Dashboard

## 13. Reproducibility

Generator: src/etl/generate_datasets.py

Execution:

    python src/etl/generate_datasets.py

Random seed: 42

SHA-256 comparison of the four raw CSV files
across repeated executions passed successfully.

## 14. Limitations

- The datasets do not represent real commercial activity.
- Raw datasets contain intentional quality violations.
- Logical data types are proposed for warehouse integration.
- Final SQL data types must be coordinated with the
  database design team.
- Processed dataset schemas will be finalized after ETL.
- Error injection counts do not represent unique
  defective records.
- Reproducibility was verified in the current environment.

## 15. Supporting Reports

- reports/etl/dataset_generation_summary.csv
- reports/etl/injected_data_quality_issues.csv

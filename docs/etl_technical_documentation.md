# Retail Sales Data Warehouse — ETL Technical Documentation

## Project Information

| Parameter | Details |
|---|---|
| Project | Retail Sales Data Warehouse Development |
| Programme | HCL Model Hackathon |
| Day | 01 |
| Date | 21 December 2026 |
| Contributor | Deekshith R |
| Assigned Role | Python ETL and Data Quality Engineer |
| Development Branch | feature/python-etl |
| Programming Language | Python |
| Development Environment | Visual Studio Code |
| Version Control | Git and GitHub |

## 1. Executive Summary

This module implements an automated Extract, Transform and Load preparation pipeline for a retail sales data warehouse. It integrates synthetic dataset generation, exploratory data profiling, data quality assessment, master data cleaning, sales transaction validation, financial transformation, record reconciliation and automated testing.

The pipeline processes four retail datasets containing 11,270 raw records and produces 11,092 cleaned records for downstream MySQL data warehouse integration and business intelligence analysis.

All five pipeline stages executed successfully, and all 39 automated unit tests passed.

## 2. Objectives

- Generate reproducible synthetic retail datasets.
- Identify missing values, duplicate records and invalid business attributes.
- Implement automated data cleaning and transformation.
- Maintain referential integrity between sales and master datasets.
- Calculate gross sales, discounts and net sales.
- Maintain traceability through audit and rejection reports.
- Automate pipeline execution and correctness verification.
- Deliver warehouse-ready datasets for downstream integration.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14.8 | ETL development |
| Pandas | Data processing and transformation |
| NumPy | Numerical validation |
| Pytest | Automated unit testing |
| Hashlib | SHA-256 checksum verification |
| Logging | Pipeline execution monitoring |
| Subprocess | Pipeline orchestration |
| CSV | Source and processed data storage |
| Git | Version control |
| GitHub | Team collaboration |
| VS Code | Development environment |

## 4. ETL Architecture

```mermaid
flowchart TD
    A[Synthetic Dataset Generation] --> B[Raw CSV Datasets]
    B --> C[Data Profiling and Quality Assessment]
    C --> D[Customer Cleaning]
    C --> E[Product Cleaning]
    C --> F[Store Cleaning]
    D --> G[Sales Cleaning]
    E --> G
    F --> G
    G --> H[Financial Transformation]
    H --> I[Record and Financial Reconciliation]
    I --> J[Processed CSV Datasets]
    J --> K[Downstream MySQL Data Warehouse]
    K --> L[SQL Analytics and Power BI]
    C --> M[Data Quality Reports]
    G --> N[Audit and Rejection Reports]
    I --> O[Execution Reports]
    J --> P[Idempotency Verification]
```

The MySQL data warehouse, SQL analytics and Power BI components represent downstream team responsibilities.

## 5. Dataset Generation

The synthetic dataset generator creates realistic retail data using a fixed random seed of 42.

The datasets represent fictional Indian retail operations during the 2025 sales period, with monetary values expressed in INR.

| Dataset | Baseline Records | Raw Records |
|---|---:|---:|
| Customers | 1,000 | 1,020 |
| Products | 200 | 200 |
| Stores | 20 | 20 |
| Sales | 10,000 | 10,030 |
| Total | 11,220 | 11,270 |

Controlled data quality issues were introduced to evaluate the cleaning pipeline under realistic error conditions.

The generator also produces an injection audit report and dataset generation summary.

## 6. Data Profiling

The automated profiling module evaluates dataset dimensions, column data types, missing values, duplicates, numeric distributions and business rule violations.

### Profiling Results

| Metric | Result |
|---|---:|
| Raw records | 11,270 |
| Missing cells | 45 |
| Exact duplicate rows | 50 |
| Business rules evaluated | 33 |
| Rules passed | 13 |
| Rules failed | 20 |
| Total rule violations | 285 |
| Unique affected records | 232 |

Multiple rule violations can occur within a single record. Therefore, the number of violations is not equivalent to the number of affected records.

## 7. Data Cleaning Methodology

### 7.1 Customer Data

- Remove exact duplicate records.
- Normalize customer names, email addresses, cities and states.
- Replace missing customer names with Unknown Customer.
- Convert invalid email addresses to null values.
- Validate registration dates and customer identifiers.
- Resolve duplicate customer identifiers using completeness-based selection.
- Flag inconsistent city-state combinations for manual review.

Results:

| Metric | Result |
|---|---:|
| Raw customers | 1,020 |
| Cleaned customers | 1,000 |
| Exact duplicates removed | 20 |
| Missing names filled | 10 |
| Invalid emails nullified | 15 |
| Location review flags | 13 |
| Rejected customers | 0 |

### 7.2 Product Data

- Remove duplicate product records.
- Normalize product attributes and categories.
- Replace missing product names with Unknown Product.
- Validate product identifiers and supported categories.
- Replace invalid product prices using the median valid price within the corresponding category.
- Use a global median fallback when necessary.

Results:

| Metric | Result |
|---|---:|
| Raw products | 200 |
| Cleaned products | 200 |
| Missing product names filled | 5 |
| Invalid prices imputed | 5 |
| Rejected products | 0 |

Imputed product prices represent estimated replacement values rather than recovered original prices.

### 7.3 Store Data

- Remove duplicate store records.
- Normalize store names and geographical attributes.
- Validate mandatory store identifiers and locations.
- Handle missing store names and manager names.
- Flag inconsistent geographical attributes.

Results:

| Metric | Result |
|---|---:|
| Raw stores | 20 |
| Cleaned stores | 20 |
| Exact duplicates removed | 0 |
| Rejected stores | 0 |

### 7.4 Sales Data

- Remove exact duplicate sales records.
- Validate customer, product and store foreign keys.
- Validate transaction identifiers and dates.
- Ensure quantities are positive integers.
- Ensure unit prices are positive and finite.
- Validate discount amounts.
- Normalize payment modes.
- Reject conflicting transaction-product business keys.
- Check consistency of transaction-level attributes.
- Calculate gross sales and net sales.
- Preserve rejected source records with rejection reasons.

Results:

| Metric | Result |
|---|---:|
| Raw sales records | 10,030 |
| Cleaned sales records | 9,872 |
| Exact duplicates removed | 30 |
| Rejected sales records | 128 |
| Record retention | 98.42% |

## 8. Business Rules and Transformations

### 8.1 Sales Grain

Each sales record represents a product line within a retail transaction.

The composite business key consists of transaction_id and product_id.

A transaction may contain multiple products. Consequently, the number of sales records is different from the number of unique transactions.

### 8.2 Financial Calculations

Gross Sales = Quantity × Unit Price

Net Sales = Gross Sales − Discount

Discount is an absolute monetary amount, not a percentage.

The sales transaction unit price is retained independently of the current product master price to preserve historical transaction pricing.

### 8.3 Referential Integrity

| Sales Attribute | Referenced Dataset |
|---|---|
| customer_id | customers_clean.csv |
| product_id | products_clean.csv |
| store_id | stores_clean.csv |

Sales records with invalid foreign keys are rejected and documented.

## 9. Final Record Reconciliation

| Dataset | Raw | Cleaned | Duplicates Removed | Rejected |
|---|---:|---:|---:|---:|
| Customers | 1,020 | 1,000 | 20 | 0 |
| Products | 200 | 200 | 0 | 0 |
| Stores | 20 | 20 | 0 | 0 |
| Sales | 10,030 | 9,872 | 30 | 128 |
| Total | 11,270 | 11,092 | 50 | 128 |

Reconciliation equation:

Raw Records = Cleaned Records + Removed Duplicates + Rejected Records

11,270 = 11,092 + 50 + 128

All source records are accounted for.

Overall record retention: 98.42%.

Record reconciliation status: PASS.

## 10. Financial Reconciliation

| Metric | Actual Result |
|---|---:|
| Gross sales | INR 419,532,288.88 |
| Total discount | INR 41,808,567.58 |
| Net sales | INR 377,723,721.30 |
| Unique transactions | 3,964 |
| Total quantity | 54,551 |
| Financial reconciliation | PASS |

These financial figures are derived from synthetic retail datasets and do not represent actual commercial revenue.

## 11. Integrated Pipeline Execution

The run_etl.py module orchestrates the following stages:

1. Data profiling.
2. Customer cleaning.
3. Product cleaning.
4. Store cleaning.
5. Sales cleaning.

The pipeline verifies input availability, executes dependent modules sequentially, monitors execution status and performs final record and financial reconciliation.

### Recorded Execution Results

| Metric | Result |
|---|---:|
| Total stages | 5 |
| Executed stages | 5 |
| Passed stages | 5 |
| Failed stages | 0 |
| Recorded execution duration | 1.1545 seconds |
| Exit code | 0 |
| Overall pipeline status | PASS |

The recorded execution duration represents one local execution and is not a formal scalability benchmark.

## 12. Automated Unit Testing

Pytest is used to verify data cleaning functions, business rules and error handling.

| Test Category | Test Cases | Passed |
|---|---:|---:|
| Customer cleaning | 5 | 5 |
| Product cleaning | 5 | 5 |
| Store cleaning | 5 | 5 |
| Sales cleaning | 20 | 20 |
| Schema validation | 4 | 4 |
| Total | 39 | 39 |

Test pass rate: 100%.

Recorded execution durations: 0.44 seconds and 0.33 seconds.

The JUnit XML report is available at reports/etl/etl_test_results.xml.

The test pass rate does not represent complete code coverage.

## 13. Idempotency and Reproducibility

The verify_idempotency.py module is designed to execute the ETL pipeline twice and compare:

- Raw dataset SHA-256 checksums.
- Processed dataset SHA-256 checksums.
- Record counts.
- Gross sales and net sales.
- Discount totals.
- Unique transaction counts.
- Quantity totals.
- Duplicate sales business keys.

The pipeline overwrites processed datasets instead of appending records during repeated execution.

Refer to the generated idempotency summary for the actual execution status.

## 14. Repository Structure

```text
HCL-Retail-Sales-DWH/
├── data/
│   ├── raw/
│   └── processed/
├── src/
│   └── etl/
│       ├── generate_datasets.py
│       ├── explore_data.py
│       ├── clean_customers.py
│       ├── clean_products.py
│       ├── clean_stores.py
│       ├── clean_sales.py
│       ├── run_etl.py
│       ├── verify_idempotency.py
│       ├── requirements-etl.txt
│       └── tests/
│           └── test_etl.py
├── reports/
│   └── etl/
├── docs/
│   ├── etl_data_dictionary.md
│   └── etl_technical_documentation.md
└── screenshots/
    └── member1/
```

This structure describes the ETL contributor's scope within the shared team repository.

## 15. Execution Instructions

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r src/etl/requirements-etl.txt
```

Generate synthetic datasets when required:

```bash
python src/etl/generate_datasets.py
```

Execute the complete ETL pipeline:

```bash
python src/etl/run_etl.py
```

Execute automated unit tests:

```bash
python -m pytest src/etl/tests/test_etl.py -v
```

Generate the automated testing report:

```bash
python -m pytest src/etl/tests/test_etl.py -v \
--junitxml=reports/etl/etl_test_results.xml
```

Execute idempotency verification:

```bash
python src/etl/verify_idempotency.py
```

## 16. Downstream Integration

The following cleaned datasets are prepared for the data warehouse team:

| File | Target Warehouse Table |
|---|---|
| customers_clean.csv | Dim_Customer |
| products_clean.csv | Dim_Product |
| stores_clean.csv | Dim_Store |
| sales_clean.csv | Fact_Sales |

The date dimension can be generated from the sales transaction dates.

Downstream developers should accommodate nullable customer email values and review flagged geographical inconsistencies.

The financial and record reconciliation results provide reference values for validating MySQL loading, SQL analytics and dashboard calculations.

## 17. Challenges and Solutions

| Challenge | Implemented Solution |
|---|---|
| Duplicate records | Exact duplicate removal and business key validation |
| Invalid email addresses | Format validation and null replacement |
| Missing descriptive attributes | Controlled placeholder values |
| Invalid product prices | Category-based median imputation |
| Invalid foreign keys | Validation against cleaned master datasets |
| Invalid discounts | Gross sales and discount consistency checks |
| Unexplained record loss | Record reconciliation |
| Manual execution of multiple scripts | Integrated pipeline orchestration |
| Verification of cleaning logic | Automated Pytest testing |
| Repeat-run consistency | SHA-256 verification module |

## 18. Limitations

- The datasets are synthetic rather than actual retail operational data.
- Some customer geographical inconsistencies require manual review.
- Imputed product prices are estimated values.
- Rejected sales lines may result in partially retained transactions.
- Financial calculations use floating-point arithmetic with rounding.
- Pipeline failures may leave partially updated output files.
- MySQL loading and database-level idempotency are outside the ETL contributor's assigned scope.
- Large-scale performance and cloud deployment have not been evaluated.

## 19. Future Enhancements

- Incremental ETL processing.
- Database-level upsert operations.
- Decimal-based financial calculations.
- Transactional output publishing.
- Automated CI/CD integration.
- Data quality monitoring dashboards.
- Cloud-based pipeline orchestration.
- Centralized error monitoring and alerting.

## 20. Conclusion

The implemented ETL module provides an automated and auditable data preparation workflow for the retail sales data warehouse. It successfully reconciles 11,270 raw records into 11,092 cleaned records, removes 50 exact duplicates and documents 128 rejected sales records.

All five integrated pipeline stages and 39 automated unit tests passed. The resulting datasets provide a structured foundation for downstream dimensional modelling, MySQL integration, SQL analytics and business intelligence reporting.

---

**Prepared by:** Deekshith R

**Role:** Python ETL and Data Quality Engineer

**Project:** HCL Model Hackathon — Day 01
## 21. Pull Request Review Improvements

Following the initial pull request review, the ETL implementation was enhanced to improve data quality, reliability and automated testing.

### 21.1 Nullable Customer Email Validation

Customer email is treated as an optional attribute. Missing, empty and whitespace-only values are permitted, while populated email addresses are checked for valid formatting.

### 21.2 ETL Pipeline Failure Handling

- Unique execution identifiers for individual pipeline runs.
- Explicit RUNNING, PASS and FAIL execution statuses.
- Identification of the failed pipeline stage.
- Invalidation of outdated pipeline-level reports.
- Removal of reconciliation reports following unsuccessful execution.
- Atomic replacement of the execution summary.
- Non-zero exit codes for unsuccessful executions.

### 21.3 Conflicting Master Data Business Keys

Exact duplicate records are removed while retaining one representative record. Non-exact product and store records sharing the same normalized business ID are quarantined rather than resolved through arbitrary first-record selection.

Conflict detection is performed before imputation to prevent conflicting records from influencing data corrections. Rejected records are preserved for investigation, and sales referencing unavailable master records are subject to foreign key validation.

### 21.4 Automated Regression Testing

Additional regression tests cover:

- Nullable and malformed customer emails.
- Missing input datasets.
- Pipeline stage failures.
- Running execution status.
- Financial reconciliation failures.
- Missing ETL scripts.
- Conflicting product and store business IDs.
- Input-order independence.
- Business ID whitespace normalization.
- Foreign key rejection.
- Transaction header consistency.

### 21.5 Operational Limitations

The pipeline assumes sequential, single-instance execution. Pipeline-level reports are invalidated following failure, but processed datasets are not published as a single atomic transaction.

Downstream consumers must verify the latest execution status before consuming processed data.

Conflicting master records require manual investigation or an authoritative source before they can be restored. Transaction header consistency is evaluated on surviving valid sales lines.
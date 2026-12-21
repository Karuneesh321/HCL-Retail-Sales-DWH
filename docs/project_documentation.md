# Dataset and ETL Validation Results

## 1. Dataset Record Counts

The project contains four raw datasets. The following counts were obtained from the completed Python ETL execution and record reconciliation reports.

| Dataset | Raw Records | Cleaned Records | Duplicate Records Removed | Rejected Records | Retention |
|---|---:|---:|---:|---:|---:|
| Customers | 1,020 | 1,000 | 20 | 0 | 98.04% |
| Products | 200 | 200 | 0 | 0 | 100.00% |
| Stores | 20 | 20 | 0 | 0 | 100.00% |
| Sales | 10,030 | 9,872 | 30 | 128 | 98.42% |
| **Total** | **11,270** | **11,092** | **50** | **128** | — |

All raw records are accounted for through cleaned, duplicate-removed, and rejected records.

## 2. ETL Validation

The Python ETL pipeline was executed successfully.

### ETL Execution Summary

- Total ETL stages: 5
- Executed stages: 5
- Passed stages: 5
- Failed stages: 0
- Pipeline status: PASS
- Execution duration: Approximately 2.48 seconds

### Stage-wise Results

| ETL Stage | Script | Status |
|---|---|---|
| Data Profiling | `explore_data.py` | PASS |
| Customer Cleaning | `clean_customers.py` | PASS |
| Product Cleaning | `clean_products.py` | PASS |
| Store Cleaning | `clean_stores.py` | PASS |
| Sales Cleaning | `clean_sales.py` | PASS |

### Automated Test Results

The Python ETL test suite was executed using `python -m pytest -v`.

- Total tests collected: 69
- Tests passed: 69
- Tests failed: 0
- Test execution time: 6.38 seconds

**Test Result: 69/69 PASSED**

### Financial Reconciliation

| Metric | Actual Value |
|---|---:|
| Gross Sales | 419,532,288.88 |
| Total Discount | 41,808,567.58 |
| Net Sales | 377,723,721.30 |
| Expected Net Sales | 377,723,721.30 |
| Unique Transactions | 3,964 |
| Total Quantity | 54,551 |
| Reconciliation Status | PASS |

The calculated net sales match the expected net sales, confirming successful financial reconciliation.

**Overall ETL Validation Status: PASSED**

## 3. Additional Data Quality Validations

The ETL test suite includes checks for:

- Missing and duplicate records.
- Data types, formats, and invalid values.
- Customer, product, store, and sales data validation.
- Transaction and product business-key handling.
- Multiple products per transaction.
- Sales financial calculations and reconciliation.
- Transaction header consistency.
- Invalid foreign keys and rejected records.
- Pipeline failure handling and execution status.

The automated test suite passed all 69 tests.

Historical price validation and any additional business-rule checks not covered by the completed test suite remain subject to further validation.

## 4. Database Schema

The final MySQL database schema, including fact tables, dimension tables, primary keys, and foreign keys, will be added after database development and validation are completed.

**Status: PENDING**

## 5. Dashboard Details

The final dashboard screenshots, KPI definitions, visualisation details, and dashboard validation results will be added after dashboard development is completed.

**Status: PENDING**

## 6. Validation Status

| Project Module | Validation Status |
|---|---|
| Dataset Record Counts | COMPLETED |
| Python ETL Pipeline | COMPLETED |
| ETL Stage Validation | 5/5 PASSED |
| Automated ETL Tests | 69/69 PASSED |
| Record Reconciliation | COMPLETED |
| Financial Reconciliation | PASSED |
| MySQL Database Validation | PENDING |
| SQL Validation | PENDING |
| Dashboard Validation | PENDING |

Dataset and Python ETL validation have been successfully completed. MySQL, SQL, and dashboard validation will be updated as the remaining project modules are developed and tested.
# MySQL Retail Sales Warehouse

## Model

The warehouse is a transaction line star. `fact_sales` has one row per
`transaction_id + product_id` and stores quantity, unit price, discount,
gross sales, net sales and payment mode. Dimensions use generated surrogate
keys. Their source IDs remain unique natural keys. Customer email is nullable.
All monetary columns use fixed precision `DECIMAL`.

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_SALES : customer_key
    DIM_PRODUCT  ||--o{ FACT_SALES : product_key
    DIM_STORE    ||--o{ FACT_SALES : store_key
    DIM_DATE     ||--o{ FACT_SALES : date_key
    DIM_CUSTOMER { bigint customer_key PK string customer_id UK string email }
    DIM_PRODUCT  { bigint product_key PK string product_id UK decimal unit_price }
    DIM_STORE    { bigint store_key PK string store_id UK }
    DIM_DATE     { int date_key PK date full_date UK int year_number int month_number }
    FACT_SALES   { bigint sales_key PK string transaction_id bigint customer_key FK bigint product_key FK bigint store_key FK int date_key FK decimal gross_sales decimal discount decimal net_sales }
```

## Requirements

- MySQL 8.0+ (schema uses `utf8mb4_0900_ai_ci`)
- Python 3.10+
- Python packages: `pandas`, `SQLAlchemy`, `PyMySQL`
- Processed files: `data/processed/{customers,products,stores,sales}_clean.csv`

Install the Python packages with `python -m pip install pandas SQLAlchemy PyMySQL`.
Create the database and tables in order:

```powershell
mysql -u YOUR_USER -p < sql/01_create_database.sql
mysql -u YOUR_USER -p retail_sales_dwh < sql/02_create_tables.sql
```

Set credentials in the process environment. No password belongs in source control.

```powershell
$env:MYSQL_USER = 'warehouse_loader'
$env:MYSQL_PASSWORD = Read-Host 'MySQL password'
$env:MYSQL_HOST = 'localhost'
$env:MYSQL_PORT = '3306'
$env:MYSQL_DATABASE = 'retail_sales_dwh'
python src/warehouse/load_warehouse.py
```

Alternatively, provide `MYSQL_URL` as a SQLAlchemy URL. The loader uses a
single database transaction: it upserts customer, product and store dimensions,
upserts dates found in distinct sales transaction dates, replaces the fact
snapshot, and checks row counts and financial totals before commit. A database
error or failed check rolls back the full transaction. Re-running yields the
same dimension natural keys and replaces facts without duplicate grain rows.
The loader requires the specified source record counts and rejects unknown
dimension IDs and duplicate source grain before connecting.

## Validation

Run after the loader:

```powershell
mysql -u YOUR_USER -p retail_sales_dwh < sql/05_validate_warehouse.sql
```

Expected counts are 1,000 customers, 200 products, 20 stores and 9,872 sales
lines. Duplicate-grain and missing-FK queries should return no rows or zero
counts. Expected source totals are gross `419532288.88`, discount
`41808567.58`, and net `377723721.30`; `gross - discount` must equal net.

`sql/03_load_dimensions.sql` and `sql/04_load_fact_sales.sql` identify the
corresponding loader phases; the Python loader is the executable bulk-load
path because it validates CSV contents and resolves natural keys safely.
`sql/02_analytics_queries.sql` contains the project analytics query entrypoint.

## Checks performed for this implementation

Local CSV inspection confirmed all four stated row counts and columns, zero
duplicate source `(transaction_id, product_id)` pairs, and exact reference
financial totals. These checks do not establish that a MySQL server accepted
the schema or that a warehouse load completed; that requires a configured
MySQL instance and credentials.

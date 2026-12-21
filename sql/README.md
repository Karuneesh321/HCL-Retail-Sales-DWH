# Retail Sales Data Warehouse — Database Structure

## Database

- **Name:** `retail_sales_dwh`
- **Platform:** MySQL 8.0
- **Character set and collation:** `utf8mb4` / `utf8mb4_0900_ai_ci`
- **Storage engine:** InnoDB
- **Model:** Star schema with four dimensions and one sales fact table.

`fact_sales` has a grain of **one row per transaction and product**. A transaction containing multiple products therefore has multiple fact rows.

## Entity relationship overview

```text
dim_customer ─┐
dim_product  ──┤
dim_store    ──┼──< fact_sales
 dim_date    ──┘
```

Each dimension has a one-to-many relationship with `fact_sales`. The fact table stores surrogate keys referencing the dimensions; source identifiers remain in the dimension tables.

## Tables

### `dim_customer`

Customer attributes keyed by the warehouse-generated `customer_key`.

| Column | Type | Rules / description |
| --- | --- | --- |
| `customer_key` | `BIGINT UNSIGNED` | Primary key; auto-increment surrogate key. |
| `customer_id` | `VARCHAR(20)` | Required, unique source customer identifier. |
| `customer_name` | `VARCHAR(100)` | Required customer name. |
| `email` | `VARCHAR(254)` | Optional email address. |
| `city` | `VARCHAR(100)` | Customer city. |
| `state` | `VARCHAR(100)` | Customer state or region. |
| `registration_date` | `DATE` | Customer registration date. |

### `dim_product`

Product attributes keyed by the warehouse-generated `product_key`.

| Column | Type | Rules / description |
| --- | --- | --- |
| `product_key` | `BIGINT UNSIGNED` | Primary key; auto-increment surrogate key. |
| `product_id` | `VARCHAR(20)` | Required, unique source product identifier. |
| `product_name` | `VARCHAR(150)` | Required product name. |
| `category` | `VARCHAR(100)` | Product category. |
| `unit_price` | `DECIMAL(14,2)` | Product unit price. |
| `supplier_name` | `VARCHAR(100)` | Supplier name. |

### `dim_store`

Store attributes keyed by the warehouse-generated `store_key`.

| Column | Type | Rules / description |
| --- | --- | --- |
| `store_key` | `BIGINT UNSIGNED` | Primary key; auto-increment surrogate key. |
| `store_id` | `VARCHAR(20)` | Required, unique source store identifier. |
| `store_name` | `VARCHAR(150)` | Required store name. |
| `city` | `VARCHAR(100)` | Store city. |
| `state` | `VARCHAR(100)` | Store state or region. |
| `store_manager` | `VARCHAR(100)` | Store manager name. |

### `dim_date`

Calendar attributes for dates that occur in sales transactions. The loader uses an integer date key (typically `YYYYMMDD`). This table contains transaction dates rather than a complete calendar, so date periods without sales are not represented.

| Column | Type | Rules / description |
| --- | --- | --- |
| `date_key` | `INT UNSIGNED` | Primary key; integer date surrogate key. |
| `full_date` | `DATE` | Required, unique calendar date. |
| `day_number` | `TINYINT UNSIGNED` | Required day of month. |
| `month_number` | `TINYINT UNSIGNED` | Required month number. |
| `month_name` | `VARCHAR(12)` | Required month name. |
| `quarter_number` | `TINYINT UNSIGNED` | Required quarter number. |
| `year_number` | `SMALLINT UNSIGNED` | Required year. |
| `day_name` | `VARCHAR(12)` | Required weekday name. |

### `fact_sales`

Sales measures and dimension references. The unique constraint on `(transaction_id, product_key)` enforces the declared grain.

| Column | Type | Rules / description |
| --- | --- | --- |
| `sales_key` | `BIGINT UNSIGNED` | Primary key; auto-increment fact-row key. |
| `transaction_id` | `VARCHAR(30)` | Required source transaction identifier. |
| `customer_key` | `BIGINT UNSIGNED` | Required FK to `dim_customer.customer_key`. |
| `product_key` | `BIGINT UNSIGNED` | Required FK to `dim_product.product_key`. |
| `store_key` | `BIGINT UNSIGNED` | Required FK to `dim_store.store_key`. |
| `date_key` | `INT UNSIGNED` | Required FK to `dim_date.date_key`. |
| `quantity` | `INT UNSIGNED` | Required units sold. |
| `unit_price` | `DECIMAL(14,2)` | Required unit price for the sales line. |
| `discount` | `DECIMAL(14,2)` | Required discount amount for the sales line. |
| `gross_sales` | `DECIMAL(16,2)` | Required gross sales amount. |
| `net_sales` | `DECIMAL(16,2)` | Required realized revenue after discount; `gross_sales - discount`. |
| `payment_mode` | `VARCHAR(50)` | Payment method; nullable. |

Indexes and constraints:

- Primary key: `sales_key`.
- Unique key: `(transaction_id, product_key)`.
- Foreign keys: `customer_key`, `product_key`, `store_key`, and `date_key` reference their corresponding dimension primary keys.
- Secondary indexes: `customer_key`, `store_key`, and `date_key`; the unique transaction/product key also indexes `product_key`.

## SQL files and execution order

1. Run `01_create_database.sql` to create the database and all five tables.
2. Run the Python warehouse loader (`src/warehouse/load_warehouse.py`) to load dimensions and then rebuild/load `fact_sales`. The SQL load scripts document this loader-based process; data is not imported directly with SQL `LOAD DATA`.
3. Run `05_validate_warehouse.sql` to check row counts, duplicate grain, referential integrity, and sales reconciliation.
4. Use `02_analytics_queries.sql` for analysis queries.

`02_create_tables.sql` also contains the table definitions for use when the database already exists. It selects `retail_sales_dwh` but does not create that database.

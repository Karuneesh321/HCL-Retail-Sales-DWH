-- Dimension loads are performed by src/warehouse/load_warehouse.py. It uses
-- parameterized executemany upserts in one transaction and resolves surrogate
-- keys from the natural keys. CSV import via SQL is intentionally avoided so
-- the Python loader can validate keys and handle nullable customer emails.
-- Run the loader after 02_create_tables.sql; then run 05_validate_warehouse.sql.
USE retail_sales_dwh;

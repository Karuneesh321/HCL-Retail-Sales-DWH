-- Fact load is performed by src/warehouse/load_warehouse.py after all
-- dimensions and distinct transaction dates have been loaded. The loader
-- rebuilds the fact table transactionally, resolving each FK from IDs.
USE retail_sales_dwh;

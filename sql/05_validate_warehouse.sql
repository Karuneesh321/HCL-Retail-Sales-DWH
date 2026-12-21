USE retail_sales_dwh;

-- Counts
SELECT 'customers' AS entity, COUNT(*) AS row_count FROM dim_customer
UNION ALL SELECT 'products', COUNT(*) FROM dim_product
UNION ALL SELECT 'stores', COUNT(*) FROM dim_store
UNION ALL SELECT 'sales', COUNT(*) FROM fact_sales;

-- Grain must return zero rows.
SELECT transaction_id, product_key, COUNT(*) AS duplicate_count
FROM fact_sales GROUP BY transaction_id, product_key HAVING COUNT(*) > 1;

-- Referential integrity (all must be zero; enforced by FKs)
SELECT
 (SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_customer d USING (customer_key) WHERE d.customer_key IS NULL) AS missing_customers,
 (SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_product d USING (product_key) WHERE d.product_key IS NULL) AS missing_products,
 (SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_store d USING (store_key) WHERE d.store_key IS NULL) AS missing_stores,
 (SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_date d USING (date_key) WHERE d.date_key IS NULL) AS missing_dates;

-- Expected from the verified source datasets: 419532288.88, 41808567.58,
-- 377723721.30. Reconciliation delta should be 0.00.
SELECT COUNT(*) AS sales_lines, SUM(gross_sales) AS gross_sales,
       SUM(discount) AS discount, SUM(net_sales) AS net_sales,
       SUM(gross_sales) - SUM(discount) AS calculated_net,
       SUM(net_sales) - (SUM(gross_sales) - SUM(discount)) AS net_delta
FROM fact_sales;

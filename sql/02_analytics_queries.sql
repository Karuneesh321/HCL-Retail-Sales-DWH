-- ============================================================================
-- HCL RETAIL SALES DATA WAREHOUSE | MYSQL 8.0 ANALYTICS
-- Grain: one fact_sales row per transaction_id + product_key.
-- Run one numbered SELECT at a time (or a whole section) in MySQL Workbench.
-- Net sales represents realized revenue; no cost data exists to calculate profit.
-- ============================================================================

USE retail_sales_dwh;

-- 01. BUSINESS KPIs

-- Query 01: Overall sales, volume, customer and transaction KPIs.
SELECT
    SUM(f.gross_sales) AS total_gross_sales,
    SUM(f.discount) AS total_discounts,
    SUM(f.net_sales) AS total_net_sales,
    SUM(f.quantity) AS total_units_sold,
    COUNT(DISTINCT f.transaction_id) AS distinct_transactions,
    COUNT(DISTINCT f.customer_key) AS unique_customers,
    SUM(f.net_sales) / NULLIF(COUNT(DISTINCT f.transaction_id), 0) AS average_transaction_value
FROM fact_sales AS f;


-- 02. TIME ANALYSIS

-- Query 02: Monthly realized revenue and transaction trend. Months without sales
-- are absent because dim_date contains transaction dates rather than a calendar.
SELECT
    d.year_number,
    d.month_number,
    d.month_name,
    SUM(f.net_sales) AS monthly_net_sales,
    SUM(f.gross_sales) AS monthly_gross_sales,
    COUNT(DISTINCT f.transaction_id) AS distinct_transactions
FROM fact_sales AS f
JOIN dim_date AS d ON d.date_key = f.date_key
GROUP BY d.year_number, d.month_number, d.month_name
ORDER BY d.year_number, d.month_number;

-- Query 03: Yearly realized revenue and transaction trend.
SELECT
    d.year_number,
    SUM(f.net_sales) AS yearly_net_sales,
    SUM(f.gross_sales) AS yearly_gross_sales,
    COUNT(DISTINCT f.transaction_id) AS distinct_transactions,
    SUM(f.quantity) AS units_sold
FROM fact_sales AS f
JOIN dim_date AS d ON d.date_key = f.date_key
GROUP BY d.year_number
ORDER BY d.year_number;

-- Query 04: Best-performing year-month by realized revenue; chronological fields
-- break ties deterministically after the revenue measure.
WITH monthly_sales AS (
    SELECT d.year_number, d.month_number, d.month_name,
           SUM(f.net_sales) AS monthly_net_sales,
           COUNT(DISTINCT f.transaction_id) AS distinct_transactions
    FROM fact_sales AS f
    JOIN dim_date AS d ON d.date_key = f.date_key
    GROUP BY d.year_number, d.month_number, d.month_name
)
SELECT year_number, month_number, month_name, monthly_net_sales, distinct_transactions
FROM monthly_sales
ORDER BY monthly_net_sales DESC, year_number ASC, month_number ASC
LIMIT 1;

-- Query 05: Month-over-month revenue change and percentage growth. LAG compares
-- each active month with the previous active month in the result set.
WITH monthly_sales AS (
    SELECT d.year_number, d.month_number,
           SUM(f.net_sales) AS monthly_net_sales
    FROM fact_sales AS f
    JOIN dim_date AS d ON d.date_key = f.date_key
    GROUP BY d.year_number, d.month_number
), month_comparison AS (
    SELECT year_number, month_number, monthly_net_sales,
           LAG(monthly_net_sales) OVER (ORDER BY year_number, month_number) AS previous_active_month_sales
    FROM monthly_sales
)
SELECT year_number, month_number, monthly_net_sales, previous_active_month_sales,
       monthly_net_sales - previous_active_month_sales AS mom_revenue_change,
       100.0 * (monthly_net_sales - previous_active_month_sales)
           / NULLIF(previous_active_month_sales, 0) AS mom_revenue_growth_pct
FROM month_comparison
ORDER BY year_number, month_number;


-- 03. PRODUCT ANALYSIS

-- Query 06: Realized revenue, units and distinct transactions by product.
SELECT p.product_id, p.product_name, p.category,
       SUM(f.net_sales) AS net_sales,
       SUM(f.quantity) AS units_sold,
       COUNT(DISTINCT f.transaction_id) AS distinct_transactions
FROM fact_sales AS f
JOIN dim_product AS p ON p.product_key = f.product_key
GROUP BY p.product_key, p.product_id, p.product_name, p.category
ORDER BY net_sales DESC, units_sold DESC, p.product_id;

-- Query 07: Category revenue and each category's contribution to total revenue.
WITH category_sales AS (
    SELECT p.category, SUM(f.net_sales) AS category_net_sales
    FROM fact_sales AS f
    JOIN dim_product AS p ON p.product_key = f.product_key
    GROUP BY p.category
), warehouse_sales AS (
    SELECT SUM(net_sales) AS total_net_sales FROM fact_sales
)
SELECT c.category, c.category_net_sales,
       100.0 * c.category_net_sales / NULLIF(w.total_net_sales, 0) AS revenue_contribution_pct
FROM category_sales AS c
CROSS JOIN warehouse_sales AS w
ORDER BY c.category_net_sales DESC, c.category;

-- Query 08: Top five products by realized revenue, with deterministic tie breaks.
SELECT p.product_id, p.product_name, p.category,
       SUM(f.net_sales) AS net_sales, SUM(f.quantity) AS units_sold
FROM fact_sales AS f
JOIN dim_product AS p ON p.product_key = f.product_key
GROUP BY p.product_key, p.product_id, p.product_name, p.category
ORDER BY net_sales DESC, units_sold DESC, p.product_id
LIMIT 5;

-- Query 09: Top five products by quantity sold, with deterministic tie breaks.
SELECT p.product_id, p.product_name, p.category,
       SUM(f.quantity) AS units_sold, SUM(f.net_sales) AS net_sales
FROM fact_sales AS f
JOIN dim_product AS p ON p.product_key = f.product_key
GROUP BY p.product_key, p.product_id, p.product_name, p.category
ORDER BY units_sold DESC, net_sales DESC, p.product_id
LIMIT 5;


-- 04. CUSTOMER ANALYSIS

-- Query 10: Top five customers by total realized spending.
SELECT c.customer_id, c.customer_name,
       SUM(f.net_sales) AS customer_net_spending,
       COUNT(DISTINCT f.transaction_id) AS distinct_transactions
FROM fact_sales AS f
JOIN dim_customer AS c ON c.customer_key = f.customer_key
GROUP BY c.customer_key, c.customer_id, c.customer_name
ORDER BY customer_net_spending DESC, distinct_transactions DESC, c.customer_id
LIMIT 5;

-- Query 11: Customers classified by purchase frequency, with customer counts
-- and revenue per group. A transaction is counted once across all its lines.
WITH customer_activity AS (
    SELECT c.customer_key, COUNT(DISTINCT f.transaction_id) AS transaction_count,
           SUM(f.net_sales) AS customer_net_spending
    FROM dim_customer AS c
    JOIN fact_sales AS f ON f.customer_key = c.customer_key
    GROUP BY c.customer_key
)
SELECT CASE WHEN transaction_count = 1 THEN 'One-time customer'
            ELSE 'Repeat customer' END AS purchase_segment,
       COUNT(*) AS customer_count,
       SUM(customer_net_spending) AS segment_net_sales,
       AVG(customer_net_spending) AS average_customer_net_spending
FROM customer_activity
GROUP BY CASE WHEN transaction_count = 1 THEN 'One-time customer'
              ELSE 'Repeat customer' END
ORDER BY customer_count DESC, purchase_segment;

-- Query 12: Spending segmentation into four customer quartiles. Quartile 1 is
-- the highest-spending group. Customer ID makes NTILE assignment deterministic.
WITH customer_spending AS (
    SELECT c.customer_key, c.customer_id, c.customer_name,
           SUM(f.net_sales) AS total_net_spending
    FROM dim_customer AS c
    JOIN fact_sales AS f ON f.customer_key = c.customer_key
    GROUP BY c.customer_key, c.customer_id, c.customer_name
), customer_quartiles AS (
    SELECT customer_id, customer_name, total_net_spending,
           NTILE(4) OVER (ORDER BY total_net_spending DESC, customer_id) AS spending_quartile
    FROM customer_spending
)
SELECT spending_quartile,
       CASE spending_quartile
           WHEN 1 THEN 'Q1 - highest spending'
           WHEN 2 THEN 'Q2'
           WHEN 3 THEN 'Q3'
           ELSE 'Q4 - lowest spending'
       END AS spending_segment,
       COUNT(*) AS customer_count,
       SUM(total_net_spending) AS segment_net_sales,
       AVG(total_net_spending) AS average_customer_net_spending
FROM customer_quartiles
GROUP BY spending_quartile
ORDER BY spending_quartile;

-- Query 13: Average spending and purchase frequency among customers who bought.
-- Frequency is distinct transactions per purchasing customer.
WITH customer_activity AS (
    SELECT f.customer_key,
           SUM(f.net_sales) AS customer_net_spending,
           COUNT(DISTINCT f.transaction_id) AS transaction_count
    FROM fact_sales AS f
    GROUP BY f.customer_key
)
SELECT COUNT(*) AS purchasing_customers,
       AVG(customer_net_spending) AS average_customer_net_spending,
       AVG(transaction_count) AS average_transactions_per_customer,
       SUM(customer_net_spending) / NULLIF(SUM(transaction_count), 0) AS average_net_sales_per_customer_transaction
FROM customer_activity;


-- 05. STORE ANALYSIS

-- Query 14: Revenue, distinct transactions and units by store.
SELECT s.store_id, s.store_name, s.city, s.state,
       SUM(f.net_sales) AS net_sales,
       COUNT(DISTINCT f.transaction_id) AS distinct_transactions,
       SUM(f.quantity) AS units_sold
FROM fact_sales AS f
JOIN dim_store AS s ON s.store_key = f.store_key
GROUP BY s.store_key, s.store_id, s.store_name, s.city, s.state
ORDER BY net_sales DESC, distinct_transactions DESC, s.store_id;

-- Query 15: Top five stores by realized revenue.
SELECT s.store_id, s.store_name, s.city, s.state,
       SUM(f.net_sales) AS net_sales,
       COUNT(DISTINCT f.transaction_id) AS distinct_transactions
FROM fact_sales AS f
JOIN dim_store AS s ON s.store_key = f.store_key
GROUP BY s.store_key, s.store_id, s.store_name, s.city, s.state
ORDER BY net_sales DESC, distinct_transactions DESC, s.store_id
LIMIT 5;

-- Query 16: State-wise store performance.
SELECT s.state,
       SUM(f.net_sales) AS net_sales,
       COUNT(DISTINCT f.transaction_id) AS distinct_transactions,
       COUNT(DISTINCT s.store_key) AS stores,
       SUM(f.quantity) AS units_sold
FROM fact_sales AS f
JOIN dim_store AS s ON s.store_key = f.store_key
GROUP BY s.state
ORDER BY net_sales DESC, s.state;

-- Query 17: City-wise store performance, with state to distinguish same-name cities.
SELECT s.state, s.city,
       SUM(f.net_sales) AS net_sales,
       COUNT(DISTINCT f.transaction_id) AS distinct_transactions,
       COUNT(DISTINCT s.store_key) AS stores,
       SUM(f.quantity) AS units_sold
FROM fact_sales AS f
JOIN dim_store AS s ON s.store_key = f.store_key
GROUP BY s.state, s.city
ORDER BY net_sales DESC, s.state, s.city;


-- 06. PAYMENT AND DISCOUNT ANALYSIS

-- Query 18: Revenue, transaction count and sales-line count by payment mode.
SELECT f.payment_mode,
       SUM(f.net_sales) AS net_sales,
       COUNT(DISTINCT f.transaction_id) AS distinct_transactions,
       COUNT(*) AS sales_lines
FROM fact_sales AS f
GROUP BY f.payment_mode
ORDER BY net_sales DESC, f.payment_mode;

-- Query 19: Overall discount metrics and discount as a share of gross sales.
SELECT SUM(f.discount) AS total_discount,
       AVG(f.discount) AS average_discount_per_sales_line,
       SUM(f.gross_sales) AS total_gross_sales,
       100.0 * SUM(f.discount) / NULLIF(SUM(f.gross_sales), 0) AS discount_pct_of_gross_sales
FROM fact_sales AS f;

-- Query 20: Compare discounted and non-discounted sales lines and transactions.
SELECT CASE WHEN f.discount > 0 THEN 'Discounted' ELSE 'Non-discounted' END AS discount_status,
       COUNT(*) AS sales_lines,
       COUNT(DISTINCT f.transaction_id) AS distinct_transactions,
       SUM(f.gross_sales) AS gross_sales,
       SUM(f.discount) AS total_discount,
       SUM(f.net_sales) AS net_sales,
       AVG(f.discount) AS average_discount_per_sales_line,
       100.0 * SUM(f.discount) / NULLIF(SUM(f.gross_sales), 0) AS discount_pct_of_gross_sales
FROM fact_sales AS f
GROUP BY CASE WHEN f.discount > 0 THEN 'Discounted' ELSE 'Non-discounted' END
ORDER BY net_sales DESC, discount_status;


-- 07. ADVANCED BUSINESS ANALYSIS

-- Query 21: Products whose revenue is above the average product revenue.
-- CTE + HAVING answer which products outperform the product-level average.
WITH product_sales AS (
    SELECT p.product_key, p.product_id, p.product_name,
           SUM(f.net_sales) AS product_net_sales,
           SUM(f.quantity) AS units_sold
    FROM fact_sales AS f
    JOIN dim_product AS p ON p.product_key = f.product_key
    GROUP BY p.product_key, p.product_id, p.product_name
)
SELECT product_id, product_name, product_net_sales, units_sold
FROM product_sales
WHERE product_net_sales > (SELECT AVG(product_net_sales) FROM product_sales)
ORDER BY product_net_sales DESC, units_sold DESC, product_id;

-- Query 22: Customer repeat-purchase summary using HAVING to retain repeat buyers.
SELECT c.customer_id, c.customer_name,
       COUNT(DISTINCT f.transaction_id) AS distinct_transactions,
       SUM(f.net_sales) AS customer_net_spending
FROM fact_sales AS f
JOIN dim_customer AS c ON c.customer_key = f.customer_key
GROUP BY c.customer_key, c.customer_id, c.customer_name
HAVING COUNT(DISTINCT f.transaction_id) > 1
ORDER BY distinct_transactions DESC, customer_net_spending DESC, c.customer_id;

-- Query 23: Product rankings by revenue using all three ranking functions.
-- product_id supplies deterministic ordering for ROW_NUMBER; RANK and
-- DENSE_RANK preserve revenue ties as standard ranking semantics require.
WITH product_sales AS (
    SELECT p.product_id, p.product_name, p.category,
           SUM(f.net_sales) AS product_net_sales
    FROM fact_sales AS f
    JOIN dim_product AS p ON p.product_key = f.product_key
    GROUP BY p.product_id, p.product_name, p.category
)
SELECT product_id, product_name, category, product_net_sales,
       RANK() OVER (ORDER BY product_net_sales DESC) AS revenue_rank,
       DENSE_RANK() OVER (ORDER BY product_net_sales DESC) AS dense_revenue_rank,
       ROW_NUMBER() OVER (ORDER BY product_net_sales DESC, product_id) AS revenue_row_number
FROM product_sales
ORDER BY revenue_row_number;

-- Query 24: Monthly running cumulative realized revenue across the full timeline.
WITH monthly_sales AS (
    SELECT d.year_number, d.month_number,
           SUM(f.net_sales) AS monthly_net_sales
    FROM fact_sales AS f
    JOIN dim_date AS d ON d.date_key = f.date_key
    GROUP BY d.year_number, d.month_number
)
SELECT year_number, month_number, monthly_net_sales,
       SUM(monthly_net_sales) OVER (
           ORDER BY year_number, month_number
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS cumulative_net_sales
FROM monthly_sales
ORDER BY year_number, month_number;

-- Query 25: Top three products within each category by realized revenue.
-- ROW_NUMBER gives at most three rows per category with deterministic ties.
WITH product_sales AS (
    SELECT p.category, p.product_id, p.product_name,
           SUM(f.net_sales) AS product_net_sales,
           SUM(f.quantity) AS units_sold
    FROM fact_sales AS f
    JOIN dim_product AS p ON p.product_key = f.product_key
    GROUP BY p.category, p.product_id, p.product_name
), category_ranked_products AS (
    SELECT category, product_id, product_name, product_net_sales, units_sold,
           ROW_NUMBER() OVER (
               PARTITION BY category
               ORDER BY product_net_sales DESC, units_sold DESC, product_id
           ) AS category_revenue_position
    FROM product_sales
)
SELECT category, category_revenue_position, product_id, product_name,
       product_net_sales, units_sold
FROM category_ranked_products
WHERE category_revenue_position <= 3
ORDER BY category, category_revenue_position;

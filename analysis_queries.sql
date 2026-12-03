-- 1. Data Cleaning & Deduplication Check
WITH cleaned_orders AS (
    SELECT
        order_id,
        customer_id,
        COALESCE(NULLIF(TRIM(category), ''), 'Unknown') AS category,
        CAST(order_date AS DATE) AS order_date,
        CAST(delivery_date AS DATE) AS delivery_date,
        CAST(price AS DECIMAL(10, 2)) AS price,
        CAST(quantity AS INT) AS quantity,
        COALESCE(discount, 0.0) AS discount,
        COALESCE(is_returned, 0) AS is_returned,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_date) AS rn
    FROM raw_orders
    WHERE price > 0
      AND quantity > 0
      AND delivery_date >= order_date
)
SELECT *
FROM cleaned_orders
WHERE rn = 1;

-- 2. Category-wise Orders, Revenue, and Return Rate
SELECT
    COALESCE(category, 'Unknown') AS category,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(price * quantity * (1 - COALESCE(discount, 0))), 2) AS net_revenue,
    ROUND(AVG(price * quantity), 2) AS avg_order_value,
    ROUND(AVG(COALESCE(is_returned, 0)) * 100, 2) AS return_rate_pct
FROM orders
WHERE price > 0 AND quantity > 0
GROUP BY COALESCE(category, 'Unknown')
ORDER BY net_revenue DESC;

-- 3. Delivery Window vs. Return Rate
SELECT
    CASE
        WHEN DATEDIFF(day, order_date, delivery_date) <= 2 THEN '1-2 Days (Fast)'
        WHEN DATEDIFF(day, order_date, delivery_date) <= 4 THEN '3-4 Days (Normal)'
        ELSE '5+ Days (Delayed)'
    END AS delivery_window,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(AVG(COALESCE(is_returned, 0)) * 100, 2) AS return_rate_pct
FROM orders
WHERE order_date IS NOT NULL
  AND delivery_date IS NOT NULL
  AND delivery_date >= order_date
GROUP BY 1
ORDER BY total_orders DESC;

-- 4. Repeat vs. One-Time Customer Revenue Contribution
WITH customer_orders AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS order_count,
        SUM(price * quantity) AS customer_spend
    FROM orders
    WHERE price > 0 AND quantity > 0
    GROUP BY customer_id
)
SELECT
    CASE WHEN order_count > 1 THEN 'Repeat Buyer' ELSE 'New / Single Buyer' END AS buyer_type,
    COUNT(*) AS customers,
    ROUND(SUM(customer_spend), 2) AS total_revenue,
    ROUND(SUM(customer_spend) * 100.0 / SUM(SUM(customer_spend)) OVER (), 2) AS revenue_share_pct
FROM customer_orders
GROUP BY 1;

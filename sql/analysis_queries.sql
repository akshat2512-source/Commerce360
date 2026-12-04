-- ============================================================================
-- Commerce360 | Advanced SQL Analytics (SQLite 3 Compatible)
-- Dataset: UCI Online Retail II (Cleaned Valid Sales Transactions)
-- ============================================================================

-- Query 1: What is the total revenue generated, total unique orders, units sold, and average order value?
SELECT
    ROUND(SUM(Revenue), 2) AS total_revenue,
    COUNT(DISTINCT Invoice) AS total_orders,
    SUM(Quantity) AS total_units_sold,
    ROUND(SUM(Revenue) * 1.0 / COUNT(DISTINCT Invoice), 2) AS average_order_value
FROM transactions;

-- Query 2: Which 10 products generate the highest revenue?
SELECT
    StockCode,
    MAX(Description) AS product_description,
    ROUND(SUM(Revenue), 2) AS total_revenue,
    SUM(Quantity) AS total_units_sold,
    COUNT(DISTINCT Invoice) AS order_count
FROM transactions
GROUP BY StockCode
ORDER BY total_revenue DESC
LIMIT 10;

-- Query 3: Which countries contribute the most revenue (with order count and AOV)?
SELECT
    Country,
    ROUND(SUM(Revenue), 2) AS total_revenue,
    COUNT(DISTINCT Invoice) AS total_orders,
    SUM(Quantity) AS total_units_sold,
    ROUND(SUM(Revenue) * 1.0 / COUNT(DISTINCT Invoice), 2) AS average_order_value,
    ROUND(
        SUM(Revenue) * 100.0 / (SELECT SUM(Revenue) FROM transactions),
        2
    ) AS revenue_share_pct
FROM transactions
GROUP BY Country
ORDER BY total_revenue DESC
LIMIT 15;

-- Query 4: What is the monthly revenue trend (including order count and units sold)?
SELECT
    YearMonth,
    Year,
    Month,
    MonthName,
    ROUND(SUM(Revenue), 2) AS monthly_revenue,
    COUNT(DISTINCT Invoice) AS monthly_orders,
    SUM(Quantity) AS monthly_units_sold,
    ROUND(SUM(Revenue) * 1.0 / COUNT(DISTINCT Invoice), 2) AS monthly_aov
FROM transactions
GROUP BY YearMonth, Year, Month, MonthName
ORDER BY Year ASC, Month ASC;

-- Query 5: Who are the top 10 customers by total spending (excluding unidentified guests)?
SELECT
    CustomerID,
    MAX(Country) AS primary_country,
    COUNT(DISTINCT Invoice) AS total_orders,
    SUM(Quantity) AS total_units_sold,
    ROUND(SUM(Revenue), 2) AS total_spent,
    ROUND(SUM(Revenue) * 1.0 / COUNT(DISTINCT Invoice), 2) AS avg_order_value
FROM transactions
WHERE HasCustomerID = 1
  AND CustomerID IS NOT NULL
GROUP BY CustomerID
ORDER BY total_spent DESC
LIMIT 10;

-- Query 6: What percentage of identified customers are repeat customers (2+ unique invoices)?
WITH customer_orders AS (
    SELECT
        CustomerID,
        COUNT(DISTINCT Invoice) AS order_count
    FROM transactions
    WHERE HasCustomerID = 1
      AND CustomerID IS NOT NULL
    GROUP BY CustomerID
)
SELECT
    COUNT(*) AS total_identified_customers,
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    SUM(CASE WHEN order_count = 1 THEN 1 ELSE 0 END) AS one_time_customers,
    ROUND(
        SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
        2
    ) AS repeat_customer_pct
FROM customer_orders;

-- Query 7: Which products contribute the most to total revenue (individual share and cumulative Pareto %)?
WITH product_revenue AS (
    SELECT
        StockCode,
        MAX(Description) AS product_description,
        ROUND(SUM(Revenue), 2) AS product_revenue
    FROM transactions
    GROUP BY StockCode
),
total_rev AS (
    SELECT SUM(product_revenue) AS grand_total FROM product_revenue
)
SELECT
    p.StockCode,
    p.product_description,
    p.product_revenue,
    ROUND(p.product_revenue * 100.0 / t.grand_total, 2) AS revenue_share_pct,
    ROUND(
        SUM(p.product_revenue) OVER (
            ORDER BY p.product_revenue DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) * 100.0 / t.grand_total,
        2
    ) AS cumulative_revenue_pct
FROM product_revenue p
CROSS JOIN total_rev t
ORDER BY p.product_revenue DESC
LIMIT 15;

-- Query 8: Rank top 3 products within each major country (top 5 countries by revenue) using DENSE_RANK().
WITH top_countries AS (
    SELECT Country
    FROM transactions
    GROUP BY Country
    ORDER BY SUM(Revenue) DESC
    LIMIT 5
),
country_product_sales AS (
    SELECT
        t.Country,
        t.StockCode,
        MAX(t.Description) AS product_description,
        ROUND(SUM(t.Revenue), 2) AS product_revenue,
        SUM(t.Quantity) AS units_sold
    FROM transactions t
    INNER JOIN top_countries tc ON t.Country = tc.Country
    GROUP BY t.Country, t.StockCode
),
ranked_products AS (
    SELECT
        Country,
        StockCode,
        product_description,
        product_revenue,
        units_sold,
        DENSE_RANK() OVER (
            PARTITION BY Country
            ORDER BY product_revenue DESC
        ) AS country_rank
    FROM country_product_sales
)
SELECT
    Country,
    country_rank,
    StockCode,
    product_description,
    product_revenue,
    units_sold
FROM ranked_products
WHERE country_rank <= 3
ORDER BY Country ASC, country_rank ASC;

-- Query 9: Calculate month-over-month revenue growth percentage using LAG().
WITH monthly_sales AS (
    SELECT
        YearMonth,
        Year,
        Month,
        ROUND(SUM(Revenue), 2) AS monthly_revenue,
        COUNT(DISTINCT Invoice) AS monthly_orders
    FROM transactions
    GROUP BY YearMonth, Year, Month
)
SELECT
    YearMonth,
    monthly_revenue,
    monthly_orders,
    LAG(monthly_revenue) OVER (ORDER BY Year, Month) AS prev_month_revenue,
    ROUND(
        (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY Year, Month)) * 100.0
        / NULLIF(LAG(monthly_revenue) OVER (ORDER BY Year, Month), 0),
        2
    ) AS mom_growth_pct
FROM monthly_sales
ORDER BY Year ASC, Month ASC;

-- Query 10: Identify customers whose total spending is above the customer average (top 20 shown).
WITH customer_spend AS (
    SELECT
        CustomerID,
        MAX(Country) AS primary_country,
        COUNT(DISTINCT Invoice) AS order_count,
        ROUND(SUM(Revenue), 2) AS total_spent
    FROM transactions
    WHERE HasCustomerID = 1
      AND CustomerID IS NOT NULL
    GROUP BY CustomerID
),
avg_spend AS (
    SELECT AVG(total_spent) AS avg_customer_spend FROM customer_spend
)
SELECT
    c.CustomerID,
    c.primary_country,
    c.order_count,
    c.total_spent,
    ROUND(a.avg_customer_spend, 2) AS avg_customer_spend,
    ROUND(c.total_spent - a.avg_customer_spend, 2) AS amount_above_avg
FROM customer_spend c
CROSS JOIN avg_spend a
WHERE c.total_spent > a.avg_customer_spend
ORDER BY c.total_spent DESC
LIMIT 20;

-- Query 11: International market Average Order Value (excluding United Kingdom, min 20 orders).
SELECT
    Country,
    COUNT(DISTINCT Invoice) AS total_orders,
    COUNT(DISTINCT CustomerID) AS unique_customers,
    ROUND(SUM(Revenue), 2) AS total_revenue,
    ROUND(SUM(Revenue) * 1.0 / COUNT(DISTINCT Invoice), 2) AS average_order_value
FROM transactions
WHERE Country <> 'United Kingdom'
GROUP BY Country
HAVING COUNT(DISTINCT Invoice) >= 20
ORDER BY average_order_value DESC;

-- Query 12: Cancelled orders summary by top 10 countries.
SELECT
    Country,
    COUNT(DISTINCT Invoice) AS cancelled_invoices,
    COUNT(*) AS cancelled_line_items,
    ROUND(SUM(ABS(Revenue)), 2) AS gross_cancelled_value
FROM cancelled_transactions
GROUP BY Country
ORDER BY cancelled_invoices DESC
LIMIT 10;

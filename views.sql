-- Analytical views: WideWorldImportersDW
-- Run against WideWorldImportersDW database

USE WideWorldImportersDW;

-- ============================================================
-- 1. FLAT VIEWS — facts joined with all dimensions
-- ============================================================

CREATE VIEW v_sales AS
SELECT
    -- Date
    d.full_date,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    d.week,
    d.day_name,
    d.is_weekend,
    d.is_holiday,

    -- Customer
    c.customer_name,
    c.customer_category,
    c.buying_group,

    -- Salesperson
    sp.full_name         AS salesperson_name,

    -- Geography
    g.city,
    g.state_province,
    g.country,
    g.sales_territory,
    g.region,

    -- Product
    p.product_name,
    p.stock_group,
    p.color,
    p.package_type,

    -- Delivery
    dm.delivery_method_name,

    -- Measures
    fs.quantity,
    fs.unit_price,
    fs.unit_cost,
    fs.quantity * fs.unit_price                AS total_revenue,
    fs.quantity * fs.unit_cost                 AS total_cost,
    fs.quantity * (fs.unit_price - fs.unit_cost) AS gross_margin,
    CASE
        WHEN fs.unit_price = 0 THEN 0
        ELSE ROUND((fs.unit_price - fs.unit_cost) / fs.unit_price * 100, 2)
    END                                         AS margin_pct

FROM fact_sales fs
JOIN dim_date            d  ON fs.date_key            = d.date_key
JOIN dim_customer        c  ON fs.customer_key         = c.customer_key
JOIN dim_salesperson     sp ON fs.salesperson_key      = sp.salesperson_key
JOIN dim_geography       g  ON fs.geography_key        = g.geography_key
JOIN dim_product         p  ON fs.product_key          = p.product_key
JOIN dim_delivery_method dm ON fs.delivery_method_key  = dm.delivery_method_key;


CREATE VIEW v_purchases AS
SELECT
    -- Date
    d.full_date,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    d.week,
    d.day_name,

    -- Supplier
    s.supplier_name,
    s.supplier_category,

    -- Product
    p.product_name,
    p.stock_group,

    -- Geography
    g.city,
    g.state_province,
    g.country,
    g.region,

    -- Measures
    fp.quantity,
    fp.unit_price,
    fp.quantity * fp.unit_price AS total_cost

FROM fact_purchases fp
JOIN dim_date      d ON fp.date_key     = d.date_key
JOIN dim_supplier  s ON fp.supplier_key = s.supplier_key
JOIN dim_product   p ON fp.product_key  = p.product_key
JOIN dim_geography g ON fp.geography_key = g.geography_key;


-- ============================================================
-- 2. SALES VIEWS
-- ============================================================

-- Revenue by month and year
CREATE VIEW v_revenue_by_month AS
SELECT
    d.year,
    d.month,
    d.month_name,
    CAST(d.year AS VARCHAR) + '-' + RIGHT('0' + CAST(d.month AS VARCHAR), 2) AS year_month,
    SUM(fs.quantity * fs.unit_price)                    AS total_revenue,
    SUM(fs.quantity * fs.unit_cost)                     AS total_cost,
    SUM(fs.quantity * (fs.unit_price - fs.unit_cost))   AS total_margin,
    SUM(fs.quantity)                                    AS total_quantity
FROM fact_sales fs
JOIN dim_date d ON fs.date_key = d.date_key
GROUP BY d.year, d.month, d.month_name;


-- Top customers by revenue and margin
CREATE VIEW v_top_customers AS
SELECT
    c.customer_name,
    c.customer_category,
    c.buying_group,
    SUM(fs.quantity * fs.unit_price)                    AS total_revenue,
    SUM(fs.quantity * fs.unit_cost)                     AS total_cost,
    SUM(fs.quantity * (fs.unit_price - fs.unit_cost))   AS total_margin,
    SUM(fs.quantity)                                    AS total_quantity,
    COUNT(DISTINCT fs.date_key)                         AS order_days
FROM fact_sales fs
JOIN dim_customer c ON fs.customer_key = c.customer_key
GROUP BY c.customer_name, c.customer_category, c.buying_group;


-- Top products by quantity and revenue
CREATE VIEW v_top_products AS
SELECT
    p.product_name,
    p.stock_group,
    p.color,
    SUM(fs.quantity)                                    AS total_quantity,
    SUM(fs.quantity * fs.unit_price)                    AS total_revenue,
    SUM(fs.quantity * (fs.unit_price - fs.unit_cost))   AS total_margin,
    CASE
        WHEN SUM(fs.quantity * fs.unit_price) = 0 THEN 0
        ELSE ROUND(
            SUM(fs.quantity * (fs.unit_price - fs.unit_cost))
            / SUM(fs.quantity * fs.unit_price) * 100, 2)
    END                                                 AS margin_pct
FROM fact_sales fs
JOIN dim_product p ON fs.product_key = p.product_key
GROUP BY p.product_name, p.stock_group, p.color;


-- Sales by region and country
CREATE VIEW v_sales_by_region AS
SELECT
    g.country,
    g.state_province,
    g.city,
    g.sales_territory,
    g.region,
    SUM(fs.quantity * fs.unit_price)                    AS total_revenue,
    SUM(fs.quantity)                                    AS total_quantity,
    SUM(fs.quantity * (fs.unit_price - fs.unit_cost))   AS total_margin
FROM fact_sales fs
JOIN dim_geography g ON fs.geography_key = g.geography_key
GROUP BY g.country, g.state_province, g.city, g.sales_territory, g.region;


-- Salesperson performance
CREATE VIEW v_salesperson_performance AS
SELECT
    sp.full_name         AS salesperson_name,
    sp.preferred_name,
    SUM(fs.quantity * fs.unit_price)                    AS total_revenue,
    SUM(fs.quantity * (fs.unit_price - fs.unit_cost))   AS total_margin,
    SUM(fs.quantity)                                    AS total_quantity,
    COUNT(DISTINCT fs.customer_key)                     AS unique_customers
FROM fact_sales fs
JOIN dim_salesperson sp ON fs.salesperson_key = sp.salesperson_key
GROUP BY sp.full_name, sp.preferred_name;


-- Delivery method statistics
CREATE VIEW v_delivery_method_stats AS
SELECT
    dm.delivery_method_name,
    COUNT(*)                        AS total_orders,
    SUM(fs.quantity)                AS total_quantity,
    SUM(fs.quantity * fs.unit_price) AS total_revenue
FROM fact_sales fs
JOIN dim_delivery_method dm ON fs.delivery_method_key = dm.delivery_method_key
GROUP BY dm.delivery_method_name;


-- ============================================================
-- 3. PURCHASING VIEWS
-- ============================================================

-- Spend by month
CREATE VIEW v_purchases_by_month AS
SELECT
    d.year,
    d.month,
    d.month_name,
    CAST(d.year AS VARCHAR) + '-' + RIGHT('0' + CAST(d.month AS VARCHAR), 2) AS year_month,
    SUM(fp.quantity * fp.unit_price)    AS total_spend,
    SUM(fp.quantity)                    AS total_quantity
FROM fact_purchases fp
JOIN dim_date d ON fp.date_key = d.date_key
GROUP BY d.year, d.month, d.month_name;


-- Top suppliers by spend
CREATE VIEW v_top_suppliers AS
SELECT
    s.supplier_name,
    s.supplier_category,
    SUM(fp.quantity * fp.unit_price)    AS total_spend,
    SUM(fp.quantity)                    AS total_quantity,
    COUNT(DISTINCT fp.date_key)         AS order_days
FROM fact_purchases fp
JOIN dim_supplier s ON fp.supplier_key = s.supplier_key
GROUP BY s.supplier_name, s.supplier_category;


-- Most purchased products
CREATE VIEW v_top_purchased_products AS
SELECT
    p.product_name,
    p.stock_group,
    SUM(fp.quantity)                    AS total_quantity,
    SUM(fp.quantity * fp.unit_price)    AS total_spend
FROM fact_purchases fp
JOIN dim_product p ON fp.product_key = p.product_key
GROUP BY p.product_name, p.stock_group;


-- ============================================================
-- 4. MARGIN VIEWS
-- ============================================================

-- Gross margin by product
CREATE VIEW v_margin_by_product AS
SELECT
    p.product_name,
    p.stock_group,
    AVG(fs.unit_price)                                  AS avg_sell_price,
    AVG(fs.unit_cost)                                   AS avg_cost_price,
    SUM(fs.quantity * (fs.unit_price - fs.unit_cost))   AS total_margin,
    CASE
        WHEN SUM(fs.quantity * fs.unit_price) = 0 THEN 0
        ELSE ROUND(
            SUM(fs.quantity * (fs.unit_price - fs.unit_cost))
            / SUM(fs.quantity * fs.unit_price) * 100, 2)
    END                                                 AS margin_pct
FROM fact_sales fs
JOIN dim_product p ON fs.product_key = p.product_key
GROUP BY p.product_name, p.stock_group;


-- Margin over time
CREATE VIEW v_margin_over_time AS
SELECT
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    SUM(fs.quantity * fs.unit_price)                    AS total_revenue,
    SUM(fs.quantity * fs.unit_cost)                     AS total_cost,
    SUM(fs.quantity * (fs.unit_price - fs.unit_cost))   AS total_margin,
    CASE
        WHEN SUM(fs.quantity * fs.unit_price) = 0 THEN 0
        ELSE ROUND(
            SUM(fs.quantity * (fs.unit_price - fs.unit_cost))
            / SUM(fs.quantity * fs.unit_price) * 100, 2)
    END                                                 AS margin_pct
FROM fact_sales fs
JOIN dim_date d ON fs.date_key = d.date_key
GROUP BY d.year, d.quarter, d.month, d.month_name;


-- Most profitable customers
CREATE VIEW v_most_profitable_customers AS
SELECT
    c.customer_name,
    c.customer_category,
    c.buying_group,
    SUM(fs.quantity * fs.unit_price)                    AS total_revenue,
    SUM(fs.quantity * (fs.unit_price - fs.unit_cost))   AS total_margin,
    CASE
        WHEN SUM(fs.quantity * fs.unit_price) = 0 THEN 0
        ELSE ROUND(
            SUM(fs.quantity * (fs.unit_price - fs.unit_cost))
            / SUM(fs.quantity * fs.unit_price) * 100, 2)
    END                                                 AS margin_pct
FROM fact_sales fs
JOIN dim_customer c ON fs.customer_key = c.customer_key
GROUP BY c.customer_name, c.customer_category, c.buying_group;

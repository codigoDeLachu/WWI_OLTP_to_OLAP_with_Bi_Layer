-- Indexes: WideWorldImportersDW
-- Run after data load, before creating views
-- Run against WideWorldImportersDW database

USE WideWorldImportersDW;


-- ============================================================
-- FACT_SALES — foreign key indexes
-- ============================================================

CREATE INDEX idx_fact_sales_date
    ON fact_sales(date_key);

CREATE INDEX idx_fact_sales_customer
    ON fact_sales(customer_key);

CREATE INDEX idx_fact_sales_product
    ON fact_sales(product_key);

CREATE INDEX idx_fact_sales_salesperson
    ON fact_sales(salesperson_key);

CREATE INDEX idx_fact_sales_geography
    ON fact_sales(geography_key);

CREATE INDEX idx_fact_sales_delivery_method
    ON fact_sales(delivery_method_key);


-- ============================================================
-- FACT_PURCHASES — foreign key indexes
-- ============================================================

CREATE INDEX idx_fact_purchases_date
    ON fact_purchases(date_key);

CREATE INDEX idx_fact_purchases_supplier
    ON fact_purchases(supplier_key);

CREATE INDEX idx_fact_purchases_product
    ON fact_purchases(product_key);

CREATE INDEX idx_fact_purchases_geography
    ON fact_purchases(geography_key);


-- ============================================================
-- SCD TYPE 2 DIMENSIONS — composite index on is_current
-- Speeds up ETL lookup maps and WHERE is_current = 1 queries
-- ============================================================

CREATE INDEX idx_dim_customer_current
    ON dim_customer(customer_id, is_current);

CREATE INDEX idx_dim_product_current
    ON dim_product(product_id, is_current);


-- ============================================================
-- DIM_DATE — indexes on commonly filtered columns
-- ============================================================

CREATE INDEX idx_dim_date_year_month
    ON dim_date(year, month);

CREATE INDEX idx_dim_date_full_date
    ON dim_date(full_date);

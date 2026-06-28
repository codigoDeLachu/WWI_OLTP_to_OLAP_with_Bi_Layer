-- DDL: WideWorldImportersDW
-- Order: dimensions first, then fact tables
-- Includes source_id columns required by the ETL pipeline
-- Run against WideWorldImportersDW database

-- ============================================================
-- DIMENSIONS
-- ============================================================

CREATE TABLE dim_date (
    date_key        INT          NOT NULL PRIMARY KEY,
    full_date       DATE         NOT NULL UNIQUE,
    year            INT          NOT NULL,
    quarter         INT          NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month           INT          NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name      VARCHAR(9)   NOT NULL,
    week            INT          NOT NULL CHECK (week BETWEEN 1 AND 53),
    day             INT          NOT NULL CHECK (day BETWEEN 1 AND 31),
    day_of_week     INT          NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    day_name        VARCHAR(9)   NOT NULL,
    is_weekend      BIT          NOT NULL DEFAULT 0,
    is_holiday      BIT          NOT NULL DEFAULT 0
);

-- SCD Type 2
CREATE TABLE dim_customer (
    customer_key        INT             NOT NULL IDENTITY(1,1) PRIMARY KEY,
    customer_id         INT             NOT NULL,
    customer_name       NVARCHAR(100)   NOT NULL,
    customer_category   NVARCHAR(50)    NULL,
    buying_group        NVARCHAR(50)    NULL,
    credit_limit        DECIMAL(18,2)   NULL CHECK (credit_limit >= 0),
    account_opened_date DATE            NULL,
    is_active           BIT             NOT NULL DEFAULT 1,
    effective_date      DATE            NOT NULL,
    expiry_date         DATE            NOT NULL DEFAULT '9999-12-31',
    is_current          BIT             NOT NULL DEFAULT 1,
    CONSTRAINT chk_customer_dates    CHECK (expiry_date >= effective_date),
    CONSTRAINT chk_customer_current  CHECK (is_current IN (0, 1))
);

-- Natural key index for ETL lookup maps
CREATE INDEX idx_customer_natural_key ON dim_customer(customer_id);

-- Filtered unique index: only one current record per customer
CREATE UNIQUE INDEX uix_customer_current
    ON dim_customer(customer_id)
    WHERE is_current = 1;

CREATE TABLE dim_supplier (
    supplier_key        INT             NOT NULL IDENTITY(1,1) PRIMARY KEY,
    supplier_id         INT             NULL UNIQUE,
    supplier_name       NVARCHAR(100)   NOT NULL,
    supplier_category   NVARCHAR(50)    NULL,
    payment_days        INT             NULL CHECK (payment_days >= 0),
    is_active           BIT             NOT NULL DEFAULT 1
);

-- SCD Type 2
CREATE TABLE dim_product (
    product_key                 INT             NOT NULL IDENTITY(1,1) PRIMARY KEY,
    product_id                  INT             NOT NULL,
    product_name                NVARCHAR(100)   NOT NULL,
    stock_group                 NVARCHAR(50)    NULL,
    color                       NVARCHAR(20)    NULL,
    package_type                NVARCHAR(50)    NULL,
    unit_price                  DECIMAL(18,2)   NULL CHECK (unit_price >= 0),
    recommended_retail_price    DECIMAL(18,2)   NULL CHECK (recommended_retail_price >= 0),
    is_active                   BIT             NOT NULL DEFAULT 1,
    effective_date              DATE            NOT NULL,
    expiry_date                 DATE            NOT NULL DEFAULT '9999-12-31',
    is_current                  BIT             NOT NULL DEFAULT 1,
    CONSTRAINT chk_product_dates    CHECK (expiry_date >= effective_date),
    CONSTRAINT chk_product_current  CHECK (is_current IN (0, 1))
);

-- Natural key index for ETL lookup maps
CREATE INDEX idx_product_natural_key ON dim_product(product_id);

-- Filtered unique index: only one current record per product
CREATE UNIQUE INDEX uix_product_current
    ON dim_product(product_id)
    WHERE is_current = 1;

CREATE TABLE dim_salesperson (
    salesperson_key INT             NOT NULL IDENTITY(1,1) PRIMARY KEY,
    person_id       INT             NULL UNIQUE,
    full_name       NVARCHAR(50)    NOT NULL,
    preferred_name  NVARCHAR(50)    NULL,
    is_active       BIT             NOT NULL DEFAULT 1
);

CREATE TABLE dim_geography (
    geography_key   INT             NOT NULL IDENTITY(1,1) PRIMARY KEY,
    city_id         INT             NULL UNIQUE,
    city            NVARCHAR(50)    NULL,
    state_province  NVARCHAR(50)    NULL,
    country         NVARCHAR(60)    NULL,
    sales_territory NVARCHAR(50)    NULL,
    region          NVARCHAR(30)    NULL,
    subregion       NVARCHAR(30)    NULL
);

CREATE TABLE dim_delivery_method (
    delivery_method_key     INT             NOT NULL IDENTITY(1,1) PRIMARY KEY,
    delivery_method_id      INT             NULL UNIQUE,
    delivery_method_name    NVARCHAR(50)    NOT NULL UNIQUE
);

-- ============================================================
-- FACT TABLES
-- ============================================================

CREATE TABLE fact_sales (
    sales_id                INT             NOT NULL IDENTITY(1,1) PRIMARY KEY,
    date_key                INT             NOT NULL REFERENCES dim_date(date_key),
    customer_key            INT             NOT NULL REFERENCES dim_customer(customer_key),
    product_key             INT             NOT NULL REFERENCES dim_product(product_key),
    salesperson_key         INT             NOT NULL REFERENCES dim_salesperson(salesperson_key),
    geography_key           INT             NOT NULL REFERENCES dim_geography(geography_key),
    delivery_method_key     INT             NOT NULL REFERENCES dim_delivery_method(delivery_method_key),
    quantity                INT             NOT NULL,
    unit_price              DECIMAL(18,2)   NOT NULL,
    unit_cost               DECIMAL(18,2)   NOT NULL,
    CONSTRAINT chk_sales_quantity    CHECK (quantity > 0),
    CONSTRAINT chk_sales_unit_price  CHECK (unit_price > 0),
    CONSTRAINT chk_sales_unit_cost   CHECK (unit_cost > 0)
);

CREATE TABLE fact_purchases (
    purchase_id     INT             NOT NULL IDENTITY(1,1) PRIMARY KEY,
    date_key        INT             NOT NULL REFERENCES dim_date(date_key),
    supplier_key    INT             NOT NULL REFERENCES dim_supplier(supplier_key),
    product_key     INT             NOT NULL REFERENCES dim_product(product_key),
    geography_key   INT             NOT NULL REFERENCES dim_geography(geography_key),
    quantity        INT             NOT NULL,
    unit_price      DECIMAL(18,2)   NOT NULL,
    CONSTRAINT chk_purchases_quantity    CHECK (quantity > 0),
    CONSTRAINT chk_purchases_unit_price  CHECK (unit_price > 0)
);

# WideWorldImporters — OLTP to OLAP with BI Layer

End-to-end data warehousing project built on the WideWorldImporters dataset.
Migrates transactional data from Azure SQL (OLTP) into a star schema data warehouse (OLAP),
with a Power BI dashboard as the BI layer.

## Architecture

```
Azure SQL (WideWorldImporters OLTP)  →  Python ETL  →  Azure SQL (WideWorldImportersDW)  →  Power BI
```

## Tech Stack

- **Azure SQL Database** — OLTP source and Data Warehouse- **Python / pandas / SQLAlchemy / pymssql** — ETL pipeline (no ODBC driver required)
- **Microsoft Fabric / Power BI** — BI layer (5 report pages)

## Data Model

```
fact_sales (228 265 rows)
├── dim_date
├── dim_customer        (SCD Type 2)
├── dim_product         (SCD Type 2)
├── dim_salesperson
├── dim_geography
└── dim_delivery_method

fact_purchases (8 367 rows)
├── dim_date
├── dim_supplier
├── dim_product         (SCD Type 2)
└── dim_geography
```

## Key Design Decisions

- SCD Type 2 on `dim_customer` and `dim_product` — tracks changes in prices, categories, credit limits
- Filtered unique index (`WHERE is_current = 1`) enforces a single active record per natural key at the database level
- `unit_cost` in `fact_sales` derived from AVG purchase history per product; falls back to 60% of unit_price when no history exists
- `fact_purchases` converts outer units to individual units: `quantity = OrderedOuters × QuantityPerOuter`
- Surrogate keys with `IDENTITY(1,1)` + in-memory lookup maps for FK resolution during fact loading

## Project Structure

```
├── ddl_create_tables.sql   — schema: all tables, constraints, filtered unique indexes
├── indexes.sql             — FK indexes on fact tables, composite SCD indexes
├── views.sql               — 13 analytical views
├── etl/
│   ├── etl.py              — orchestrator: dims → lookup maps → facts
│   ├── connections.py      — SQLAlchemy engine (reads credentials from .env)
│   ├── dim_tables/         — 7 dimension loaders (incl. SCD Type 2 logic)
│   └── fact_tables/        — fact_sales and fact_purchases loaders
└── WWI_Bi_Layer.pbix       — Power BI dashboard (5 pages)
```

## ETL Pipeline

Order of execution:

1. Load `dim_date` (generated programmatically for 2013–2016)
2. Load remaining dimensions: `dim_delivery_method`, `dim_geography`, `dim_salesperson`, `dim_supplier`
3. Load SCD Type 2 dimensions: `dim_customer`, `dim_product`
4. Build natural key → surrogate key lookup maps
5. Load `fact_sales` and `fact_purchases`

## How to Run

### Prerequisites

```
pip install pandas sqlalchemy pymssql python-dotenv
```

### Setup

```bash
# Configure credentials
cp etl/.env.example etl/.env
# Fill in your Azure SQL credentials in etl/.env

# Create DW schema
# Run ddl_create_tables.sql against WideWorldImportersDW
# Run indexes.sql
# Run views.sql

# Run ETL
cd etl
python etl.py
```

import pandas as pd
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from connections import source_engine, target_engine


def extract():
    query = """
        SELECT
            o.OrderDate,
            o.CustomerID,
            o.SalespersonPersonID,
            c.DeliveryCityID,
            i.DeliveryMethodID,
            ol.StockItemID,
            ol.Quantity,
            ol.UnitPrice,
            COALESCE(pc.avg_cost, ol.UnitPrice * 0.6) AS unit_cost
        FROM Sales.Orders o
        JOIN Sales.OrderLines ol
            ON o.OrderID = ol.OrderID
        JOIN Sales.Customers c
            ON o.CustomerID = c.CustomerID
        JOIN (
            SELECT DISTINCT OrderID, DeliveryMethodID
            FROM Sales.Invoices
        ) i ON o.OrderID = i.OrderID
        LEFT JOIN (
            SELECT pol.StockItemID,
                   AVG(pol.ExpectedUnitPricePerOuter / NULLIF(si.QuantityPerOuter, 0)) AS avg_cost
            FROM Purchasing.PurchaseOrderLines pol
            JOIN Warehouse.StockItems si ON pol.StockItemID = si.StockItemID
            GROUP BY pol.StockItemID
        ) pc ON ol.StockItemID = pc.StockItemID
    """
    df = pd.read_sql(query, source_engine)
    return df


def transform(df, lookup_maps):
    #1 Parse order date
    df['OrderDate'] = pd.to_datetime(df['OrderDate'])

    #2 Build date_key as YYYYMMDD integer
    df['date_key'] = (df['OrderDate'].dt.year * 10000
                      + df['OrderDate'].dt.month * 100
                      + df['OrderDate'].dt.day)

    #3 Map natural keys to surrogate keys
    df['customer_key']        = df['CustomerID'].map(lookup_maps['customer'])
    df['product_key']         = df['StockItemID'].map(lookup_maps['product'])
    df['salesperson_key']     = df['SalespersonPersonID'].map(lookup_maps['salesperson'])
    df['geography_key']       = df['DeliveryCityID'].map(lookup_maps['geography'])
    df['delivery_method_key'] = df['DeliveryMethodID'].map(lookup_maps['delivery_method'])

    df = df.rename(columns={
        'Quantity':  'quantity',
        'UnitPrice': 'unit_price'
    })

    df = df[['date_key', 'customer_key', 'product_key', 'salesperson_key',
             'geography_key', 'delivery_method_key', 'quantity', 'unit_price', 'unit_cost']]
    return df


def load(df):
    df.to_sql('fact_sales', target_engine, if_exists='append', index=False)
    print(f"fact_sales: loaded {len(df)} rows")

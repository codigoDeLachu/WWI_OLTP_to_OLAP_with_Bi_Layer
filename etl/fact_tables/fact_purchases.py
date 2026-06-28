import pandas as pd
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from connections import source_engine, target_engine


def extract():
    query = """
        SELECT
            po.OrderDate,
            po.SupplierID,
            s.DeliveryCityID,
            pol.StockItemID,
            pol.OrderedOuters * si.QuantityPerOuter                              AS quantity,
            pol.ExpectedUnitPricePerOuter / NULLIF(si.QuantityPerOuter, 0)        AS unit_price
        FROM Purchasing.PurchaseOrders po
        JOIN Purchasing.PurchaseOrderLines pol
            ON po.PurchaseOrderID = pol.PurchaseOrderID
        JOIN Purchasing.Suppliers s
            ON po.SupplierID = s.SupplierID
        JOIN Warehouse.StockItems si
            ON pol.StockItemID = si.StockItemID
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
    df['supplier_key']  = df['SupplierID'].map(lookup_maps['supplier'])
    df['product_key']   = df['StockItemID'].map(lookup_maps['product'])
    df['geography_key'] = df['DeliveryCityID'].map(lookup_maps['geography'])

    df = df[['date_key', 'supplier_key', 'product_key',
             'geography_key', 'quantity', 'unit_price']]
    return df


def load(df):
    df.to_sql('fact_purchases', target_engine, if_exists='append', index=False)
    print(f"fact_purchases: loaded {len(df)} rows")

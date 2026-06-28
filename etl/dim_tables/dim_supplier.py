import pandas as pd
from datetime import datetime
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from connections import source_engine, target_engine


def extract():
    query = """
        SELECT
            s.SupplierID,
            s.SupplierName,
            sc.SupplierCategoryName,
            s.PaymentDays,
            s.ValidTo
        FROM Purchasing.Suppliers s
        JOIN Purchasing.SupplierCategories sc
            ON s.SupplierCategoryID = sc.SupplierCategoryID
    """
    df = pd.read_sql(query, source_engine)
    return df


def transform(df):
    df['is_active'] = (df['ValidTo'] > datetime.now()).astype(int)

    df = df.rename(columns={
        'SupplierID':           'supplier_id',
        'SupplierName':         'supplier_name',
        'SupplierCategoryName': 'supplier_category',
        'PaymentDays':          'payment_days'
    })

    df = df.drop(columns=['ValidTo'])
    return df


def load(df):
    df.to_sql('dim_supplier', target_engine, if_exists='append', index=False)
    print(f"dim_supplier: loaded {len(df)} rows")

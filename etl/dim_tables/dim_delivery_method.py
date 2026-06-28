import pandas as pd
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from connections import source_engine, target_engine


def extract():
    query = """
        SELECT DeliveryMethodID, DeliveryMethodName
        FROM Application.DeliveryMethods
    """
    df = pd.read_sql(query, source_engine)
    return df


def transform(df):
    df = df.rename(columns={
        'DeliveryMethodID':   'delivery_method_id',
        'DeliveryMethodName': 'delivery_method_name'
    })
    return df


def load(df):
    df.to_sql('dim_delivery_method', target_engine, if_exists='append', index=False)
    print(f"dim_delivery_method: loaded {len(df)} rows")

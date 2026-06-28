import pandas as pd
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from connections import source_engine, target_engine


def extract():
    query = """
        SELECT
            c.CityID,
            c.CityName,
            sp.StateProvinceName,
            sp.SalesTerritory,
            co.CountryName,
            co.Region,
            co.Subregion
        FROM Application.Cities c
        JOIN Application.StateProvinces sp ON c.StateProvinceID = sp.StateProvinceID
        JOIN Application.Countries co ON sp.CountryID = co.CountryID
    """
    df = pd.read_sql(query, source_engine)
    return df


def transform(df):
    df = df.rename(columns={
        'CityID':             'city_id',
        'CityName':           'city',
        'StateProvinceName':  'state_province',
        'SalesTerritory':     'sales_territory',
        'CountryName':        'country',
        'Region':             'region',
        'Subregion':          'subregion'
    })
    return df


def load(df):
    df.to_sql('dim_geography', target_engine, if_exists='append', index=False)
    print(f"dim_geography: loaded {len(df)} rows")

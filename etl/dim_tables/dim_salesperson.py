import pandas as pd
from datetime import datetime
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from connections import source_engine, target_engine


def extract():
    query = """
        SELECT PersonID, FullName, PreferredName, ValidTo
        FROM Application.People
        WHERE IsSalesperson = 1
    """
    df = pd.read_sql(query, source_engine)
    return df


def transform(df):
    df['is_active'] = (df['ValidTo'] > datetime.now()).astype(int)

    df = df.rename(columns={
        'PersonID':      'person_id',
        'FullName':      'full_name',
        'PreferredName': 'preferred_name'
    })

    df = df.drop(columns=['ValidTo'])
    return df


def load(df):
    df.to_sql('dim_salesperson', target_engine, if_exists='append', index=False)
    print(f"dim_salesperson: loaded {len(df)} rows")

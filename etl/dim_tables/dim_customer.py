import pandas as pd
from datetime import date, timedelta, datetime
from sqlalchemy import text
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from connections import source_engine, target_engine


def extract():
    query = """
        SELECT
            c.CustomerID,
            c.CustomerName,
            cc.CustomerCategoryName,
            bg.BuyingGroupName,
            c.CreditLimit,
            c.AccountOpenedDate,
            c.ValidTo
        FROM Sales.Customers c
        JOIN Sales.CustomerCategories cc
            ON c.CustomerCategoryID = cc.CustomerCategoryID
        LEFT JOIN Sales.BuyingGroups bg
            ON c.BuyingGroupID = bg.BuyingGroupID
    """
    df = pd.read_sql(query, source_engine)
    return df


def transform(df):
    df['is_active'] = (df['ValidTo'] > datetime.now()).astype(int)

    df = df.rename(columns={
        'CustomerID':           'customer_id',
        'CustomerName':         'customer_name',
        'CustomerCategoryName': 'customer_category',
        'BuyingGroupName':      'buying_group',
        'CreditLimit':          'credit_limit',
        'AccountOpenedDate':    'account_opened_date'
    })

    df = df.drop(columns=['ValidTo'])
    return df


def load(df_new):
    today        = date.today()
    yesterday    = today - timedelta(days=1)
    far_future   = date(9999, 12, 31)

    #1 SCD Type 2 tracked columns
    tracked = ['credit_limit', 'customer_category', 'buying_group']

    #2 Fetch current records from DW
    df_existing = pd.read_sql(
        "SELECT customer_key, customer_id, credit_limit, customer_category, buying_group "
        "FROM dim_customer WHERE is_current = 1",
        target_engine
    )

    df_new['effective_date'] = today
    df_new['expiry_date']    = far_future
    df_new['is_current']     = 1

    #3 Initial load
    if df_existing.empty:
        df_new.to_sql('dim_customer', target_engine, if_exists='append', index=False)
        print(f"dim_customer: loaded {len(df_new)} rows (initial load)")
        return

    #4 Incremental load — find new and changed customers
    existing_ids = set(df_existing['customer_id'])

    new_customers = df_new[~df_new['customer_id'].isin(existing_ids)].copy()

    df_check = df_new[df_new['customer_id'].isin(existing_ids)].copy()
    merged = df_check.merge(
        df_existing[['customer_id'] + tracked],
        on='customer_id',
        suffixes=('_new', '_cur')
    )

    changed_ids = []
    for col in tracked:
        changed_ids += merged[
            merged[f'{col}_new'].fillna('').astype(str) !=
            merged[f'{col}_cur'].fillna('').astype(str)
        ]['customer_id'].tolist()
    changed_ids = list(set(changed_ids))

    #5 Expire old versions of changed records
    if changed_ids:
        with target_engine.begin() as conn:
            for cid in changed_ids:
                conn.execute(text("""
                    UPDATE dim_customer
                    SET expiry_date = :exp, is_current = 0
                    WHERE customer_id = :cid AND is_current = 1
                """), {'exp': yesterday, 'cid': int(cid)})

    #6 Insert new records and new versions of changed records
    changed_new = df_new[df_new['customer_id'].isin(changed_ids)].copy()
    to_insert = pd.concat([new_customers, changed_new], ignore_index=True)
    if not to_insert.empty:
        to_insert.to_sql('dim_customer', target_engine, if_exists='append', index=False)

    print(f"dim_customer: {len(new_customers)} new, {len(changed_ids)} updated")

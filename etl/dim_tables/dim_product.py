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
            si.StockItemID,
            si.StockItemName,
            sg.StockGroupName,
            co.ColorName,
            pt.PackageTypeName,
            si.UnitPrice,
            si.RecommendedRetailPrice,
            si.ValidTo
        FROM Warehouse.StockItems si
        JOIN (
            SELECT StockItemID, MIN(StockGroupID) AS StockGroupID
            FROM Warehouse.StockItemStockGroups
            GROUP BY StockItemID
        ) sisg ON si.StockItemID = sisg.StockItemID
        JOIN Warehouse.StockGroups sg
            ON sisg.StockGroupID = sg.StockGroupID
        JOIN Warehouse.PackageTypes pt
            ON si.UnitPackageID = pt.PackageTypeID
        LEFT JOIN Warehouse.Colors co
            ON si.ColorID = co.ColorID
    """
    df = pd.read_sql(query, source_engine)
    return df


def transform(df):
    df['is_active'] = (df['ValidTo'] > datetime.now()).astype(int)

    df = df.rename(columns={
        'StockItemID':              'product_id',
        'StockItemName':            'product_name',
        'StockGroupName':           'stock_group',
        'ColorName':                'color',
        'PackageTypeName':          'package_type',
        'UnitPrice':                'unit_price',
        'RecommendedRetailPrice':   'recommended_retail_price'
    })

    df = df.drop(columns=['ValidTo'])
    return df


def load(df_new):
    today      = date.today()
    yesterday  = today - timedelta(days=1)
    far_future = date(9999, 12, 31)

    #1 SCD Type 2 tracked columns
    tracked = ['unit_price', 'recommended_retail_price', 'stock_group']

    #2 Fetch current records from DW
    df_existing = pd.read_sql(
        "SELECT product_key, product_id, unit_price, recommended_retail_price, stock_group "
        "FROM dim_product WHERE is_current = 1",
        target_engine
    )

    df_new['effective_date'] = today
    df_new['expiry_date']    = far_future
    df_new['is_current']     = 1

    #3 Initial load
    if df_existing.empty:
        df_new.to_sql('dim_product', target_engine, if_exists='append', index=False)
        print(f"dim_product: loaded {len(df_new)} rows (initial load)")
        return

    #4 Incremental load — find new and changed products
    existing_ids = set(df_existing['product_id'])

    new_products = df_new[~df_new['product_id'].isin(existing_ids)].copy()

    df_check = df_new[df_new['product_id'].isin(existing_ids)].copy()
    merged = df_check.merge(
        df_existing[['product_id'] + tracked],
        on='product_id',
        suffixes=('_new', '_cur')
    )

    changed_ids = []
    for col in tracked:
        changed_ids += merged[
            merged[f'{col}_new'].fillna('').astype(str) !=
            merged[f'{col}_cur'].fillna('').astype(str)
        ]['product_id'].tolist()
    changed_ids = list(set(changed_ids))

    #5 Expire old versions of changed records
    if changed_ids:
        with target_engine.begin() as conn:
            for pid in changed_ids:
                conn.execute(text("""
                    UPDATE dim_product
                    SET expiry_date = :exp, is_current = 0
                    WHERE product_id = :pid AND is_current = 1
                """), {'exp': yesterday, 'pid': int(pid)})

    #6 Insert new records and new versions of changed records
    changed_new = df_new[df_new['product_id'].isin(changed_ids)].copy()
    to_insert = pd.concat([new_products, changed_new], ignore_index=True)
    if not to_insert.empty:
        to_insert.to_sql('dim_product', target_engine, if_exists='append', index=False)

    print(f"dim_product: {len(new_products)} new, {len(changed_ids)} updated")

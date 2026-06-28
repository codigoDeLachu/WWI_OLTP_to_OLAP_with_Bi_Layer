import pandas as pd
from connections import source_engine, target_engine

from dim_tables import dim_date
from dim_tables import dim_delivery_method
from dim_tables import dim_geography
from dim_tables import dim_salesperson
from dim_tables import dim_supplier
from dim_tables import dim_customer
from dim_tables import dim_product

from fact_tables import fact_sales
from fact_tables import fact_purchases


def build_lookup_maps():
    #1 Read current dimension keys from DW
    customer_map = pd.read_sql(
        "SELECT customer_id, customer_key FROM dim_customer WHERE is_current = 1",
        target_engine
    ).set_index('customer_id')['customer_key'].to_dict()

    product_map = pd.read_sql(
        "SELECT product_id, product_key FROM dim_product WHERE is_current = 1",
        target_engine
    ).set_index('product_id')['product_key'].to_dict()

    salesperson_map = pd.read_sql(
        "SELECT person_id, salesperson_key FROM dim_salesperson",
        target_engine
    ).set_index('person_id')['salesperson_key'].to_dict()

    geography_map = pd.read_sql(
        "SELECT city_id, geography_key FROM dim_geography",
        target_engine
    ).set_index('city_id')['geography_key'].to_dict()

    delivery_method_map = pd.read_sql(
        "SELECT delivery_method_id, delivery_method_key FROM dim_delivery_method",
        target_engine
    ).set_index('delivery_method_id')['delivery_method_key'].to_dict()

    supplier_map = pd.read_sql(
        "SELECT supplier_id, supplier_key FROM dim_supplier",
        target_engine
    ).set_index('supplier_id')['supplier_key'].to_dict()

    #2 Return all maps as a single dict
    return {
        'customer':        customer_map,
        'product':         product_map,
        'salesperson':     salesperson_map,
        'geography':       geography_map,
        'delivery_method': delivery_method_map,
        'supplier':        supplier_map
    }


def run():
    print("===== ETL START =====\n")

    #1 Load dimensions
    print("-- dim_date --")
    dim_date.load(dim_date.transform(dim_date.extract()))

    print("-- dim_delivery_method --")
    dim_delivery_method.load(dim_delivery_method.transform(dim_delivery_method.extract()))

    print("-- dim_geography --")
    dim_geography.load(dim_geography.transform(dim_geography.extract()))

    print("-- dim_salesperson --")
    dim_salesperson.load(dim_salesperson.transform(dim_salesperson.extract()))

    print("-- dim_supplier --")
    dim_supplier.load(dim_supplier.transform(dim_supplier.extract()))

    print("-- dim_customer --")
    dim_customer.load(dim_customer.transform(dim_customer.extract()))

    print("-- dim_product --")
    dim_product.load(dim_product.transform(dim_product.extract()))

    #2 Build natural key → surrogate key lookup maps
    print("\nBuilding lookup maps...")
    lookup_maps = build_lookup_maps()
    print("Lookup maps ready\n")

    #3 Load fact tables
    print("-- fact_sales --")
    df = fact_sales.extract()
    df = fact_sales.transform(df, lookup_maps)
    fact_sales.load(df)

    print("-- fact_purchases --")
    df = fact_purchases.extract()
    df = fact_purchases.transform(df, lookup_maps)
    fact_purchases.load(df)

    print("\n===== ETL COMPLETE =====")


if __name__ == '__main__':
    run()

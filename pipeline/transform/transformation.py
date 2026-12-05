import pandas as pd
import json
import os

def transform_olist(data):
    orders = data["orders"].copy()
    items = data["order_items"].copy()
    products = data["products"].copy()
    customers = data["customers"].copy()
    sellers = data["sellers"].copy()
    payments = data["payments"].copy()
    reviews = data["reviews"].copy()
    translation = data["category_translation"].copy()

    orders = orders.drop_duplicates(subset=["order_id"])
    items = items.drop_duplicates(subset=["order_id", "order_item_id"])
    products = products.drop_duplicates(subset=["product_id"])
    customers = customers.drop_duplicates(subset=["customer_id"])
    sellers = sellers.drop_duplicates(subset=["seller_id"])
    translation = translation.drop_duplicates(subset=["product_category_name"])

    odates = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ]

    for i in odates:
        orders[i] = pd.to_datetime(orders[i], errors="coerce")

    items["shipping_limit_date"] = pd.to_datetime(items["shipping_limit_date"], errors="coerce")
    reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"], errors="coerce")

    reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"], errors="coerce")

    num = ["price","freight_value"]

    for i in num:
        items[i] = pd.to_numeric(items[i], errors="coerce")

    payments["payment_value"] = pd.to_numeric(payments["payment_value"], errors="coerce")
    payments["payment_installments"] = pd.to_numeric(payments["payment_installments"], errors="coerce")
    reviews["review_score"] = pd.to_numeric(reviews["review_score"], errors="coerce")


    orders["delivery_days"] = (orders["order_delivered_customer_date"]- orders["order_purchase_timestamp"]).dt.total_seconds() / 86400

    orders["delivery_delay_days"] = (orders["order_delivered_customer_date"] - orders["order_estimated_delivery_date"]).dt.total_seconds() / 86400

    orders["is_late"] = pd.Series(pd.NA, index=orders.index, dtype="boolean")

    delivered = (orders["order_delivered_customer_date"].notna()& orders["order_estimated_delivery_date"].notna())

    orders.loc[delivered, "is_late"] = (orders.loc[delivered, "delivery_delay_days"] > 0)

    dim_products = products.merge(translation, on="product_category_name",how="left")

    fact_order_items = items.merge(orders,on="order_id",how="left")

    fact_order_items = fact_order_items.merge(dim_products,on="product_id",how="left")

    fact_order_items = fact_order_items.merge(customers,on="customer_id",how="left")

    fact_order_items = fact_order_items.merge(sellers,on="seller_id",how="left")

    fact_order_items["item_total"] = (fact_order_items["price"]+ fact_order_items["freight_value"])

    fact_order_items["purchase_date"] = (fact_order_items["order_purchase_timestamp"].dt.date)

    fact_order_items["purchase_year"] = (fact_order_items["order_purchase_timestamp"].dt.year)

    fact_order_items["purchase_month"] = (fact_order_items["order_purchase_timestamp"].dt.month)

    fact_order_items["purchase_year_month"] = (fact_order_items["order_purchase_timestamp"].dt.strftime("%Y-%m"))

    payments = payments.drop_duplicates(subset=["order_id", "payment_sequential"])

    reviews = reviews.drop_duplicates(subset=["review_id"])

    dim_customers = customers.copy()

    dim_sellers = sellers.copy()

    return {
        "stg_olist_orders": orders,
        "stg_olist_order_items": items,
        "stg_olist_products": products,
        "stg_olist_customers": customers,
        "stg_olist_sellers": sellers,
        "stg_olist_payments": payments,
        "stg_olist_reviews": reviews,
        "stg_olist_category_translation": translation,
        "dim_products": dim_products,
        "dim_customers": dim_customers,
        "dim_sellers": dim_sellers,
        "fact_order_items": fact_order_items,
        "fact_payments": payments,
        "fact_reviews": reviews
    }

def transform_fakestore(df):
    df = df.copy()
    df = df.drop_duplicates(subset=["id"])
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["rate"] = pd.to_numeric(df["rate"], errors="coerce")
    df["count"] = pd.to_numeric(df["count"], errors="coerce")

    df["source"] = "fakestore"

    return df


def transform_dummyjson(df):
    df = df.copy()
    df = df.drop_duplicates(subset=["id"])
    num = ["price","discountPercentage","rating","stock","minimumOrderQuantity"]

    for i in num:
        df[i] = pd.to_numeric(df[i], errors="coerce")

    df["discounted_price"] = (df["price"] * (1 - df["discountPercentage"] / 100))

    df["tags"] = df["tags"].apply(lambda x: json.dumps(x) if isinstance(x, list) else None)

    df["source"] = "dummyjson"

    return df

def transform_external_products(fake_df, dummy_df):
    fake = transform_fakestore(fake_df)
    dummy = transform_dummyjson(dummy_df)
    
    fake = fake.rename(columns={"rate": "rating","count": "rating_count"})

    fake["discountPercentage"] = None
    fake["stock"] = None
    fake["brand"] = None
    fake["availabilityStatus"] = None
    fake["minimumOrderQuantity"] = None
    fake["discounted_price"] = None
    fake["tags"] = None

    dummy["rating_count"] = None

    ccol = ["id","title","description","category","price","discountPercentage","discounted_price","rating","rating_count","stock","tags","brand","availabilityStatus","minimumOrderQuantity","source"]

    fake = fake[ccol]
    dummy = dummy[ccol]

    return pd.concat([fake, dummy],ignore_index=True)

def save_transformed_data(data, outdir="data/transformed"):
    os.makedirs(outdir, exist_ok=True)
    for i,j in data.items():
        fp = os.path.join(outdir,f"{i}.csv")
        j.to_csv(fp, index=False)
        print(f"Saved {i}.csv | {len(j)} rows")

    print("\nAll done")

def transform_all(olist_data, fake_data, dummy_data):
    olist = transform_olist(olist_data)
    external = transform_external_products(fake_data,dummy_data)
    result = olist.copy()
    result["stg_fakestore_products"] = transform_fakestore(fake_data)
    result["stg_dummyjson_products"] = transform_dummyjson(dummy_data)
    result["external_products"] = external
    return result

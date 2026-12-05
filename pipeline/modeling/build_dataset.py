import pandas as pd
import os

DATA_DIR = "data/transformed"
OUTPUT_DIR = "data/modeling"

def load_csv(name):
    path = os.path.join(DATA_DIR, f"{name}.csv")
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")

    return pd.read_csv(path)

def get_mode(series):
    mode = series.dropna().mode()
    return mode.iloc[0] if not mode.empty else None


def build_delivery_dataset():
    print("Loading Olist datasets...")
    orders = load_csv("stg_olist_orders")
    items = load_csv("stg_olist_order_items")
    products = load_csv("stg_olist_products")
    customers = load_csv("stg_olist_customers")
    sellers = load_csv("stg_olist_sellers")
    payments = load_csv("stg_olist_payments")

    orders["order_purchase_timestamp"] = pd.to_datetime(orders["order_purchase_timestamp"],errors="coerce")

    orders["order_delivered_customer_date"] = pd.to_datetime(orders["order_delivered_customer_date"],errors="coerce")

    orders["order_estimated_delivery_date"] = pd.to_datetime(orders["order_estimated_delivery_date"],errors="coerce")

    orders = orders.dropna(subset=["order_purchase_timestamp","order_delivered_customer_date","order_estimated_delivery_date"]).copy()

    orders["is_late"] = (orders["order_delivered_customer_date"] > orders["order_estimated_delivery_date"]).astype(int)

    orders["estimated_delivery_days"] = (orders["order_estimated_delivery_date"] - orders["order_purchase_timestamp"]).dt.total_seconds() / 86400

    orders["purchase_month"] = (orders["order_purchase_timestamp"].dt.month)

    orders["purchase_dayofweek"] = (orders["order_purchase_timestamp"].dt.dayofweek)

    orders["purchase_hour"] = (orders["order_purchase_timestamp"].dt.hour)

    category_col = ("product_category_name_english" if "product_category_name_english" in products.columns else "product_category_name")

    product_lookup = products[["product_id", category_col]].drop_duplicates("product_id")

    seller_lookup = sellers[["seller_id", "seller_state"]].drop_duplicates("seller_id")

    item_data = items.merge(product_lookup,on="product_id",how="left")

    item_data = item_data.merge(seller_lookup,on="seller_id",how="left")

    item_data["price"] = pd.to_numeric(item_data["price"], errors="coerce")

    item_data["freight_value"] = pd.to_numeric(item_data["freight_value"], errors="coerce")

    item_features = item_data.groupby("order_id").agg(
        item_count=("order_item_id", "count"),
        total_price=("price", "sum"),
        total_freight=("freight_value", "sum"),
        avg_item_price=("price", "mean"),
        unique_products=("product_id", "nunique"),
        unique_sellers=("seller_id", "nunique"),
        product_category=(category_col, get_mode),
        seller_state=("seller_state", get_mode)
    ).reset_index()

    customer_lookup = customers[["customer_id", "customer_state"]].drop_duplicates("customer_id")

    order_data = orders[
        [
            "order_id",
            "customer_id",
            "order_purchase_timestamp",
            "estimated_delivery_days",
            "purchase_month",
            "purchase_dayofweek",
            "purchase_hour",
            "is_late"
        ]
    ].merge(customer_lookup,on="customer_id",how="left")


    payments["payment_value"] = pd.to_numeric(payments["payment_value"], errors="coerce")

    payments["payment_installments"] = pd.to_numeric(payments["payment_installments"], errors="coerce")

    payment_features = payments.groupby("order_id").agg(
        payment_value=("payment_value", "sum"),
        payment_installments=("payment_installments", "max"),
        payment_type=("payment_type", get_mode)
    ).reset_index()

    df = order_data.merge(item_features,on="order_id",how="left")

    df = df.merge(payment_features,on="order_id", how="left")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    output_path = os.path.join(OUTPUT_DIR,"olist_delivery_modeling.csv")

    df.to_csv(output_path, index=False)

    print("\nModeling dataset created!")
    print("Shape:", df.shape)
    print("\nTarget distribution:")
    print(df["is_late"].value_counts(normalize=True))

    print("\nSaved:", output_path)

    return df


if __name__ == "__main__":
    build_delivery_dataset()

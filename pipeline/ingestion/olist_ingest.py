import pandas as pd
from pathlib import Path

def ingest_olist():
    dpath = Path('data/raw/olist')
    orders = pd.read_csv(dpath/'olist_orders_dataset.csv')
    orders = orders[[
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ]]

    order_items = pd.read_csv(dpath/"olist_order_items_dataset.csv")
    order_items = order_items[[
        "order_id",
        "order_item_id",
        "product_id",
        "seller_id",
        "shipping_limit_date",
        "price",
        "freight_value"
    ]]

    products = pd.read_csv(dpath/"olist_products_dataset.csv")
    products = products[[
        "product_id",
        "product_category_name",
        "product_name_lenght",
        "product_description_lenght",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm"
    ]]

    customers = pd.read_csv(dpath/"olist_customers_dataset.csv")
    customers = customers[[
        "customer_id",
        "customer_unique_id",
        "customer_zip_code_prefix",
        "customer_city",
        "customer_state"
    ]]

    sellers = pd.read_csv(dpath / "olist_sellers_dataset.csv")
    sellers = sellers[[
        "seller_id",
        "seller_zip_code_prefix",
        "seller_city",
        "seller_state"
    ]]

    payments = pd.read_csv(dpath/"olist_order_payments_dataset.csv")
    payments = payments[[
        "order_id",
        "payment_sequential",
        "payment_type",
        "payment_installments",
        "payment_value"
    ]]

    reviews = pd.read_csv(dpath/"olist_order_reviews_dataset.csv")
    reviews = reviews[[
        "review_id",
        "order_id",
        "review_score",
        "review_creation_date",
        "review_answer_timestamp"
    ]]

    category_translation = pd.read_csv(dpath/"product_category_name_translation.csv")
    category_translation = category_translation[[
        "product_category_name",
        "product_category_name_english"
    ]]

    return {
        "orders": orders,
        "order_items": order_items,
        "products": products,
        "customers": customers,
        "sellers": sellers,
        "payments": payments,
        "reviews": reviews,
        "category_translation": category_translation
    }

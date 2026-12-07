import os
import json
import joblib
import pandas as pd
from pathlib import Path
from flask import Flask, render_template, jsonify, request
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL tidak ditemukan")

DATABASE_URL = DATABASE_URL.replace(
    "postgresql://",
    "postgresql+psycopg2://",
    1
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5
)

MODEL_PATH = BASE_DIR / "artifacts" / "olist_late_delivery.pkl"

artifact = joblib.load(MODEL_PATH)

model = artifact["model"]
MODEL_FEATURES = artifact["features"]

MODELING_PATH = (BASE_DIR / "data" / "modeling" /"olist_delivery_modeling.csv")

modeling_df = pd.read_csv(MODELING_PATH)

def query_db(sql, params=None):
    with engine.connect() as conn:
        result = conn.execute(
            text(sql),
            params or {}
        )

        return pd.DataFrame(
            result.fetchall(),
            columns=result.keys()
        )

def get_filters():
    return {
        "year": request.args.get("year", "All"),
        "month": request.args.get("month", "All"),
        "category": request.args.get("category", "All"),
        "payment": request.args.get("payment", "All"),
        "state": request.args.get("state", "All"),
        "delivery": request.args.get("delivery", "All")
    }


def build_conditions(filters):
    conditions = []
    params = {}

    if filters["year"] != "All":
        conditions.append(
            "EXTRACT(YEAR FROM o.order_purchase_timestamp) = :year"
        )
        params["year"] = int(filters["year"])

    if filters["month"] != "All":
        conditions.append(
            "EXTRACT(MONTH FROM o.order_purchase_timestamp) = :month"
        )
        params["month"] = int(filters["month"])

    if filters["category"] != "All":
        conditions.append("""
            EXISTS (
                SELECT 1
                FROM fact_order_items fi
                JOIN dim_products dp
                    ON fi.product_id = dp.product_id
                WHERE fi.order_id = o.order_id
                AND dp.product_category_name = :category
            )
        """)
        params["category"] = filters["category"]

    if filters["payment"] != "All":
        conditions.append("""
            EXISTS (
                SELECT 1
                FROM fact_payments fp
                WHERE fp.order_id = o.order_id
                AND fp.payment_type = :payment
            )
        """)
        params["payment"] = filters["payment"]

    if filters["state"] != "All":
        conditions.append("""
            EXISTS (
                SELECT 1
                FROM dim_customers dc
                WHERE dc.customer_id = o.customer_id
                AND dc.customer_state = :state
            )
        """)
        params["state"] = filters["state"]

    if filters["delivery"] == "Late":
        conditions.append("o.is_late = TRUE")

    elif filters["delivery"] == "On Time":
        conditions.append(
            "o.is_late = FALSE"
        )

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    return where_clause, params



@app.route("/api/filters")
def filter_options():
    queries = {
        "year": """
            SELECT DISTINCT
                EXTRACT(YEAR FROM order_purchase_timestamp)::INTEGER AS value
            FROM stg_olist_orders
            WHERE order_purchase_timestamp IS NOT NULL
            ORDER BY value
        """,
        "category": """
            SELECT DISTINCT product_category_name AS value
            FROM dim_products
            WHERE product_category_name IS NOT NULL
            ORDER BY value
        """,
        "payment": """
            SELECT DISTINCT payment_type AS value
            FROM fact_payments
            WHERE payment_type IS NOT NULL
            ORDER BY value
        """,
        "state": """
            SELECT DISTINCT customer_state AS value
            FROM dim_customers
            WHERE customer_state IS NOT NULL
            ORDER BY value
        """
    }

    options = {}
    errors = {}

    for name, sql in queries.items():
        try:
            print(f"Loading filter: {name}")

            df = query_db(sql)
            options[name] = df["value"].tolist()

            print(f"Success: {name} - {len(options[name])} values")

        except Exception as e:
            errors[name] = str(e)
            options[name] = []

            print(f"FAILED: {name} - {e}")

    options["month"] = [
        {"value": i, "label": name}
        for i, name in enumerate([
            "January", "February", "March",
            "April", "May", "June",
            "July", "August", "September",
            "October", "November", "December"
        ], start=1)
    ]

    options["delivery"] = ["Late", "On Time"]

    return jsonify({
        "options": options,
        "errors": errors
    })


@app.route("/api/ping")
def ping():
    return jsonify({"status": "Flask is running"})


@app.route("/api/test-db")
def test_db():
    try:
        print("Testing database connection...", flush=True)

        with engine.connect() as conn:
            print("Database connected. Running SELECT 1...", flush=True)
            result = conn.execute(text("SELECT 1")).scalar()

        print("Database test successful.", flush=True)

        return jsonify({
            "status": "success",
            "result": result
        })

    except Exception as e:
        print(f"Database error: {e}", flush=True)

        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


BASE_QUERY = """
WITH item_summary AS (
    SELECT
        order_id,
        SUM(item_total) AS revenue,
        COUNT(*) AS item_count
    FROM fact_order_items
    GROUP BY order_id
),

filtered_orders AS (
    SELECT
        o.order_id,
        o.customer_id,
        o.order_purchase_timestamp,
        o.is_late,
        COALESCE(i.revenue, 0) AS revenue,
        COALESCE(i.item_count, 0) AS item_count
    FROM stg_olist_orders o
    LEFT JOIN item_summary i
        ON o.order_id = i.order_id
    {where_clause}
)

"""

@app.route("/api/dashboard")
def dashboard():

    filters = get_filters()

    where_clause, params = build_conditions(filters)

    sql = BASE_QUERY.format(
        where_clause=where_clause
    )

    kpi_sql = sql + """
    SELECT
        COALESCE(SUM(revenue), 0) AS total_revenue,
        COUNT(DISTINCT order_id) AS total_orders,
        COUNT(DISTINCT customer_id) AS total_customers,

        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE is_late = TRUE
            ) / NULLIF(
                COUNT(*) FILTER (
                    WHERE is_late IS NOT NULL
                ), 0
            ), 2
        ) AS late_percentage

    FROM filtered_orders
    """

    kpi = query_db(kpi_sql, params)

    trend_sql = sql + """
    SELECT
        TO_CHAR(
            DATE_TRUNC('month', order_purchase_timestamp),
            'YYYY-MM'
        ) AS month,

        SUM(revenue) AS revenue

    FROM filtered_orders

    GROUP BY 1
    ORDER BY 1
    """

    trend = query_db(trend_sql, params)

    category_sql = sql + """
    SELECT
        dp.product_category_name AS category,
        SUM(fo.revenue) AS revenue

    FROM filtered_orders fo

    JOIN fact_order_items fi
        ON fo.order_id = fi.order_id

    JOIN dim_products dp
        ON fi.product_id = dp.product_id

    GROUP BY dp.product_category_name

    ORDER BY revenue DESC
    LIMIT 10
    """

    categories = query_db(category_sql, params)

    payment_sql = sql + """
    SELECT
        fp.payment_type AS payment,
        COUNT(DISTINCT fo.order_id) AS orders

    FROM filtered_orders fo

    JOIN fact_payments fp
        ON fo.order_id = fp.order_id

    GROUP BY fp.payment_type
    ORDER BY orders DESC
    """

    payments = query_db(payment_sql, params)

    delivery_sql = sql + """
    SELECT
        CASE
            WHEN is_late = TRUE THEN 'Late'
            WHEN is_late = FALSE THEN 'On Time'
            ELSE 'Unknown'
        END AS status,

        COUNT(*) AS total

    FROM filtered_orders
    GROUP BY 1
    """

    delivery = query_db(delivery_sql, params)

    return jsonify({
        "kpi": kpi.to_dict(orient="records")[0],
        "trend": trend.to_dict(orient="records"),
        "categories": categories.to_dict(orient="records"),
        "payments": payments.to_dict(orient="records"),
        "delivery": delivery.to_dict(orient="records")
    })


def get_prediction_options():

    options = {}

    for col in MODEL_FEATURES:

        series = modeling_df[col].dropna()

        if pd.api.types.is_numeric_dtype(series):

            values = series.quantile([
                0, 0.25, 0.50, 0.75, 1
            ]).drop_duplicates().tolist()

            options[col] = [
                float(v) for v in values
            ]

        else:

            options[col] = (
                series.astype(str)
                .value_counts()
                .head(30)
                .index.tolist()
            )

    return options


@app.route("/api/prediction-options")
def prediction_options():

    return jsonify(
        get_prediction_options()
    )

@app.route("/api/predict", methods=["POST"])
def predict():

    try:

        data = request.get_json()

        row = {}

        for col in MODEL_FEATURES:

            if col not in data:
                return jsonify({
                    "error": f"Missing feature: {col}"
                }), 400

            row[col] = data[col]

        input_df = pd.DataFrame(
            [row],
            columns=MODEL_FEATURES
        )

        prediction = int(
            model.predict(input_df)[0]
        )

        probability = None

        if hasattr(model, "predict_proba"):
            probability = float(
                model.predict_proba(input_df)[0][1]
            )

        return jsonify({
            "prediction": prediction,
            "status": (
                "Late Delivery"
                if prediction == 1
                else "On Time"
            ),
            "probability": probability
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@app.route("/")
def index():
    return render_template("index.html")



if __name__ == "__main__":
    app.run(
        debug=True,
        use_reloader=False,
        host="127.0.0.1",
        port=5000
    )

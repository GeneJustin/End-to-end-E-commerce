import os
import json
import joblib
import pandas as pd

from pipeline.modeling.build_dataset import build_delivery_dataset
from pipeline.modeling.supabase_storage import upload_artifact

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    classification_report
)

ARTIFACT_DIR = "artifacts"
MODEL_PATH = os.path.join(
    ARTIFACT_DIR,
    "olist_late_delivery.pkl"
)

TEST_PATH = "data/modeling/olist_delivery_test.csv"


def train_model(df=None):

    os.makedirs(ARTIFACT_DIR, exist_ok=True)

    if df is None:
        df = build_delivery_dataset()

    df = df.sort_values(
        "order_purchase_timestamp"
    ).reset_index(drop=True)

    target = "is_late"

    exclude = [
        "order_id",
        "customer_id",
        "order_purchase_timestamp",
        target
    ]

    feature_columns = [
        col for col in df.columns
        if col not in exclude
    ]

    X = df[feature_columns].copy()
    y = df[target].astype(int)

    # 3. CHRONOLOGICAL TRAIN TEST SPLIT
    split_index = int(len(df) * 0.8)

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]

    y_train = y.iloc[:split_index]
    y_test = y.iloc[split_index:]

    print("\nTrain size:", len(X_train))
    print("Test size:", len(X_test))

    # 4. IDENTIFY COLUMN TYPES
    numerical_features = X.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_features = X.select_dtypes(
        exclude=["number"]
    ).columns.tolist()

    # 5. PREPROCESSING
    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore"))
    ])

    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipeline, numerical_features),
        ("categorical", categorical_pipeline, categorical_features)
    ])

    # 6. MODEL PIPELINE
    model = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=42
        ))
    ])

    # 7. TRAIN
    print("\nTraining model...")

    model.fit(X_train, y_train)

    # 8. EVALUATION
    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(precision_score(
            y_test, predictions, zero_division=0
        )),
        "recall": float(recall_score(
            y_test, predictions, zero_division=0
        )),
        "f1_score": float(f1_score(
            y_test, predictions, zero_division=0
        )),
        "roc_auc": float(roc_auc_score(
            y_test, probabilities
        ))
    }

    print("\nMODEL PERFORMANCE")

    for name, value in metrics.items():
        print(f"{name}: {value:.4f}")

    print("\nClassification Report:")
    print(classification_report(
        y_test,
        predictions,
        zero_division=0
    ))

    # 9. SAVE TEST DATA FOR FUTURE EVALUATION
    test_data = X_test.copy()

    test_data.insert(0, "order_id",
                     df.iloc[split_index:]["order_id"].values)

    test_data["is_late"] = y_test.values

    os.makedirs("data/modeling", exist_ok=True)

    test_data.to_csv(TEST_PATH, index=False)

    # 10. SAVE MODEL
    artifact = {
        "model": model,
        "features": feature_columns,
        "target": target,
        "model_name": "Logistic Regression",
        "metrics": metrics
    }

    joblib.dump(artifact, MODEL_PATH)

    # 11. SAVE METRICS
    with open(
        os.path.join(ARTIFACT_DIR, "metrics.json"),
        "w"
    ) as file:
        json.dump(metrics, file, indent=4)

    print("\nModel saved locally:", MODEL_PATH)

    # 12. UPLOAD TO SUPABASE STORAGE
    upload_artifact(
        MODEL_PATH,
        "olist_late_delivery.pkl"
    )

    upload_artifact(
        os.path.join(ARTIFACT_DIR, "metrics.json"),
        "metrics.json"
    )

    print("\nTraining pipeline completed!")
    return metrics


if __name__ == "__main__":
    train_model()

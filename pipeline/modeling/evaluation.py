import joblib
import pandas as pd
import os

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report
)

from pipeline.modeling.supabase_storage import download_artifact

MODEL_PATH = "artifacts/olist_late_delivery.pkl"
TEST_PATH = "data/modeling/olist_delivery_test.csv"


def evaluate_model():
    print("Downloading model from Supabase...")

    download_artifact(
        "olist_late_delivery.pkl",
        MODEL_PATH
    )

    # 2. LOAD MODEL
    artifact = joblib.load(MODEL_PATH)

    model = artifact["model"]
    features = artifact["features"]

    print("\nModel:", artifact["model_name"])

    # 3. LOAD TEST DATA
    df = pd.read_csv(TEST_PATH)

    X_test = df[features]
    y_test = df["is_late"].astype(int)

    # 4. PREDICTION
    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    # 5. EVALUATION
    print("\n===== MODEL EVALUATION =====")

    print(
        "Accuracy:",
        accuracy_score(y_test, predictions)
    )

    print(
        "Precision:",
        precision_score(y_test, predictions, zero_division=0)
    )

    print(
        "Recall:",
        recall_score(y_test, predictions, zero_division=0)
    )

    print(
        "F1 Score:",
        f1_score(y_test, predictions, zero_division=0)
    )

    if y_test.nunique() == 2:
        print(
            "ROC AUC:",
            roc_auc_score(y_test, probabilities)
        )

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, predictions))

    print("\nClassification Report:")
    print(classification_report(
        y_test,
        predictions,
        zero_division=0
    ))

    print("\nEvaluation completed!")


if __name__ == "__main__":
    evaluate_model()

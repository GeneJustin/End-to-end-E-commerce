
from pipeline.ingestion.dummyjson_ingest import ingest_dummy
from pipeline.ingestion.fakestore_ingest import ingest_fake
from pipeline.ingestion.olist_ingest import ingest_olist

from pipeline.transform.transformation import (
    transform_all,
    save_transformed_data
)

from pipeline.load.load_db import load_tables

from pipeline.modeling.build_dataset import build_delivery_dataset
from pipeline.modeling.train import train_model
from pipeline.modeling.evaluation import evaluate_model


def run_ingestion():
    print("\n========== 1. INGESTION ==========")

    olist_data = ingest_olist()
    fake_data = ingest_fake()
    dummy_data = ingest_dummy()

    print("\nAll sources successfully extracted.")

    return olist_data, fake_data, dummy_data


def run_transformation(olist_data, fake_data, dummy_data):
    print("\n========== 2. TRANSFORMATION ==========")

    transformed_data = transform_all(
        olist_data,
        fake_data,
        dummy_data
    )

    for name, df in transformed_data.items():
        print(f"{name}: {df.shape}")

    return transformed_data


def run_storage(transformed_data):
    print("\n========== 3. SAVE TRANSFORMED DATA ==========")

    save_transformed_data(transformed_data)


def run_loading(transformed_data):
    print("\n========== 4. DATABASE LOADING ==========")

    load_tables(transformed_data)


def run_modeling():
    print("\n========== 5. BUILD MODELING DATASET ==========")

    df = build_delivery_dataset()

    print("\n========== 6. MODEL TRAINING ==========")

    metrics = train_model(df)

    print("\nTraining metrics:", metrics)

    print("\n========== 7. MODEL EVALUATION ==========")

    evaluate_model()


def run_pipeline():

    print("\n======================================")
    print("       STARTING DATA PIPELINE")
    print("======================================")

    try:
        # 1. INGESTION
        olist_data, fake_data, dummy_data = run_ingestion()

        # 2. TRANSFORMATION
        transformed_data = run_transformation(
            olist_data,
            fake_data,
            dummy_data
        )

        # 3. SAVE TRANSFORMED DATA
        run_storage(transformed_data)

        # 4. LOAD TO DATABASE
        run_loading(transformed_data)

        # 5-7. MACHINE LEARNING
        run_modeling()

        print("\n======================================")
        print("       PIPELINE COMPLETED")
        print("======================================")

    except Exception as e:
        print(f"\nPIPELINE FAILED: {e}")
        raise


if __name__ == "__main__":
    run_pipeline()

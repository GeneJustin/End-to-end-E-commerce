import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

def load_tables(tables):
    dburl = os.getenv("DATABASE_URL")

    if not dburl:
        raise ValueError("DATABASE_URL tidak ditemukan di .env")

    engine = create_engine(dburl,pool_pre_ping=True)

    try:
        with engine.begin() as connection:
            for i, j in tables.items():
                print(f"Loading {i}...")
                j.to_sql(
                    name=i,
                    con=connection,
                    schema="public",
                    if_exists="replace",
                    index=False,
                    chunksize=1000,
                    method="multi"
                )

                print(f"Successfully loaded {len(j)} rows "f"into {i}")
        print("\nAll tables loaded successfully!")
    finally:
        engine.dispose()

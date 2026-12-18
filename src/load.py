
import sys
import logging
from pathlib import Path

import pandas as pd
import duckdb

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "gold" / "pipeline.duckdb"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            BASE_DIR / "logs" / "pipeline.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def load(day):
    silver_file = BASE_DIR / "silver" / day / "readings.parquet"
    gold_dir = BASE_DIR / "gold" / day

    gold_dir.mkdir(parents=True, exist_ok=True)

    if not silver_file.exists():
        raise FileNotFoundError(f"Silver file not found: {silver_file}")

    # Read Silver Parquet data
    df = pd.read_parquet(silver_file)

    # Calculate daily metrics for each sensor
    df["day"] = pd.to_datetime(df["ts"]).dt.strftime("%Y-%m-%d")

    gold_df = (
        df.groupby(["sensor", "city", "day"], as_index=False)
        .agg(
            avg_temp_c=("temp_c", "mean"),
            max_pm25=("pm25", "max"),
            hours_pm25_above_35=("pm25", lambda x: (x > 35).sum())
        )
    )

    gold_df["avg_temp_c"] = gold_df["avg_temp_c"].round(2)

    # Save Gold metrics as Parquet
    output_file = gold_dir / "sensor_daily_metrics.parquet"
    gold_df.to_parquet(output_file, index=False)

    # Create DuckDB database and table
    con = duckdb.connect(str(DB_PATH))

    try:
        con.execute("""
            CREATE TABLE IF NOT EXISTS gold_sensor_daily (
                sensor VARCHAR,
                city VARCHAR,
                day DATE,
                avg_temp_c DOUBLE,
                max_pm25 DOUBLE,
                hours_pm25_above_35 INTEGER,
                PRIMARY KEY (sensor, day)
            )
        """)

        # Register calculated metrics
        con.register("gold_data", gold_df)

        # Idempotent UPSERT
        con.execute("""
            INSERT INTO gold_sensor_daily
            SELECT
                sensor,
                city,
                CAST(day AS DATE),
                avg_temp_c,
                max_pm25,
                hours_pm25_above_35
            FROM gold_data
            ON CONFLICT (sensor, day)
            DO UPDATE SET
                city = EXCLUDED.city,
                avg_temp_c = EXCLUDED.avg_temp_c,
                max_pm25 = EXCLUDED.max_pm25,
                hours_pm25_above_35 = EXCLUDED.hours_pm25_above_35
        """)

        result = con.execute("""
            SELECT *
            FROM gold_sensor_daily
            WHERE day = ?
            ORDER BY sensor
        """, [day]).df()

        logger.info("Gold load completed | date=%s", day)
        logger.info("Sensors loaded: %s", len(result))
        logger.info("Database: %s", DB_PATH)

        print("\nGold daily metrics:")
        print(result.to_string(index=False))

        print(f"\nTotal rows for {day}: {len(result)}")
        print(f"Gold Parquet: {output_file}")
        print(f"DuckDB: {DB_PATH}")

    finally:
        con.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python src/load.py YYYY-MM-DD")
        sys.exit(1)

    load(sys.argv[1])

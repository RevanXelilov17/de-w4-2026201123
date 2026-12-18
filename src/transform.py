
import json
import logging
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(BASE_DIR / "logs" / "pipeline.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def transform(day):
    bronze_dir = BASE_DIR / "bronze" / day
    silver_dir = BASE_DIR / "silver" / day

    silver_dir.mkdir(parents=True, exist_ok=True)

    all_records = []

    json_files = sorted(bronze_dir.glob("page_*.json"))

    if not json_files:
        raise FileNotFoundError(f"No Bronze files found for {day}")

    for file_path in json_files:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        all_records.extend(data["items"])

    df = pd.DataFrame(all_records)

    # Convert columns to correct data types
    df["sensor"] = df["sensor"].astype("string")
    df["city"] = df["city"].astype("string")
    df["ts"] = pd.to_datetime(df["ts"], errors="raise")
    df["temp_c"] = pd.to_numeric(df["temp_c"], errors="raise").astype("float64")
    df["pm25"] = pd.to_numeric(df["pm25"], errors="raise").astype("float64")

    # Remove duplicate records
    df = df.drop_duplicates(subset=["sensor", "ts"])

    # Sort records
    df = df.sort_values(["sensor", "ts"]).reset_index(drop=True)

    output_file = silver_dir / "readings.parquet"

    df.to_parquet(output_file, engine="pyarrow", index=False)

    logger.info("Silver transformation completed")
    logger.info("Date: %s", day)
    logger.info("Total records: %s", len(df))
    logger.info("Output: %s", output_file)

    print(df.dtypes)
    print(f"\nTotal Silver records: {len(df)}")
    print(f"Parquet file: {output_file}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python src/transform.py YYYY-MM-DD")
        sys.exit(1)

    transform(sys.argv[1])

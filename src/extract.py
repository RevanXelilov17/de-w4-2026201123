
import sys
import json
import time
import random
import logging
from pathlib import Path
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

API_URL = "http://localhost:8000/v1/readings"
STUDENT_ID = "2026201123"
PER_PAGE = 20
MAX_ATTEMPTS = 5
TIMEOUT = 10

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "pipeline.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def get_retry_after(value):
    if not value:
        return None

    try:
        return max(0, float(value))
    except ValueError:
        try:
            retry_date = parsedate_to_datetime(value)
            return max(
                0,
                (retry_date - datetime.now(timezone.utc)).total_seconds()
            )
        except (TypeError, ValueError):
            return None


def fetch_page(session, day, page):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = session.get(
                API_URL,
                params={
                    "date": day,
                    "page": page,
                    "per_page": PER_PAGE
                },
                timeout=TIMEOUT
            )

            status = response.status_code
            logger.info(
                "Request | page=%s | attempt=%s | status=%s",
                page, attempt, status
            )

            if status == 200:
                return response.json()

            if status not in (429, 503):
                response.raise_for_status()

            if attempt == MAX_ATTEMPTS:
                response.raise_for_status()

            retry_after = get_retry_after(
                response.headers.get("Retry-After")
            )

            backoff = min(2 ** (attempt - 1), 30)
            jitter = random.uniform(0, 1)
            wait_time = max(backoff + jitter, retry_after or 0)

            logger.warning(
                "Retry | page=%s | status=%s | wait=%.2f seconds",
                page, status, wait_time
            )

            time.sleep(wait_time)

        except requests.RequestException as error:
            if attempt == MAX_ATTEMPTS:
                logger.error("Request failed: %s", error)
                raise

            wait_time = min(2 ** (attempt - 1), 30)
            wait_time += random.uniform(0, 1)

            logger.warning(
                "Connection error | attempt=%s | wait=%.2f | %s",
                attempt, wait_time, error
            )

            time.sleep(wait_time)


def extract(day):
    bronze_dir = BASE_DIR / "bronze" / day
    bronze_dir.mkdir(parents=True, exist_ok=True)

    total_records = 0
    page = 1

    with requests.Session() as session:
        while True:
            data = fetch_page(session, day, page)

            items = data.get("items", [])

            if not items:
                logger.info("No more records. Extraction completed.")
                break

            output_file = bronze_dir / f"page_{page}.json"

            with output_file.open("w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)

            total_records += len(items)

            logger.info(
                "Saved | page=%s | records=%s | file=%s",
                page, len(items), output_file
            )

            if len(items) < PER_PAGE:
                break

            page += 1

    logger.info(
        "Extraction finished | date=%s | total_records=%s | total_pages=%s",
        day, total_records, page
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python src/extract.py YYYY-MM-DD")
        sys.exit(1)

    extract(sys.argv[1])

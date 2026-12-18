from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

default_args = {
    "owner": "revan",
    "retries": 2,
    "retry_delay": timedelta(seconds=15),
}

with DAG(
    dag_id="week4_2026201123",
    default_args=default_args,
    description="Etibarsiz API-den idempotent pipeline (Week 4)",
    schedule="@daily",
    start_date=datetime(2026, 11, 1),
    end_date=datetime(2026, 11, 7),
    catchup=True,
    tags=["de-w4", "2026201123"],
) as dag:

    extract = BashOperator(
        task_id="extract",
        bash_command="python /opt/airflow/src/extract.py --date {{ ds }}",
    )

    transform = BashOperator(
        task_id="transform",
        bash_command="python /opt/airflow/src/transform.py --date {{ ds }}",
    )

    load = BashOperator(
        task_id="load",
        bash_command="python /opt/airflow/src/load.py --date {{ ds }}",
    )

    extract >> transform >> load
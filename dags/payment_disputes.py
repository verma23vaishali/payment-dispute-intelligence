"""Airflow DAG: run the same steps as `disputes all`, one task each, with retries."""
import os
from datetime import datetime, timedelta

from airflow import DAG

try:
    from airflow.providers.standard.operators.bash import BashOperator  # Airflow 3
except ImportError:
    from airflow.operators.bash import BashOperator  # Airflow 2

HOME = os.environ.get("DISPUTES_HOME", "/app")
STEPS = ["ingest", "transform", "dbt", "classify", "index", "evaluate", "report"]

with DAG(
    dag_id="payment_disputes",
    start_date=datetime(2026, 1, 1),
    schedule="@monthly",
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["payments", "cfpb"],
) as dag:
    previous = None
    for name in STEPS:
        task = BashOperator(task_id=name, bash_command=f"disputes {name}", cwd=HOME,
                            append_env=True, env={"DISPUTES_HOME": HOME})
        if previous:
            previous >> task
        previous = task

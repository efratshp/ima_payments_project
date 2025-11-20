import os
from datetime import date
from typing import Optional

from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/doctor_payments_demo",
)


def run_etl(run_date: Optional[date] = None) -> None:
    """Aggregate payments into a daily reporting table.
    """
    if run_date is None:
        run_date = date.today()

    engine = create_engine(DATABASE_URL)

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS payments_daily_agg (
                    agg_date date NOT NULL,
                    doctor_id varchar NOT NULL,
                    total_amount_cents integer NOT NULL,
                    total_payments integer NOT NULL,
                    total_blocked_fraud integer NOT NULL,
                    PRIMARY KEY (agg_date, doctor_id)
                )
                """
            )
        )

        agg_sql = text(
            """
            WITH raw AS (
                SELECT
                    DATE(p.created_at) AS agg_date,
                    o.doctor_id,
                    SUM(p.amount_cents) AS total_amount_cents,
                    COUNT(*) AS total_payments,
                    SUM(CASE WHEN p.failure_reason = 'fraud_suspected' THEN 1 ELSE 0 END) AS total_blocked_fraud
                FROM payments p
                JOIN orders o ON p.order_id = o.id
                WHERE DATE(p.created_at) = :run_date
                GROUP BY DATE(p.created_at), o.doctor_id
            )
            INSERT INTO payments_daily_agg (agg_date, doctor_id, total_amount_cents, total_payments, total_blocked_fraud)
            SELECT
                agg_date,
                doctor_id,
                total_amount_cents,
                total_payments,
                total_blocked_fraud
            FROM raw
            ON CONFLICT (agg_date, doctor_id)
            DO UPDATE SET
                total_amount_cents = EXCLUDED.total_amount_cents,
                total_payments = EXCLUDED.total_payments,
                total_blocked_fraud = EXCLUDED.total_blocked_fraud;
            """
        )
        conn.execute(agg_sql, {"run_date": run_date})
        print(f"ETL completed for {run_date}")

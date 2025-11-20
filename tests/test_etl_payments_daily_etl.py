import os
from datetime import date

from sqlalchemy import create_engine, text

from app.main import Base, Doctor, Order, OrderStatus, Payment, PaymentStatus
from etl.payments_daily_etl import run_etl


def test_payments_daily_etl_creates_aggregated_row(tmp_path):
    db_url = f"sqlite:///{tmp_path}/etl_test.db"
    os.environ["DATABASE_URL"] = db_url

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)

    with engine.begin() as conn:
        # create doctor
        conn.execute(
            text(
                "INSERT INTO doctors (id, full_name, email, created_at) "
                "VALUES ('doc1', 'Dr. ETL', 'etl@example.com', CURRENT_TIMESTAMP)"
            )
        )
        # create order
        conn.execute(
            text(
                "INSERT INTO orders (id, doctor_id, total_amount_cents, currency, status, created_at) "
                "VALUES ('ord1', 'doc1', 20000, 'USD', :status, CURRENT_TIMESTAMP)"
            ),
            {"status": OrderStatus.pending.value},
        )
        # create payments: one captured, one blocked for fraud
        conn.execute(
            text(
                "INSERT INTO payments (id, order_id, payment_token_id, amount_cents, status, failure_reason, "
                "provider, provider_payment_id, idempotency_key, fraud_score, fraud_decision, is_fraud_label, created_at) "
                "VALUES ('pay1', 'ord1', 'tok1', 20000, :status, NULL, 'mock', 'gw1', 'k1', 0.1, 'approve', 0, :created_at)"
            ),
            {"status": PaymentStatus.captured.value, "created_at": date.today()},
        )
        conn.execute(
            text(
                "INSERT INTO payments (id, order_id, payment_token_id, amount_cents, status, failure_reason, "
                "provider, provider_payment_id, idempotency_key, fraud_score, fraud_decision, is_fraud_label, created_at) "
                "VALUES ('pay2', 'ord1', 'tok1', 20000, :status, 'fraud_suspected', 'mock', 'gw2', 'k2', 0.95, 'block', 1, :created_at)"
            ),
            {"status": PaymentStatus.failed.value, "created_at": date.today()},
        )

    run_etl(run_date=date.today())

    with engine.begin() as conn:
        row = conn.execute(
            text(
                "SELECT agg_date, doctor_id, total_amount_cents, total_payments, total_blocked_fraud "
                "FROM payments_daily_agg"
            )
        ).fetchone()

    assert row is not None
    assert row.doctor_id == "doc1"
    # two payments of 20000 each
    assert row.total_amount_cents == 40000
    assert row.total_payments == 2
    assert row.total_blocked_fraud == 1

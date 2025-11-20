
## Features

* Doctor onboarding and profile management
* Tokenised card storage (brand, last4, expiry; no raw card data stored)
* Product catalogue (courses, events, materials)
* Orders with multiple line items
* Idempotent payment execution
* Fraud scoring using a Logistic Regression model
* Daily ETL job writing aggregated metrics to `payments_daily_agg`
* Prometheus instrumentation for request counts and latency
* Grafana dashboards
* Test suite covering core payment flows and ETL logic

---
## Running with Docker

To start the application, PostgreSQL, Prometheus, and Grafana together:

```bash
docker compose up --build
```

Service ports:

* API: [http://localhost:8000](http://localhost:8000)
* PostgreSQL: localhost:5432
* Prometheus: [http://localhost:9090](http://localhost:9090)
* Grafana: [http://localhost:3000](http://localhost:3000) (default user/password: admin/admin)

Useful endpoints:

* API documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
* Healthcheck: [http://localhost:8000/health](http://localhost:8000/health)
* Metrics: [http://localhost:8000/metrics](http://localhost:8000/metrics)

---

## Running Locally Without Docker

1. Start PostgreSQL (example using Docker):

   ```bash
   docker run -p 5432:5432 \
     -e POSTGRES_DB=doctor_payments_demo \
     -e POSTGRES_USER=postgres \
     -e POSTGRES_PASSWORD=postgres \
     postgres:16-alpine
   ```

2. Create a virtual environment and install dependencies:

   ```bash
   python -m venv venv
   source venv/bin/activate         # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Set the database connection:

   ```bash
   export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/doctor_payments_demo"
   ```

4. Run the application:

   ```bash
   uvicorn app.main:app --reload
   ```

---

## ETL

The ETL job aggregates daily totals for reporting, including:

* total payments
* total amount
* count of fraud-blocked transactions
* grouped by doctor and date

To run:

```bash
python -m etl.payments_daily_etl
```

The target table is created automatically if it does not exist.

---

## Tests

The project includes a pytest suite. Tests use a temporary SQLite database to validate:

* the full payment flow
* idempotency
* fraud scoring logic
* reporting endpoints
* ETL aggregation

Run all tests:

```bash
pytest
```

---

## Monitoring

Prometheus scrapes the service at `/metrics`, collecting:

* `http_requests_total`
* `http_request_duration_seconds`

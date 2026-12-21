"""Load the cleaned CSV extracts into the MySQL retail star schema."""
from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
BATCH_SIZE = 1000


def database_url() -> str:
    """Build a SQLAlchemy URL from MYSQL_* environment variables."""
    url = os.getenv("MYSQL_URL")
    if url:
        return url
    required = ("MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_HOST", "MYSQL_DATABASE")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError("Missing database environment variables: " + ", ".join(missing))
    port = os.getenv("MYSQL_PORT", "3306")
    return (f"mysql+pymysql://{quote_plus(os.environ['MYSQL_USER'])}:"
            f"{quote_plus(os.environ['MYSQL_PASSWORD'])}@{os.environ['MYSQL_HOST']}:{port}/"
            f"{os.environ['MYSQL_DATABASE']}?charset=utf8mb4")


def records(frame: pd.DataFrame, columns: dict[str, str]) -> list[dict]:
    frame = frame.rename(columns=columns)
    frame = frame.astype(object).where(pd.notna(frame), None)
    return frame.to_dict(orient="records")


def insert_many(conn, statement: str, rows: list[dict]) -> None:
    for start in range(0, len(rows), BATCH_SIZE):
        conn.execute(text(statement), rows[start:start + BATCH_SIZE])


def load() -> None:
    customers = pd.read_csv(DATA / "customers_clean.csv", dtype={"customer_id": str, "Email": "string"})
    products = pd.read_csv(DATA / "products_clean.csv", dtype={"product_id": str})
    stores = pd.read_csv(DATA / "stores_clean.csv", dtype={"store_id": str})
    sales = pd.read_csv(DATA / "sales_clean.csv", dtype={"transaction_id": str, "customer_id": str, "product_id": str, "store_id": str})
    expected = {"customers": (customers, 1000), "products": (products, 200), "stores": (stores, 20), "sales": (sales, 9872)}
    for label, (frame, count) in expected.items():
        if len(frame) != count:
            raise ValueError(f"{label}: expected {count} source rows, found {len(frame)}")
    if sales.duplicated(["transaction_id", "product_id"]).any():
        raise ValueError("Duplicate (transaction_id, product_id) source grain")
    ids = {"customer_id": set(customers.customer_id), "product_id": set(products.product_id), "store_id": set(stores.store_id)}
    for col, valid in ids.items():
        missing = set(sales[col].dropna()) - valid
        if missing:
            raise ValueError(f"Sales reference unknown {col}: {sorted(missing)[:5]}")

    engine = create_engine(database_url(), pool_pre_ping=True)
    try:
        with engine.begin() as conn:
            insert_many(conn, """INSERT INTO dim_customer (customer_id, customer_name, email, city, state, registration_date)
                VALUES (:customer_id, :customer_name, :email, :city, :state, :registration_date)
                ON DUPLICATE KEY UPDATE customer_name=VALUES(customer_name), email=VALUES(email), city=VALUES(city), state=VALUES(state), registration_date=VALUES(registration_date)""",
                records(customers, {"Email":"email", "City":"city", "State":"state"}))
            insert_many(conn, """INSERT INTO dim_product (product_id, product_name, category, unit_price, supplier_name)
                VALUES (:product_id, :product_name, :category, :unit_price, :supplier_name)
                ON DUPLICATE KEY UPDATE product_name=VALUES(product_name), category=VALUES(category), unit_price=VALUES(unit_price), supplier_name=VALUES(supplier_name)""", records(products, {}))
            insert_many(conn, """INSERT INTO dim_store (store_id, store_name, city, state, store_manager)
                VALUES (:store_id, :store_name, :city, :state, :store_manager)
                ON DUPLICATE KEY UPDATE store_name=VALUES(store_name), city=VALUES(city), state=VALUES(state), store_manager=VALUES(store_manager)""", records(stores, {}))

            date_values = pd.to_datetime(sales.transaction_date, errors="raise").drop_duplicates().sort_values()
            date_rows = []
            for value in date_values:
                d = value.date()
                date_rows.append({"date_key": int(d.strftime("%Y%m%d")), "full_date": d,
                    "day_number": d.day, "month_number": d.month, "month_name": d.strftime("%B"),
                    "quarter_number": (d.month - 1) // 3 + 1, "year_number": d.year,
                    "day_name": d.strftime("%A")})
            insert_many(conn, """INSERT INTO dim_date (date_key, full_date, day_number, month_number, month_name, quarter_number, year_number, day_name)
                VALUES (:date_key, :full_date, :day_number, :month_number, :month_name, :quarter_number, :year_number, :day_name)
                ON DUPLICATE KEY UPDATE full_date=VALUES(full_date), day_number=VALUES(day_number), month_number=VALUES(month_number), month_name=VALUES(month_name), quarter_number=VALUES(quarter_number), year_number=VALUES(year_number), day_name=VALUES(day_name)""", date_rows)

            # Replace the snapshot as a unit; rollback restores the previous fact set on any failure.
            conn.execute(text("DELETE FROM fact_sales"))
            insert_many(conn, """INSERT INTO fact_sales
                (transaction_id, customer_key, product_key, store_key, date_key, quantity, unit_price, discount, gross_sales, net_sales, payment_mode)
                SELECT :transaction_id, c.customer_key, p.product_key, st.store_key, d.date_key,
                    :quantity, :unit_price, :discount, :gross_sales, :net_sales, :payment_mode
                FROM dim_customer c JOIN dim_product p JOIN dim_store st JOIN dim_date d
                WHERE c.customer_id=:customer_id AND p.product_id=:product_id AND st.store_id=:store_id AND d.full_date=:transaction_date""",
                records(sales, {}))
            actual = conn.execute(text("SELECT COUNT(*) FROM fact_sales")).scalar_one()
            if actual != 9872:
                raise ValueError(f"Loaded {actual} fact rows; expected 9872")
            totals = conn.execute(text("SELECT SUM(gross_sales), SUM(discount), SUM(net_sales) FROM fact_sales")).one()
            expected_totals = ("419532288.88", "41808567.58", "377723721.30")
            if tuple(f"{value:.2f}" for value in totals) != expected_totals:
                raise ValueError(f"Loaded financial totals differ from source references: {totals}")
    finally:
        engine.dispose()
    print("Warehouse load committed: dimensions upserted, 9872 fact rows, financial totals reconciled.")


if __name__ == "__main__":
    load()

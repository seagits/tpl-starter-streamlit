"""Where the dashboard's orders come from. Replace load_orders() with your own data source."""

import os
import random
from datetime import date, timedelta

import pandas as pd
import psycopg

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
SOURCE = "Postgres" if DATABASE_URL else "Sample data"

COLUMNS = ["order_id", "order_date", "customer", "region", "product", "revenue"]
REGIONS = {"North America": 1.0, "Europe": 0.7, "Asia Pacific": 0.45}
PRODUCTS = {"Desk lamp": 48, "Office chair": 210, "Standing desk": 460, "Monitor arm": 95, "Keyboard": 120}
CUSTOMERS = ["Birch & Co", "Harbor Studio", "Juniper Labs", "Maple Works", "Orchard Media", "Summit Foods"]

SCHEMA = """
CREATE TABLE demo_orders (
    order_id   INTEGER PRIMARY KEY,
    order_date DATE NOT NULL,
    customer   TEXT NOT NULL,
    region     TEXT NOT NULL,
    product    TEXT NOT NULL,
    revenue    NUMERIC(12, 2) NOT NULL
)
"""


def sample_orders(days: int = 728) -> list[tuple]:
    """Made-up orders for the last two years. The same seed gives the same orders every time."""
    rng = random.Random(7)
    start = date.today() - timedelta(days=days - 1)
    rows = []
    for day in range(days):
        growth = 1 + 0.6 * day / days
        for _ in range(rng.randint(3, 6)):
            region = rng.choices(list(REGIONS), weights=list(REGIONS.values()))[0]
            product = rng.choice(list(PRODUCTS))
            revenue = round(PRODUCTS[product] * rng.randint(1, 5) * growth, 2)
            rows.append(
                (1001 + len(rows), start + timedelta(days=day), rng.choice(CUSTOMERS), region, product, revenue)
            )
    return rows


def _load_from_postgres() -> list[tuple]:
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        conn.execute("SET statement_timeout = '10s'")
        # The lock stops two replicas from creating the table at the same moment.
        conn.execute("SELECT pg_advisory_xact_lock(724002)")
        if conn.execute("SELECT to_regclass('demo_orders')").fetchone()[0] is None:
            conn.execute(SCHEMA)
            with conn.cursor().copy(f"COPY demo_orders ({', '.join(COLUMNS)}) FROM STDIN") as copy:
                for row in sample_orders():
                    copy.write_row(row)
        return conn.execute(f"SELECT {', '.join(COLUMNS)} FROM demo_orders").fetchall()


def load_orders() -> pd.DataFrame:
    rows = _load_from_postgres() if DATABASE_URL else sample_orders()
    orders = pd.DataFrame(rows, columns=COLUMNS)
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    orders["revenue"] = orders["revenue"].astype(float)
    return orders.sort_values(["order_date", "order_id"], ascending=False, ignore_index=True)

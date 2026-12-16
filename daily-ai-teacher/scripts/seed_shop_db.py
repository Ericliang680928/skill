#!/usr/bin/env python3
"""Create a small, deterministic e-commerce SQLite database for SQL practice.

    python3 seed_shop_db.py [-o shop.db] [--orders 2000] [--bulk 0]

Tables: customers, products, orders, order_items.
Deliberately includes customers with no orders (LEFT JOIN practice), NULL
phone numbers, and a few cancelled orders. `--bulk N` also adds a `events`
table with N rows and no index, for the index/EXPLAIN lesson.
"""
import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE customers (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  city TEXT NOT NULL,
  phone TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE products (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  category TEXT NOT NULL,
  price REAL NOT NULL CHECK (price >= 0)
);
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  ordered_at TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('paid', 'shipped', 'cancelled'))
);
CREATE TABLE order_items (
  order_id INTEGER NOT NULL REFERENCES orders(id),
  product_id INTEGER NOT NULL REFERENCES products(id),
  quantity INTEGER NOT NULL CHECK (quantity > 0),
  unit_price REAL NOT NULL,
  PRIMARY KEY (order_id, product_id)
);
"""

CITIES = ["台北", "新北", "桃園", "台中", "台南", "高雄", "新竹", "苗栗"]
SURNAMES = ["王", "李", "張", "劉", "陳", "楊", "黃", "趙", "吳", "周"]
GIVEN = ["小明", "雅婷", "志豪", "怡君", "家豪", "淑芬", "建宏", "佳穎", "宗翰", "美玲"]
PRODUCTS = [
    ("機械鍵盤", "3C", 2490), ("無線滑鼠", "3C", 790), ("藍牙耳機", "3C", 1890),
    ("行動電源", "3C", 990), ("USB-C 傳輸線", "3C", 290),
    ("咖啡豆 500g", "食品", 520), ("燕麥片", "食品", 180), ("堅果綜合包", "食品", 320),
    ("茶葉禮盒", "食品", 880), ("黑巧克力", "食品", 150),
    ("瑜珈墊", "運動", 650), ("啞鈴組", "運動", 1480), ("運動水壺", "運動", 420),
    ("跳繩", "運動", 250), ("運動毛巾", "運動", 180),
    ("筆記本三入", "文具", 210), ("鋼筆", "文具", 560), ("便利貼組", "文具", 90),
    ("桌上型檯燈", "居家", 1280), ("收納箱", "居家", 360),
]


def build(path: Path, n_orders: int, bulk: int, seed: int = 42) -> None:
    rnd = random.Random(seed)
    if path.exists():
        path.unlink()
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)

    base = date(2024, 1, 1)
    customers = []
    for i in range(1, 121):
        name = rnd.choice(SURNAMES) + rnd.choice(GIVEN)
        phone = None if rnd.random() < 0.2 else f"09{rnd.randint(10000000, 99999999)}"
        created = base + timedelta(days=rnd.randint(0, 200))
        customers.append((i, name, f"user{i}@example.com", rnd.choice(CITIES), phone, created.isoformat()))
    db.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?)", customers)

    db.executemany(
        "INSERT INTO products (name, category, price) VALUES (?,?,?)", PRODUCTS
    )

    # The last 15 customers never order, so LEFT JOIN lessons have something to find.
    active_ids = list(range(1, 106))
    for oid in range(1, n_orders + 1):
        cid = rnd.choice(active_ids)
        when = base + timedelta(days=rnd.randint(30, 700))
        status = rnd.choices(["paid", "shipped", "cancelled"], [3, 6, 1])[0]
        db.execute("INSERT INTO orders VALUES (?,?,?,?)", (oid, cid, when.isoformat(), status))
        for pid in rnd.sample(range(1, len(PRODUCTS) + 1), rnd.randint(1, 4)):
            price = PRODUCTS[pid - 1][2]
            db.execute("INSERT INTO order_items VALUES (?,?,?,?)", (oid, pid, rnd.randint(1, 3), price))

    if bulk:
        db.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, user_id INTEGER, kind TEXT, created_at TEXT)")
        kinds = ["view", "click", "purchase", "refund"]
        db.executemany(
            "INSERT INTO events VALUES (?,?,?,?)",
            ((i, rnd.randint(1, 5000), rnd.choice(kinds),
              (base + timedelta(days=rnd.randint(0, 700))).isoformat()) for i in range(1, bulk + 1)),
        )
    db.commit()
    db.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--output", default="shop.db")
    ap.add_argument("--orders", type=int, default=2000)
    ap.add_argument("--bulk", type=int, default=0, help="額外建立 events 表（無索引）的筆數，索引課使用，例如 100000")
    a = ap.parse_args()
    build(Path(a.output), a.orders, a.bulk)
    db = sqlite3.connect(a.output)
    for t in ("customers", "products", "orders", "order_items") + (("events",) if a.bulk else ()):
        print(f"{t}: {db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]} rows")
    print(f"wrote {a.output}")


if __name__ == "__main__":
    main()

import os
import sqlite3
from datetime import date
from typing import Iterable, Optional

DB_PATH = "queseria.db"

PRODUCTS = [
    ("Fresco", "kg"),
    ("Oreado", "kg"),
    ("Seco", "kg"),
    ("Panela", "piece"),
]

DEFAULT_EXPENSE_CATEGORIES = [
    ("General", "daily"),
]


def db_connect(path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table})")
    return {row["name"] for row in cur.fetchall()}


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
    return cur.fetchone() is not None


def _add_column_if_missing(conn: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
    cols = _table_columns(conn, table)
    if column not in cols:
        cur = conn.cursor()
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {ddl}")
        conn.commit()


def init_db(path: str = DB_PATH) -> None:
    conn = db_connect(path)
    cur = conn.cursor()

    cur.execute("PRAGMA foreign_keys = ON;")

    # App settings
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS app_settings (
          key TEXT PRIMARY KEY,
          value TEXT NOT NULL
        );
        """
    )

    # Core tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stores (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL UNIQUE,
          address TEXT,
          active INTEGER NOT NULL DEFAULT 1
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS products (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL UNIQUE,
          unit TEXT NOT NULL CHECK(unit IN ('kg','piece')),
          active INTEGER NOT NULL DEFAULT 1
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS product_prices (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          product_id INTEGER NOT NULL,
          price REAL NOT NULL,
          valid_from TEXT NOT NULL,
          valid_to TEXT NULL,
          FOREIGN KEY(product_id) REFERENCES products(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS suppliers (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL UNIQUE,
          active INTEGER NOT NULL DEFAULT 1
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_categories (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL UNIQUE,
          default_frequency TEXT NOT NULL DEFAULT 'daily',
          active INTEGER NOT NULL DEFAULT 1
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS day_log (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          date TEXT NOT NULL UNIQUE,
          liters_fresh REAL NULL,
          liters_powder_equiv REAL NULL,
          notes TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS production (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          day_id INTEGER NOT NULL,
          product_id INTEGER NOT NULL,
          qty REAL NOT NULL,
          avg_piece_weight REAL NULL,
          notes TEXT,
          FOREIGN KEY(day_id) REFERENCES day_log(id),
          FOREIGN KEY(product_id) REFERENCES products(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS store_sales (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          day_id INTEGER NOT NULL,
          store_id INTEGER NOT NULL,
          product_id INTEGER NOT NULL,
          qty_sold REAL NOT NULL,
          unit_price REAL NOT NULL,
          is_credit INTEGER NOT NULL DEFAULT 0,
          credit_status TEXT NULL CHECK(credit_status IN ('open','paid','canceled')),
          paid_date TEXT NULL,
          notes TEXT,
          capture_mode TEXT NOT NULL DEFAULT 'live',
          source_note TEXT NULL,
          FOREIGN KEY(day_id) REFERENCES day_log(id),
          FOREIGN KEY(store_id) REFERENCES stores(id),
          FOREIGN KEY(product_id) REFERENCES products(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS credit_payments (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          store_sale_id INTEGER NOT NULL,
          date TEXT NOT NULL,
          amount REAL NOT NULL,
          notes TEXT,
          FOREIGN KEY(store_sale_id) REFERENCES store_sales(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS store_returns (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          day_id INTEGER NOT NULL,
          store_id INTEGER NOT NULL,
          product_id INTEGER NOT NULL,
          qty_returned REAL NOT NULL,
          notes TEXT,
          FOREIGN KEY(day_id) REFERENCES day_log(id),
          FOREIGN KEY(store_id) REFERENCES stores(id),
          FOREIGN KEY(product_id) REFERENCES products(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS transformations (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          day_id INTEGER NOT NULL,
          from_product_id INTEGER NOT NULL,
          from_qty REAL NOT NULL,
          to_product_id INTEGER NOT NULL,
          to_qty REAL NOT NULL,
          process_cost REAL NULL,
          days_in_salt INTEGER NULL,
          notes TEXT,
          FOREIGN KEY(day_id) REFERENCES day_log(id),
          FOREIGN KEY(from_product_id) REFERENCES products(id),
          FOREIGN KEY(to_product_id) REFERENCES products(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS waste_merma (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          day_id INTEGER NOT NULL,
          product_id INTEGER NOT NULL,
          qty_lost REAL NOT NULL,
          reason TEXT,
          notes TEXT,
          FOREIGN KEY(day_id) REFERENCES day_log(id),
          FOREIGN KEY(product_id) REFERENCES products(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          date TEXT NOT NULL,
          category_id INTEGER NOT NULL,
          amount REAL NOT NULL,
          vendor TEXT,
          store_id INTEGER NULL,
          notes TEXT,
          FOREIGN KEY(category_id) REFERENCES expense_categories(id),
          FOREIGN KEY(store_id) REFERENCES stores(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS milk_deliveries (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          date TEXT NOT NULL,
          supplier_id INTEGER NOT NULL,
          liters REAL NOT NULL,
          unit_price REAL NOT NULL,
          total_amount REAL NOT NULL,
          notes TEXT,
          FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS supplier_payments (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          date TEXT NOT NULL,
          supplier_id INTEGER NOT NULL,
          amount REAL NOT NULL,
          notes TEXT,
          FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
        );
        """
    )

    conn.commit()

    # Migrations for existing DBs
    if _table_exists(conn, "day_log"):
        _add_column_if_missing(conn, "day_log", "liters_fresh", "liters_fresh REAL NULL")
        _add_column_if_missing(conn, "day_log", "liters_powder_equiv", "liters_powder_equiv REAL NULL")

    if _table_exists(conn, "store_sales"):
        _add_column_if_missing(conn, "store_sales", "capture_mode", "capture_mode TEXT NOT NULL DEFAULT 'live'")
        _add_column_if_missing(conn, "store_sales", "source_note", "source_note TEXT NULL")
        _add_column_if_missing(conn, "store_sales", "is_credit", "is_credit INTEGER NOT NULL DEFAULT 0")
        _add_column_if_missing(conn, "store_sales", "credit_status", "credit_status TEXT NULL")
        _add_column_if_missing(conn, "store_sales", "paid_date", "paid_date TEXT NULL")
        _add_column_if_missing(conn, "store_sales", "notes", "notes TEXT")

    # Seed products
    cur.execute("SELECT COUNT(*) AS c FROM products;")
    if cur.fetchone()["c"] == 0:
        for name, unit in PRODUCTS:
            cur.execute("INSERT INTO products(name, unit) VALUES(?,?)", (name, unit))
        conn.commit()

    # Seed base prices if none
    cur.execute("SELECT COUNT(*) AS c FROM product_prices;")
    if cur.fetchone()["c"] == 0:
        today = date.today().isoformat()
        price_map = {"Fresco": 115, "Oreado": 130, "Seco": 150, "Panela": 50}
        cur.execute("SELECT id, name FROM products;")
        for r in cur.fetchall():
            cur.execute(
                "INSERT INTO product_prices(product_id, price, valid_from, valid_to) VALUES(?,?,?,NULL)",
                (r["id"], float(price_map.get(r["name"], 0)), today),
            )
        conn.commit()

    # Seed expense categories if none
    cur.execute("SELECT COUNT(*) AS c FROM expense_categories;")
    if cur.fetchone()["c"] == 0:
        for name, freq in DEFAULT_EXPENSE_CATEGORIES:
            cur.execute(
                "INSERT INTO expense_categories(name, default_frequency) VALUES(?,?)",
                (name, freq),
            )
        conn.commit()

    conn.close()


def get_or_create_day(conn: sqlite3.Connection, day_str: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM day_log WHERE date=?", (day_str,))
    row = cur.fetchone()
    if row:
        return row["id"]
    cur.execute("INSERT INTO day_log(date) VALUES(?)", (day_str,))
    conn.commit()
    return cur.lastrowid


def today_str() -> str:
    return date.today().isoformat()


def rows_to_dicts(rows: Iterable[sqlite3.Row]) -> list[dict]:
    return [dict(r) for r in rows]


def execute_many(conn: sqlite3.Connection, sql: str, params: Iterable[tuple]) -> None:
    cur = conn.cursor()
    cur.executemany(sql, params)
    conn.commit()


def get_setting(conn: sqlite3.Connection, key: str, default: Optional[str] = None) -> Optional[str]:
    cur = conn.cursor()
    cur.execute("SELECT value FROM app_settings WHERE key=?", (key,))
    row = cur.fetchone()
    return row["value"] if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO app_settings(key, value) VALUES(?, ?)
        ON CONFLICT(key) DO UPDATE SET value=excluded.value;
        """,
        (key, value),
    )
    conn.commit()

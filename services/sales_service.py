from __future__ import annotations

import sqlite3
from datetime import date
from typing import Iterable

from db import get_or_create_day


def list_stores(conn: sqlite3.Connection, active_only: bool = True):
    cur = conn.cursor()
    if active_only:
        cur.execute("SELECT id, name FROM stores WHERE active=1 ORDER BY name;")
    else:
        cur.execute("SELECT id, name, active FROM stores ORDER BY name;")
    return cur.fetchall()


def add_store(conn: sqlite3.Connection, name: str, address: str | None = None):
    cur = conn.cursor()
    cur.execute("INSERT INTO stores(name, address) VALUES(?,?)", (name.strip(), address))
    conn.commit()


def update_store_active(conn: sqlite3.Connection, store_id: int, active: bool):
    cur = conn.cursor()
    cur.execute("UPDATE stores SET active=? WHERE id=?", (1 if active else 0, store_id))
    conn.commit()


def list_products_with_price(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT p.id, p.name, p.unit, pr.price
        FROM products p
        JOIN product_prices pr ON pr.product_id = p.id
        WHERE p.active=1 AND pr.valid_to IS NULL
        ORDER BY p.id;
        """
    )
    return cur.fetchall()


def list_products_all(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("SELECT id, name, unit, active FROM products ORDER BY id;")
    return cur.fetchall()


def set_product_active(conn: sqlite3.Connection, product_id: int, active: bool):
    cur = conn.cursor()
    cur.execute("UPDATE products SET active=? WHERE id=?", (1 if active else 0, product_id))
    conn.commit()


def update_product_unit(conn: sqlite3.Connection, product_id: int, unit: str):
    cur = conn.cursor()
    cur.execute("UPDATE products SET unit=? WHERE id=?", (unit, product_id))
    conn.commit()


def set_price(conn: sqlite3.Connection, product_id: int, new_price: float, valid_from: str | None = None):
    if valid_from is None:
        valid_from = date.today().isoformat()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE product_prices
        SET valid_to=?
        WHERE product_id=? AND valid_to IS NULL
        """,
        (valid_from, product_id),
    )
    cur.execute(
        "INSERT INTO product_prices(product_id, price, valid_from, valid_to) VALUES(?,?,?,NULL)",
        (product_id, float(new_price), valid_from),
    )
    conn.commit()


def insert_sale(
    conn: sqlite3.Connection,
    day_id: int,
    store_id: int,
    product_id: int,
    qty: float,
    unit_price: float,
    capture_mode: str,
    is_credit: bool,
    source_note: str | None,
    notes: str | None,
):
    cur = conn.cursor()
    credit_int = 1 if is_credit else 0
    credit_status = "open" if is_credit else None
    cur.execute(
        """
        INSERT INTO store_sales(day_id, store_id, product_id, qty_sold, unit_price,
                                is_credit, credit_status, notes, capture_mode, source_note)
        VALUES(?,?,?,?,?,?,?,?,?,?)
        """,
        (
            day_id,
            store_id,
            product_id,
            float(qty),
            float(unit_price),
            credit_int,
            credit_status,
            notes,
            capture_mode,
            source_note,
        ),
    )
    conn.commit()


def get_sales_for_day(conn: sqlite3.Connection, day_id: int):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ss.id, s.name AS store, p.name AS product, p.unit,
               ss.qty_sold, ss.unit_price,
               (ss.qty_sold*ss.unit_price) AS total,
               ss.capture_mode, ss.is_credit, ss.source_note, ss.notes
        FROM store_sales ss
        JOIN stores s ON s.id = ss.store_id
        JOIN products p ON p.id = ss.product_id
        WHERE ss.day_id=?
        ORDER BY s.name, p.name;
        """,
        (day_id,),
    )
    return cur.fetchall()


def get_sales_range(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT dl.date, s.name AS store, p.name AS product, p.unit,
               ss.qty_sold, ss.unit_price,
               (ss.qty_sold*ss.unit_price) AS total,
               ss.capture_mode, ss.is_credit, ss.source_note, ss.notes
        FROM store_sales ss
        JOIN day_log dl ON dl.id = ss.day_id
        JOIN stores s ON s.id = ss.store_id
        JOIN products p ON p.id = ss.product_id
        WHERE dl.date BETWEEN ? AND ?
        ORDER BY dl.date, s.name, p.name;
        """,
        (start_date, end_date),
    )
    return cur.fetchall()


def add_return(conn: sqlite3.Connection, day_id: int, store_id: int, product_id: int, qty: float, notes: str | None):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO store_returns(day_id, store_id, product_id, qty_returned, notes) VALUES(?,?,?,?,?)",
        (day_id, store_id, product_id, float(qty), notes),
    )
    conn.commit()


def get_returns_for_day(conn: sqlite3.Connection, day_id: int):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT sr.id, s.name AS store, p.name AS product, p.unit,
               sr.qty_returned, sr.notes
        FROM store_returns sr
        JOIN stores s ON s.id = sr.store_id
        JOIN products p ON p.id = sr.product_id
        WHERE sr.day_id=?
        ORDER BY s.name, p.name;
        """,
        (day_id,),
    )
    return cur.fetchall()


def get_returns_range(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT dl.date, s.name AS store, p.name AS product, p.unit,
               sr.qty_returned, sr.notes
        FROM store_returns sr
        JOIN day_log dl ON dl.id = sr.day_id
        JOIN stores s ON s.id = sr.store_id
        JOIN products p ON p.id = sr.product_id
        WHERE dl.date BETWEEN ? AND ?
        ORDER BY dl.date, s.name, p.name;
        """,
        (start_date, end_date),
    )
    return cur.fetchall()

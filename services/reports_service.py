from __future__ import annotations

import sqlite3


def totals_sales_range(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(ss.qty_sold * ss.unit_price),0) AS total
        FROM store_sales ss
        JOIN day_log dl ON dl.id = ss.day_id
        WHERE dl.date BETWEEN ? AND ?;
        """,
        (start_date, end_date),
    )
    return float(cur.fetchone()["total"] or 0)


def totals_expenses_range(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        "SELECT COALESCE(SUM(amount),0) AS total FROM expenses WHERE date BETWEEN ? AND ?",
        (start_date, end_date),
    )
    return float(cur.fetchone()["total"] or 0)


def totals_merma_range(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT p.unit, COALESCE(SUM(w.qty_lost),0) AS qty
        FROM waste_merma w
        JOIN day_log dl ON dl.id = w.day_id
        JOIN products p ON p.id = w.product_id
        WHERE dl.date BETWEEN ? AND ?
        GROUP BY p.unit
        """,
        (start_date, end_date),
    )
    return cur.fetchall()


def totals_supplier_debt(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(d.total_amount),0) - COALESCE(SUM(p.amount),0) AS debt
        FROM suppliers s
        LEFT JOIN milk_deliveries d ON d.supplier_id = s.id
        LEFT JOIN supplier_payments p ON p.supplier_id = s.id
        WHERE s.active=1
        """
    )
    return float(cur.fetchone()["debt"] or 0)


def totals_milk_cost_range(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        "SELECT COALESCE(SUM(total_amount),0) AS total FROM milk_deliveries WHERE date BETWEEN ? AND ?",
        (start_date, end_date),
    )
    return float(cur.fetchone()["total"] or 0)


def top_stores_by_sales(conn: sqlite3.Connection, start_date: str, end_date: str, limit: int = 10):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT s.name AS store, COALESCE(SUM(ss.qty_sold * ss.unit_price),0) AS total
        FROM store_sales ss
        JOIN day_log dl ON dl.id = ss.day_id
        JOIN stores s ON s.id = ss.store_id
        WHERE dl.date BETWEEN ? AND ?
        GROUP BY s.name
        ORDER BY total DESC
        LIMIT ?;
        """,
        (start_date, end_date, limit),
    )
    return cur.fetchall()


def top_products_by_sales(conn: sqlite3.Connection, start_date: str, end_date: str, limit: int = 10):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT p.name AS product, p.unit, COALESCE(SUM(ss.qty_sold),0) AS qty,
               COALESCE(SUM(ss.qty_sold * ss.unit_price),0) AS total
        FROM store_sales ss
        JOIN day_log dl ON dl.id = ss.day_id
        JOIN products p ON p.id = ss.product_id
        WHERE dl.date BETWEEN ? AND ?
        GROUP BY p.name, p.unit
        ORDER BY total DESC
        LIMIT ?;
        """,
        (start_date, end_date, limit),
    )
    return cur.fetchall()

from __future__ import annotations

import sqlite3


def list_suppliers(conn: sqlite3.Connection, active_only: bool = True):
    cur = conn.cursor()
    if active_only:
        cur.execute("SELECT id, name FROM suppliers WHERE active=1 ORDER BY name;")
    else:
        cur.execute("SELECT id, name, active FROM suppliers ORDER BY name;")
    return cur.fetchall()


def add_supplier(conn: sqlite3.Connection, name: str):
    cur = conn.cursor()
    cur.execute("INSERT INTO suppliers(name) VALUES(?)", (name.strip(),))
    conn.commit()


def set_supplier_active(conn: sqlite3.Connection, supplier_id: int, active: bool):
    cur = conn.cursor()
    cur.execute("UPDATE suppliers SET active=? WHERE id=?", (1 if active else 0, supplier_id))
    conn.commit()


def add_delivery(
    conn: sqlite3.Connection,
    date_str: str,
    supplier_id: int,
    liters: float,
    unit_price: float,
    total_amount: float,
    notes: str | None,
):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO milk_deliveries(date, supplier_id, liters, unit_price, total_amount, notes) VALUES(?,?,?,?,?,?)",
        (date_str, supplier_id, float(liters), float(unit_price), float(total_amount), notes),
    )
    conn.commit()


def list_deliveries_range(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT d.id, d.date, s.name AS supplier, d.liters, d.unit_price, d.total_amount, d.notes
        FROM milk_deliveries d
        JOIN suppliers s ON s.id = d.supplier_id
        WHERE d.date BETWEEN ? AND ?
        ORDER BY d.date DESC, d.id DESC;
        """,
        (start_date, end_date),
    )
    return cur.fetchall()


def add_payment(conn: sqlite3.Connection, date_str: str, supplier_id: int, amount: float, notes: str | None):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO supplier_payments(date, supplier_id, amount, notes) VALUES(?,?,?,?)",
        (date_str, supplier_id, float(amount), notes),
    )
    conn.commit()


def list_payments_range(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT p.id, p.date, s.name AS supplier, p.amount, p.notes
        FROM supplier_payments p
        JOIN suppliers s ON s.id = p.supplier_id
        WHERE p.date BETWEEN ? AND ?
        ORDER BY p.date DESC, p.id DESC;
        """,
        (start_date, end_date),
    )
    return cur.fetchall()


def supplier_balances(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT s.id, s.name,
               COALESCE(SUM(d.total_amount),0) AS deliveries_total,
               COALESCE(SUM(p.amount),0) AS payments_total,
               COALESCE(SUM(d.total_amount),0) - COALESCE(SUM(p.amount),0) AS balance
        FROM suppliers s
        LEFT JOIN milk_deliveries d ON d.supplier_id = s.id
        LEFT JOIN supplier_payments p ON p.supplier_id = s.id
        WHERE s.active=1
        GROUP BY s.id, s.name
        ORDER BY s.name;
        """
    )
    return cur.fetchall()

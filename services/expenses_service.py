from __future__ import annotations

import sqlite3


def list_categories(conn: sqlite3.Connection, active_only: bool = True):
    cur = conn.cursor()
    if active_only:
        cur.execute("SELECT id, name, default_frequency FROM expense_categories WHERE active=1 ORDER BY name;")
    else:
        cur.execute("SELECT id, name, default_frequency, active FROM expense_categories ORDER BY name;")
    return cur.fetchall()


def add_category(conn: sqlite3.Connection, name: str, default_frequency: str):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO expense_categories(name, default_frequency) VALUES(?,?)",
        (name.strip(), default_frequency),
    )
    conn.commit()


def set_category_active(conn: sqlite3.Connection, category_id: int, active: bool):
    cur = conn.cursor()
    cur.execute("UPDATE expense_categories SET active=? WHERE id=?", (1 if active else 0, category_id))
    conn.commit()


def add_expense(
    conn: sqlite3.Connection,
    date_str: str,
    category_id: int,
    amount: float,
    vendor: str | None,
    store_id: int | None,
    notes: str | None,
):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO expenses(date, category_id, amount, vendor, store_id, notes) VALUES(?,?,?,?,?,?)",
        (date_str, category_id, float(amount), vendor, store_id, notes),
    )
    conn.commit()


def list_expenses_range(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT e.id, e.date, c.name AS category, e.amount, e.vendor, s.name AS store, e.notes
        FROM expenses e
        JOIN expense_categories c ON c.id = e.category_id
        LEFT JOIN stores s ON s.id = e.store_id
        WHERE e.date BETWEEN ? AND ?
        ORDER BY e.date DESC, e.id DESC;
        """,
        (start_date, end_date),
    )
    return cur.fetchall()


def expense_summary_by_category(conn: sqlite3.Connection, start_date: str, end_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.name AS category, SUM(e.amount) AS total
        FROM expenses e
        JOIN expense_categories c ON c.id = e.category_id
        WHERE e.date BETWEEN ? AND ?
        GROUP BY c.name
        ORDER BY total DESC;
        """,
        (start_date, end_date),
    )
    return cur.fetchall()

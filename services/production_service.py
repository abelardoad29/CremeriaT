from __future__ import annotations

import sqlite3

from db import get_or_create_day


def upsert_day_log(conn: sqlite3.Connection, day_str: str, liters_fresh: float | None, liters_powder_equiv: float | None, notes: str | None):
    day_id = get_or_create_day(conn, day_str)
    cur = conn.cursor()
    cur.execute(
        "UPDATE day_log SET liters_fresh=?, liters_powder_equiv=?, notes=? WHERE id=?",
        (liters_fresh, liters_powder_equiv, notes, day_id),
    )
    conn.commit()
    return day_id


def get_day_log(conn: sqlite3.Connection, day_str: str):
    cur = conn.cursor()
    cur.execute("SELECT * FROM day_log WHERE date=?", (day_str,))
    return cur.fetchone()


def add_production(conn: sqlite3.Connection, day_id: int, product_id: int, qty: float, avg_piece_weight: float | None, notes: str | None):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO production(day_id, product_id, qty, avg_piece_weight, notes) VALUES(?,?,?,?,?)",
        (day_id, product_id, float(qty), avg_piece_weight, notes),
    )
    conn.commit()


def list_production_for_day(conn: sqlite3.Connection, day_id: int):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT pr.id, p.name AS product, p.unit, pr.qty, pr.avg_piece_weight, pr.notes
        FROM production pr
        JOIN products p ON p.id = pr.product_id
        WHERE pr.day_id=?
        ORDER BY p.name;
        """,
        (day_id,),
    )
    return cur.fetchall()


def add_transformation(
    conn: sqlite3.Connection,
    day_id: int,
    from_product_id: int,
    from_qty: float,
    to_product_id: int,
    to_qty: float,
    process_cost: float | None,
    days_in_salt: int | None,
    notes: str | None,
):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO transformations(day_id, from_product_id, from_qty, to_product_id, to_qty, process_cost, days_in_salt, notes)
        VALUES(?,?,?,?,?,?,?,?)
        """,
        (day_id, from_product_id, float(from_qty), to_product_id, float(to_qty), process_cost, days_in_salt, notes),
    )
    conn.commit()


def list_transformations_for_day(conn: sqlite3.Connection, day_id: int):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT t.id, p1.name AS from_product, t.from_qty,
               p2.name AS to_product, t.to_qty,
               t.process_cost, t.days_in_salt, t.notes
        FROM transformations t
        JOIN products p1 ON p1.id = t.from_product_id
        JOIN products p2 ON p2.id = t.to_product_id
        WHERE t.day_id=?
        ORDER BY t.id DESC;
        """,
        (day_id,),
    )
    return cur.fetchall()


def add_merma(conn: sqlite3.Connection, day_id: int, product_id: int, qty: float, reason: str | None, notes: str | None):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO waste_merma(day_id, product_id, qty_lost, reason, notes) VALUES(?,?,?,?,?)",
        (day_id, product_id, float(qty), reason, notes),
    )
    conn.commit()


def list_merma_for_day(conn: sqlite3.Connection, day_id: int):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT w.id, p.name AS product, p.unit, w.qty_lost, w.reason, w.notes
        FROM waste_merma w
        JOIN products p ON p.id = w.product_id
        WHERE w.day_id=?
        ORDER BY p.name;
        """,
        (day_id,),
    )
    return cur.fetchall()

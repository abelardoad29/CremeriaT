from __future__ import annotations

import sqlite3
from openpyxl import Workbook


def export_sales_day(conn: sqlite3.Connection, day_str: str, out_path: str):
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
        WHERE dl.date=?
        ORDER BY s.name, p.name;
        """,
        (day_str,),
    )
    rows = cur.fetchall()

    cur.execute(
        """
        SELECT dl.date, s.name AS store, p.name AS product, p.unit,
               sr.qty_returned, sr.notes
        FROM store_returns sr
        JOIN day_log dl ON dl.id = sr.day_id
        JOIN stores s ON s.id = sr.store_id
        JOIN products p ON p.id = sr.product_id
        WHERE dl.date=?
        ORDER BY s.name, p.name;
        """,
        (day_str,),
    )
    returns = cur.fetchall()

    wb = Workbook()

    ws = wb.active
    ws.title = "Ventas_detalle"
    ws.append(["Fecha", "Tienda", "Producto", "Unidad", "Cantidad", "Precio", "Total", "Modo", "Fiado", "Nota/Folio", "Observaciones"])
    for r in rows:
        ws.append(
            [
                r["date"],
                r["store"],
                r["product"],
                r["unit"],
                float(r["qty_sold"]),
                float(r["unit_price"]),
                float(r["total"]),
                r["capture_mode"],
                "SI" if r["is_credit"] == 1 else "NO",
                r["source_note"] or "",
                r["notes"] or "",
            ]
        )

    ws_ret = wb.create_sheet("Devoluciones")
    ws_ret.append(["Fecha", "Tienda", "Producto", "Unidad", "Cantidad", "Notas"])
    for r in returns:
        ws_ret.append([r["date"], r["store"], r["product"], r["unit"], float(r["qty_returned"]), r["notes"] or ""])

    ws2 = wb.create_sheet("Resumen_tienda")
    ws2.append(["Tienda", "Total $"])
    totals_by_store = {}
    for r in rows:
        totals_by_store.setdefault(r["store"], 0.0)
        totals_by_store[r["store"]] += float(r["total"])
    for store, tot in sorted(totals_by_store.items()):
        ws2.append([store, tot])

    ws3 = wb.create_sheet("Resumen_producto")
    ws3.append(["Producto", "Unidad", "Cantidad total", "Total $"])
    totals_by_product = {}
    for r in rows:
        key = (r["product"], r["unit"])
        if key not in totals_by_product:
            totals_by_product[key] = {"qty": 0.0, "total": 0.0}
        totals_by_product[key]["qty"] += float(r["qty_sold"])
        totals_by_product[key]["total"] += float(r["total"])
    for (prod, unit), agg in sorted(totals_by_product.items()):
        ws3.append([prod, unit, agg["qty"], agg["total"]])

    wb.save(out_path)


def export_range(conn: sqlite3.Connection, start_date: str, end_date: str, out_path: str):
    cur = conn.cursor()
    wb = Workbook()

    def add_sheet(title: str, headers: list[str], rows: list[sqlite3.Row]):
        ws = wb.create_sheet(title)
        ws.append(headers)
        for r in rows:
            ws.append(list(r))

    ws0 = wb.active
    ws0.title = "Ventas_detalle"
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
    ws0.append(["Fecha", "Tienda", "Producto", "Unidad", "Cantidad", "Precio", "Total", "Modo", "Fiado", "Nota/Folio", "Observaciones"])
    for r in cur.fetchall():
        ws0.append(
            [
                r["date"],
                r["store"],
                r["product"],
                r["unit"],
                float(r["qty_sold"]),
                float(r["unit_price"]),
                float(r["total"]),
                r["capture_mode"],
                "SI" if r["is_credit"] == 1 else "NO",
                r["source_note"] or "",
                r["notes"] or "",
            ]
        )

    # Resumen tienda
    cur.execute(
        """
        SELECT s.name AS store, COALESCE(SUM(ss.qty_sold * ss.unit_price),0) AS total
        FROM store_sales ss
        JOIN day_log dl ON dl.id = ss.day_id
        JOIN stores s ON s.id = ss.store_id
        WHERE dl.date BETWEEN ? AND ?
        GROUP BY s.name
        ORDER BY total DESC;
        """,
        (start_date, end_date),
    )
    add_sheet("Ventas_resumen_tienda", ["Tienda", "Total $"], cur.fetchall())

    cur.execute(
        """
        SELECT p.name AS product, p.unit, COALESCE(SUM(ss.qty_sold),0) AS qty,
               COALESCE(SUM(ss.qty_sold * ss.unit_price),0) AS total
        FROM store_sales ss
        JOIN day_log dl ON dl.id = ss.day_id
        JOIN products p ON p.id = ss.product_id
        WHERE dl.date BETWEEN ? AND ?
        GROUP BY p.name, p.unit
        ORDER BY total DESC;
        """,
        (start_date, end_date),
    )
    add_sheet("Ventas_resumen_producto", ["Producto", "Unidad", "Cantidad total", "Total $"], cur.fetchall())

    cur.execute(
        """
        SELECT e.date, c.name AS category, e.amount, e.vendor, s.name AS store, e.notes
        FROM expenses e
        JOIN expense_categories c ON c.id = e.category_id
        LEFT JOIN stores s ON s.id = e.store_id
        WHERE e.date BETWEEN ? AND ?
        ORDER BY e.date;
        """,
        (start_date, end_date),
    )
    add_sheet("Gastos_detalle", ["Fecha", "Categoría", "Monto", "Proveedor", "Tienda", "Notas"], cur.fetchall())

    cur.execute(
        """
        SELECT d.date, s.name AS supplier, d.liters, d.unit_price, d.total_amount, d.notes
        FROM milk_deliveries d
        JOIN suppliers s ON s.id = d.supplier_id
        WHERE d.date BETWEEN ? AND ?
        ORDER BY d.date;
        """,
        (start_date, end_date),
    )
    add_sheet("Leche_entregas", ["Fecha", "Proveedor", "Litros", "Precio", "Total", "Notas"], cur.fetchall())

    cur.execute(
        """
        SELECT p.date, s.name AS supplier, p.amount, p.notes
        FROM supplier_payments p
        JOIN suppliers s ON s.id = p.supplier_id
        WHERE p.date BETWEEN ? AND ?
        ORDER BY p.date;
        """,
        (start_date, end_date),
    )
    add_sheet("Leche_pagos", ["Fecha", "Proveedor", "Monto", "Notas"], cur.fetchall())

    cur.execute(
        """
        SELECT s.name AS supplier,
               COALESCE(SUM(d.total_amount),0) AS deliveries_total,
               COALESCE(SUM(p.amount),0) AS payments_total,
               COALESCE(SUM(d.total_amount),0) - COALESCE(SUM(p.amount),0) AS balance
        FROM suppliers s
        LEFT JOIN milk_deliveries d ON d.supplier_id = s.id
        LEFT JOIN supplier_payments p ON p.supplier_id = s.id
        WHERE s.active=1
        GROUP BY s.id, s.name
        ORDER BY s.name;
        """,
    )
    add_sheet("Saldos_proveedor", ["Proveedor", "Entregas", "Pagos", "Saldo"], cur.fetchall())

    cur.execute(
        """
        SELECT dl.date, p.name AS product, p.unit, pr.qty, pr.avg_piece_weight, pr.notes
        FROM production pr
        JOIN day_log dl ON dl.id = pr.day_id
        JOIN products p ON p.id = pr.product_id
        WHERE dl.date BETWEEN ? AND ?
        ORDER BY dl.date, p.name;
        """,
        (start_date, end_date),
    )
    add_sheet("Producción", ["Fecha", "Producto", "Unidad", "Cantidad", "Peso promedio", "Notas"], cur.fetchall())

    cur.execute(
        """
        SELECT dl.date, p1.name AS from_product, t.from_qty, p2.name AS to_product, t.to_qty,
               t.process_cost, t.days_in_salt, t.notes
        FROM transformations t
        JOIN day_log dl ON dl.id = t.day_id
        JOIN products p1 ON p1.id = t.from_product_id
        JOIN products p2 ON p2.id = t.to_product_id
        WHERE dl.date BETWEEN ? AND ?
        ORDER BY dl.date;
        """,
        (start_date, end_date),
    )
    add_sheet(
        "Transformaciones",
        ["Fecha", "De", "Cant", "A", "Cant", "Costo", "Días sal", "Notas"],
        cur.fetchall(),
    )

    cur.execute(
        """
        SELECT dl.date, p.name AS product, p.unit, w.qty_lost, w.reason, w.notes
        FROM waste_merma w
        JOIN day_log dl ON dl.id = w.day_id
        JOIN products p ON p.id = w.product_id
        WHERE dl.date BETWEEN ? AND ?
        ORDER BY dl.date;
        """,
        (start_date, end_date),
    )
    add_sheet("Merma", ["Fecha", "Producto", "Unidad", "Cantidad", "Motivo", "Notas"], cur.fetchall())

    # Remove default empty sheet if needed
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    wb.save(out_path)

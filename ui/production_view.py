from __future__ import annotations

from datetime import date
import flet as ft

from db import get_or_create_day
from services import production_service, sales_service


def build_production_view(page: ft.Page, conn, state: dict):
    day_tf = ft.TextField(label="Fecha (YYYY-MM-DD)", value=date.today().isoformat(), width=220)
    liters_fresh_tf = ft.TextField(label="Litros frescos", width=160, keyboard_type=ft.KeyboardType.NUMBER)
    liters_powder_tf = ft.TextField(label="Litros polvo equiv.", width=180, keyboard_type=ft.KeyboardType.NUMBER)
    notes_tf = ft.TextField(label="Notas", width=260)

    def refresh_day_log():
        row = production_service.get_day_log(conn, day_tf.value.strip())
        if row:
            liters_fresh_tf.value = "" if row["liters_fresh"] is None else str(row["liters_fresh"])
            liters_powder_tf.value = "" if row["liters_powder_equiv"] is None else str(row["liters_powder_equiv"])
            notes_tf.value = row["notes"] or ""
        page.update()

    def on_save_day_log(_):
        def _f(v):
            try:
                return float(v)
            except Exception:
                return None
        production_service.upsert_day_log(
            conn,
            day_tf.value.strip(),
            _f(liters_fresh_tf.value),
            _f(liters_powder_tf.value),
            (notes_tf.value or "").strip(),
        )
        page.snack_bar = ft.SnackBar(ft.Text("Día actualizado"))
        page.snack_bar.open = True
        page.update()

    products = sales_service.list_products_with_price(conn)
    qty_fields = {}
    avg_fields = {}

    rows = []
    for p in products:
        qty = ft.TextField(label=f"Cantidad ({p['unit']})", width=160, keyboard_type=ft.KeyboardType.NUMBER)
        qty_fields[p["id"]] = qty
        if p["unit"] == "piece":
            avg = ft.TextField(label="Peso prom (kg/pza)", width=180, keyboard_type=ft.KeyboardType.NUMBER)
            avg_fields[p["id"]] = avg
            row = ft.Row([ft.Text(p["name"], width=90), qty, avg], wrap=True)
        else:
            row = ft.Row([ft.Text(p["name"], width=90), qty], wrap=True)
        rows.append(row)
    prod_panel = ft.Column(rows, spacing=8)

    prod_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Producto")),
            ft.DataColumn(ft.Text("Unidad")),
            ft.DataColumn(ft.Text("Cantidad")),
            ft.DataColumn(ft.Text("Peso prom")),
            ft.DataColumn(ft.Text("Notas")),
        ],
        rows=[],
    )

    def refresh_prod_table():
        day_id = get_or_create_day(conn, day_tf.value.strip())
        rows = production_service.list_production_for_day(conn, day_id)
        prod_table.rows = []
        for r in rows:
            prod_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(r["product"])),
                        ft.DataCell(ft.Text(r["unit"])),
                        ft.DataCell(ft.Text(f"{r['qty']:.2f}")),
                        ft.DataCell(ft.Text("" if r["avg_piece_weight"] is None else f"{r['avg_piece_weight']:.3f}")),
                        ft.DataCell(ft.Text(r["notes"] or "")),
                    ]
                )
            )
        page.update()

    prod_notes = ft.TextField(label="Notas producción", width=260)

    def on_save_production(_):
        day_id = get_or_create_day(conn, day_tf.value.strip())
        inserted = 0
        for p in products:
            pid = p["id"]
            qv = (qty_fields[pid].value or "").strip()
            if not qv:
                continue
            try:
                qty = float(qv)
            except Exception:
                continue
            if qty <= 0:
                continue
            avg = None
            if pid in avg_fields:
                try:
                    avg = float(avg_fields[pid].value or "0")
                except Exception:
                    avg = None
            production_service.add_production(conn, day_id, pid, qty, avg, (prod_notes.value or "").strip())
            qty_fields[pid].value = ""
            if pid in avg_fields:
                avg_fields[pid].value = ""
            inserted += 1
        page.snack_bar = ft.SnackBar(ft.Text(f"Guardado: {inserted} renglones"))
        page.snack_bar.open = True
        page.update()
        refresh_prod_table()

    body = ft.Column(
        [
            ft.Text("Producción", size=18, weight=ft.FontWeight.BOLD),
            ft.Row([day_tf, ft.ElevatedButton("Refrescar", on_click=lambda e: refresh_prod_table())], wrap=True),
            ft.Row([liters_fresh_tf, liters_powder_tf, notes_tf, ft.ElevatedButton("Guardar día", on_click=on_save_day_log)], wrap=True),
            ft.Divider(),
            ft.Text("Captura producción", weight=ft.FontWeight.BOLD),
            prod_panel,
            ft.Row([prod_notes, ft.ElevatedButton("Guardar producción", on_click=on_save_production)], wrap=True),
            ft.Divider(),
            prod_table,
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

    refresh_day_log()
    refresh_prod_table()
    return body

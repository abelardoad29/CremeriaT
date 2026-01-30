from __future__ import annotations

from datetime import date
import flet as ft

from db import get_or_create_day
from services import production_service, sales_service


def build_transformations_view(page: ft.Page, conn, state: dict):
    day_tf = ft.TextField(label="Fecha (YYYY-MM-DD)", value=date.today().isoformat(), width=220)

    products = sales_service.list_products_with_price(conn)
    from_dd = ft.Dropdown(label="De producto", width=220)
    to_dd = ft.Dropdown(label="A producto", width=220)
    for p in products:
        from_dd.options.append(ft.dropdown.Option(str(p["id"]), p["name"]))
        to_dd.options.append(ft.dropdown.Option(str(p["id"]), p["name"]))
    if from_dd.options:
        from_dd.value = from_dd.options[0].key
        to_dd.value = to_dd.options[0].key

    from_qty_tf = ft.TextField(label="Cantidad origen", width=160, keyboard_type=ft.KeyboardType.NUMBER)
    to_qty_tf = ft.TextField(label="Cantidad destino", width=160, keyboard_type=ft.KeyboardType.NUMBER)
    cost_tf = ft.TextField(label="Costo proceso", width=140, keyboard_type=ft.KeyboardType.NUMBER)
    days_tf = ft.TextField(label="Días en sal", width=140, keyboard_type=ft.KeyboardType.NUMBER)
    notes_tf = ft.TextField(label="Notas", width=240)

    table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("De")),
            ft.DataColumn(ft.Text("Cant")),
            ft.DataColumn(ft.Text("A")),
            ft.DataColumn(ft.Text("Cant")),
            ft.DataColumn(ft.Text("Costo")),
            ft.DataColumn(ft.Text("Días")),
            ft.DataColumn(ft.Text("Notas")),
        ],
        rows=[],
    )

    def refresh_table():
        day_id = get_or_create_day(conn, day_tf.value.strip())
        rows = production_service.list_transformations_for_day(conn, day_id)
        table.rows = []
        for r in rows:
            table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(r["from_product"])),
                        ft.DataCell(ft.Text(f"{r['from_qty']:.2f}")),
                        ft.DataCell(ft.Text(r["to_product"])),
                        ft.DataCell(ft.Text(f"{r['to_qty']:.2f}")),
                        ft.DataCell(ft.Text("" if r["process_cost"] is None else f"${r['process_cost']:.2f}")),
                        ft.DataCell(ft.Text("" if r["days_in_salt"] is None else str(r["days_in_salt"]))),
                        ft.DataCell(ft.Text(r["notes"] or "")),
                    ]
                )
            )
        page.update()

    def on_save(_):
        try:
            from_qty = float(from_qty_tf.value or "0")
            to_qty = float(to_qty_tf.value or "0")
        except Exception:
            return
        if from_qty <= 0 or to_qty <= 0:
            return
        cost = None
        days = None
        try:
            cost = float(cost_tf.value) if cost_tf.value else None
        except Exception:
            cost = None
        try:
            days = int(float(days_tf.value)) if days_tf.value else None
        except Exception:
            days = None
        day_id = get_or_create_day(conn, day_tf.value.strip())
        production_service.add_transformation(
            conn,
            day_id,
            int(from_dd.value),
            from_qty,
            int(to_dd.value),
            to_qty,
            cost,
            days,
            (notes_tf.value or "").strip(),
        )
        from_qty_tf.value = ""
        to_qty_tf.value = ""
        cost_tf.value = ""
        days_tf.value = ""
        notes_tf.value = ""
        refresh_table()

    body = ft.Column(
        [
            ft.Text("Transformaciones", size=18, weight=ft.FontWeight.BOLD),
            ft.Row([day_tf, ft.ElevatedButton("Refrescar", on_click=lambda e: refresh_table())], wrap=True),
            ft.Row([from_dd, from_qty_tf, to_dd, to_qty_tf, cost_tf, days_tf, notes_tf, ft.ElevatedButton("Guardar", on_click=on_save)], wrap=True),
            ft.Divider(),
            table,
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

    refresh_table()
    return body

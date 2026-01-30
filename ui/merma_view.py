from __future__ import annotations

from datetime import date
import flet as ft

from db import get_or_create_day
from services import production_service, sales_service


def build_merma_view(page: ft.Page, conn, state: dict):
    day_tf = ft.TextField(label="Fecha (YYYY-MM-DD)", value=date.today().isoformat(), width=220)
    product_dd = ft.Dropdown(label="Producto", width=220)
    for p in sales_service.list_products_with_price(conn):
        product_dd.options.append(ft.dropdown.Option(str(p["id"]), p["name"]))
    if product_dd.options:
        product_dd.value = product_dd.options[0].key

    qty_tf = ft.TextField(label="Cantidad perdida", width=160, keyboard_type=ft.KeyboardType.NUMBER)
    reason_tf = ft.TextField(label="Motivo", width=220)
    notes_tf = ft.TextField(label="Notas", width=220)

    table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Producto")),
            ft.DataColumn(ft.Text("Cantidad")),
            ft.DataColumn(ft.Text("Motivo")),
            ft.DataColumn(ft.Text("Notas")),
        ],
        rows=[],
    )

    def refresh_table():
        day_id = get_or_create_day(conn, day_tf.value.strip())
        rows = production_service.list_merma_for_day(conn, day_id)
        table.rows = []
        for r in rows:
            table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(f"{r['product']} ({r['unit']})")),
                        ft.DataCell(ft.Text(f"{r['qty_lost']:.2f}")),
                        ft.DataCell(ft.Text(r["reason"] or "")),
                        ft.DataCell(ft.Text(r["notes"] or "")),
                    ]
                )
            )
        page.update()

    def on_save(_):
        try:
            qty = float(qty_tf.value or "0")
        except Exception:
            return
        if qty <= 0:
            return
        day_id = get_or_create_day(conn, day_tf.value.strip())
        production_service.add_merma(
            conn,
            day_id,
            int(product_dd.value),
            qty,
            (reason_tf.value or "").strip(),
            (notes_tf.value or "").strip(),
        )
        qty_tf.value = ""
        reason_tf.value = ""
        notes_tf.value = ""
        refresh_table()

    body = ft.Column(
        [
            ft.Text("Merma", size=18, weight=ft.FontWeight.BOLD),
            ft.Row([day_tf, ft.ElevatedButton("Refrescar", on_click=lambda e: refresh_table())], wrap=True),
            ft.Row([product_dd, qty_tf, reason_tf, notes_tf, ft.ElevatedButton("Guardar", on_click=on_save)], wrap=True),
            ft.Divider(),
            table,
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

    refresh_table()
    return body

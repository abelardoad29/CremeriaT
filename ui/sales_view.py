from __future__ import annotations

from datetime import date
import flet as ft

from db import get_or_create_day
from services import sales_service
from exporters.excel_exporter import export_sales_day


def build_sales_view(page: ft.Page, conn, state: dict):
    tablet = state.get("tablet")
    field_w = 180 if tablet else 150
    price_w = 120 if tablet else 100

    day_tf = ft.TextField(label="Fecha (YYYY-MM-DD)", value=date.today().isoformat(), width=220)

    stores_dd = ft.Dropdown(label="Tienda", width=260)
    new_store_tf = ft.TextField(label="Nueva tienda", width=220)

    def refresh_stores():
        stores_dd.options = []
        for s in sales_service.list_stores(conn):
            stores_dd.options.append(ft.dropdown.Option(str(s["id"]), s["name"]))
        if stores_dd.options:
            stores_dd.value = stores_dd.options[0].key
        page.update()

    def on_add_store(_):
        name = (new_store_tf.value or "").strip()
        if not name:
            return
        try:
            sales_service.add_store(conn, name)
            new_store_tf.value = ""
            refresh_stores()
        except Exception:
            page.snack_bar = ft.SnackBar(ft.Text("No se pudo agregar la tienda"))
            page.snack_bar.open = True
            page.update()

    capture_mode_dd = ft.Dropdown(
        label="Modo de captura",
        width=220,
        options=[
            ft.dropdown.Option("live", "En el momento"),
            ft.dropdown.Option("manual", "Manual desde nota"),
        ],
        value="live",
    )
    source_note_tf = ft.TextField(label="Nota/Folio (opcional)", width=220)
    is_credit_cb = ft.Checkbox(label="Fiado", value=False)
    notes_tf = ft.TextField(label="Observaciones", width=260)

    qty_fields = {}
    price_fields = {}

    def rebuild_product_inputs():
        products = sales_service.list_products_with_price(conn)
        rows = []
        qty_fields.clear()
        price_fields.clear()
        for p in products:
            qty = ft.TextField(
                label=f"Cantidad ({p['unit']})",
                width=field_w,
                keyboard_type=ft.KeyboardType.NUMBER,
            )
            price = ft.TextField(
                label="Precio",
                value=str(p["price"]),
                width=price_w,
                keyboard_type=ft.KeyboardType.NUMBER,
            )
            qty_fields[p["id"]] = qty
            price_fields[p["id"]] = price
            rows.append(
                ft.Row(
                    [ft.Text(p["name"], width=90), qty, price],
                    alignment=ft.MainAxisAlignment.START,
                    wrap=True,
                )
            )
        return ft.Column(rows, spacing=8)

    products_panel = rebuild_product_inputs()

    def on_save_sales(_):
        day_str = day_tf.value.strip()
        if not day_str:
            return
        if not stores_dd.value:
            page.snack_bar = ft.SnackBar(ft.Text("Agrega una tienda primero"))
            page.snack_bar.open = True
            page.update()
            return

        day_id = get_or_create_day(conn, day_str)
        store_id = int(stores_dd.value)
        mode = capture_mode_dd.value
        source_note = (source_note_tf.value or "").strip()
        credit = bool(is_credit_cb.value)
        notes = (notes_tf.value or "").strip()

        inserted = 0
        products = sales_service.list_products_with_price(conn)
        for p in products:
            pid = p["id"]
            qv = (qty_fields[pid].value or "").strip()
            if not qv:
                continue
            try:
                qty = float(qv)
            except ValueError:
                continue
            if qty <= 0:
                continue
            try:
                unit_price = float((price_fields[pid].value or "0").strip())
            except ValueError:
                unit_price = 0.0

            sales_service.insert_sale(
                conn=conn,
                day_id=day_id,
                store_id=store_id,
                product_id=pid,
                qty=qty,
                unit_price=unit_price,
                capture_mode=mode,
                is_credit=credit,
                source_note=source_note,
                notes=notes,
            )
            inserted += 1
            qty_fields[pid].value = ""

        page.snack_bar = ft.SnackBar(ft.Text(f"Guardado: {inserted} renglones"))
        page.snack_bar.open = True
        page.update()
        refresh_sales_table()

    sales_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Tienda")),
            ft.DataColumn(ft.Text("Producto")),
            ft.DataColumn(ft.Text("Cant")),
            ft.DataColumn(ft.Text("Precio")),
            ft.DataColumn(ft.Text("Total")),
            ft.DataColumn(ft.Text("Modo")),
            ft.DataColumn(ft.Text("Fiado")),
        ],
        rows=[],
    )

    def refresh_sales_table():
        day_str = day_tf.value.strip()
        day_id = get_or_create_day(conn, day_str)
        rows = sales_service.get_sales_for_day(conn, day_id)
        sales_table.rows = []
        for r in rows:
            sales_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(r["store"])),
                        ft.DataCell(ft.Text(r["product"])),
                        ft.DataCell(ft.Text(f"{r['qty_sold']:.2f} {r['unit']}")),
                        ft.DataCell(ft.Text(f"${r['unit_price']:.2f}")),
                        ft.DataCell(ft.Text(f"${r['total']:.2f}")),
                        ft.DataCell(ft.Text(r["capture_mode"])),
                        ft.DataCell(ft.Text("SI" if r["is_credit"] == 1 else "NO")),
                    ]
                )
            )
        page.update()

    # Returns subview
    return_product_dd = ft.Dropdown(label="Producto", width=220)
    return_qty_tf = ft.TextField(label="Cantidad", width=120, keyboard_type=ft.KeyboardType.NUMBER)
    return_notes_tf = ft.TextField(label="Notas", width=220)
    return_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Tienda")),
            ft.DataColumn(ft.Text("Producto")),
            ft.DataColumn(ft.Text("Cantidad")),
            ft.DataColumn(ft.Text("Notas")),
        ],
        rows=[],
    )

    def refresh_return_products():
        return_product_dd.options = []
        for p in sales_service.list_products_with_price(conn):
            return_product_dd.options.append(ft.dropdown.Option(str(p["id"]), p["name"]))
        if return_product_dd.options:
            return_product_dd.value = return_product_dd.options[0].key

    def refresh_returns():
        day_id = get_or_create_day(conn, day_tf.value.strip())
        rows = sales_service.get_returns_for_day(conn, day_id)
        return_table.rows = []
        for r in rows:
            return_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(r["store"])),
                        ft.DataCell(ft.Text(r["product"])),
                        ft.DataCell(ft.Text(f"{r['qty_returned']:.2f} {r['unit']}")),
                        ft.DataCell(ft.Text(r["notes"] or "")),
                    ]
                )
            )
        page.update()

    def on_save_return(_):
        if not stores_dd.value or not return_product_dd.value:
            return
        try:
            qty = float(return_qty_tf.value or "0")
        except ValueError:
            return
        if qty <= 0:
            return
        day_id = get_or_create_day(conn, day_tf.value.strip())
        sales_service.add_return(
            conn,
            day_id,
            int(stores_dd.value),
            int(return_product_dd.value),
            qty,
            (return_notes_tf.value or "").strip(),
        )
        return_qty_tf.value = ""
        return_notes_tf.value = ""
        refresh_returns()

    def on_export(_):
        day_str = day_tf.value.strip()
        out_name = f"ventas_{day_str}.xlsx"
        export_sales_day(conn, day_str, out_name)
        page.snack_bar = ft.SnackBar(ft.Text(f"Exportado: {out_name}"))
        page.snack_bar.open = True
        page.update()

    refresh_stores()
    refresh_return_products()

    top = ft.Row(
        [
            day_tf,
            ft.ElevatedButton("Refrescar", on_click=lambda e: (refresh_sales_table(), refresh_returns())),
            ft.ElevatedButton("Exportar Excel", on_click=on_export),
        ],
        wrap=True,
    )

    body = ft.Column(
        [
            ft.Text("Ventas por tienda (Ruta)", size=18, weight=ft.FontWeight.BOLD),
            top,
            ft.Row([stores_dd, new_store_tf, ft.ElevatedButton("Agregar tienda", on_click=on_add_store)], wrap=True),
            products_panel,
            ft.Row(
                [capture_mode_dd, source_note_tf, is_credit_cb, notes_tf, ft.ElevatedButton("Guardar venta", on_click=on_save_sales)],
                wrap=True,
            ),
            ft.Divider(),
            ft.Text("Ventas del día (detalle)", weight=ft.FontWeight.BOLD),
            sales_table,
            ft.Divider(),
            ft.Text("Devoluciones", weight=ft.FontWeight.BOLD),
            ft.Row([return_product_dd, return_qty_tf, return_notes_tf, ft.ElevatedButton("Guardar devolución", on_click=on_save_return)], wrap=True),
            return_table,
        ],
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    refresh_sales_table()
    refresh_returns()
    return body

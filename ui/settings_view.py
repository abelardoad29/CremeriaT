from __future__ import annotations

import os
import shutil
from datetime import date, datetime
import flet as ft

from db import DB_PATH, get_setting, set_setting
from services import sales_service, expenses_service, suppliers_service
from exporters.excel_exporter import export_range


def build_settings_view(page: ft.Page, conn, state: dict):
    # Tablet mode toggle (persists via app_settings handled in app.py)
    tablet_switch = ft.Switch(label="Modo tablet", value=state.get("tablet", True))

    def on_tablet_change(e):
        val = bool(e.control.value)
        set_fn = state.get("set_tablet_mode")
        if callable(set_fn):
            set_fn(val)
        else:
            state["tablet"] = val
            page.text_scale_factor = 1.1 if val else 1.0
            page.update()

    tablet_switch.on_change = on_tablet_change

    # Products
    products_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Producto")),
            ft.DataColumn(ft.Text("Unidad")),
            ft.DataColumn(ft.Text("Activo")),
        ],
        rows=[],
    )

    def refresh_products_table():
        products_table.rows = []
        for p in sales_service.list_products_all(conn):
            unit_dd = ft.Dropdown(
                width=120,
                options=[ft.dropdown.Option("kg", "kg"), ft.dropdown.Option("piece", "piece")],
                value=p["unit"],
                on_select=lambda e, pid=p["id"]: sales_service.update_product_unit(conn, pid, e.control.value),
            )
            active_sw = ft.Switch(value=bool(p["active"]), on_change=lambda e, pid=p["id"]: sales_service.set_product_active(conn, pid, e.control.value))
            products_table.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(p["name"])), ft.DataCell(unit_dd), ft.DataCell(active_sw)]))
        page.update()

    # Prices
    price_table = ft.DataTable(
        columns=[ft.DataColumn(ft.Text("Producto")), ft.DataColumn(ft.Text("Precio vigente")), ft.DataColumn(ft.Text("Nuevo precio")), ft.DataColumn(ft.Text("Aplicar"))],
        rows=[],
    )

    def refresh_prices_table():
        price_table.rows = []
        for p in sales_service.list_products_with_price(conn):
            new_price_tf = ft.TextField(width=120, keyboard_type=ft.KeyboardType.NUMBER)
            btn = ft.ElevatedButton("Actualizar", on_click=lambda e, pid=p["id"], tf=new_price_tf: _apply_price(pid, tf))
            price_table.rows.append(
                ft.DataRow(cells=[ft.DataCell(ft.Text(p["name"])), ft.DataCell(ft.Text(f"${float(p['price']):.2f}")), ft.DataCell(new_price_tf), ft.DataCell(btn)])
            )
        page.update()

    def _apply_price(product_id: int, tf: ft.TextField):
        try:
            price = float(tf.value or "0")
        except Exception:
            return
        if price <= 0:
            return
        sales_service.set_price(conn, product_id, price)
        tf.value = ""
        refresh_prices_table()

    # Stores
    store_name_tf = ft.TextField(label="Nueva tienda", width=220)
    stores_table = ft.DataTable(columns=[ft.DataColumn(ft.Text("Tienda")), ft.DataColumn(ft.Text("Activa"))], rows=[])

    def refresh_stores_table():
        stores_table.rows = []
        for s in sales_service.list_stores(conn, active_only=False):
            sw = ft.Switch(value=bool(s["active"]), on_change=lambda e, sid=s["id"]: sales_service.update_store_active(conn, sid, e.control.value))
            stores_table.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(s["name"])), ft.DataCell(sw)]))
        page.update()

    def on_add_store(_):
        name = (store_name_tf.value or "").strip()
        if not name:
            return
        sales_service.add_store(conn, name)
        store_name_tf.value = ""
        refresh_stores_table()

    # Categories
    cat_name_tf = ft.TextField(label="Nueva categoría", width=200)
    cat_freq_dd = ft.Dropdown(
        label="Frecuencia",
        width=160,
        options=[
            ft.dropdown.Option("daily", "Diario"),
            ft.dropdown.Option("weekly", "Semanal"),
            ft.dropdown.Option("monthly", "Mensual"),
            ft.dropdown.Option("one_time", "Una vez"),
        ],
        value="daily",
    )

    categories_table = ft.DataTable(columns=[ft.DataColumn(ft.Text("Categoría")), ft.DataColumn(ft.Text("Activa"))], rows=[])

    def refresh_categories_table():
        categories_table.rows = []
        for c in expenses_service.list_categories(conn, active_only=False):
            sw = ft.Switch(value=bool(c["active"]), on_change=lambda e, cid=c["id"]: expenses_service.set_category_active(conn, cid, e.control.value))
            categories_table.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(c["name"])), ft.DataCell(sw)]))
        page.update()

    def on_add_category(_):
        name = (cat_name_tf.value or "").strip()
        if not name:
            return
        expenses_service.add_category(conn, name, cat_freq_dd.value)
        cat_name_tf.value = ""
        refresh_categories_table()

    # Backup/export
    export_start_tf = ft.TextField(label="Inicio", value=date.today().isoformat(), width=180)
    export_end_tf = ft.TextField(label="Fin", value=date.today().isoformat(), width=180)

    def on_backup(_):
        backup_dir = os.path.join(os.getcwd(), "backups")
        os.makedirs(backup_dir, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = os.path.join(backup_dir, f"queseria_{ts}.db")
        shutil.copy2(DB_PATH, out_path)
        page.snack_bar = ft.SnackBar(ft.Text(f"Respaldo creado: {out_path}"))
        page.snack_bar.open = True
        page.update()

    def on_export_all(_):
        out_name = f"export_{export_start_tf.value}_a_{export_end_tf.value}.xlsx"
        export_range(conn, export_start_tf.value, export_end_tf.value, out_name)
        page.snack_bar = ft.SnackBar(ft.Text(f"Exportado: {out_name}"))
        page.snack_bar.open = True
        page.update()

    refresh_products_table()
    refresh_prices_table()
    refresh_stores_table()
    refresh_categories_table()

    return ft.Column(
        [
            ft.Text("Configuración", size=18, weight=ft.FontWeight.BOLD),
            tablet_switch,
            ft.Text("Productos", weight=ft.FontWeight.BOLD),
            products_table,
            ft.Divider(),
            ft.Text("Precios", weight=ft.FontWeight.BOLD),
            price_table,
            ft.Divider(),
            ft.Text("Tiendas", weight=ft.FontWeight.BOLD),
            ft.Row([store_name_tf, ft.ElevatedButton("Agregar", on_click=on_add_store)], wrap=True),
            stores_table,
            ft.Divider(),
            ft.Text("Categorías de gasto", weight=ft.FontWeight.BOLD),
            ft.Row([cat_name_tf, cat_freq_dd, ft.ElevatedButton("Agregar", on_click=on_add_category)], wrap=True),
            categories_table,
            ft.Divider(),
            ft.Text("Backup y export" , weight=ft.FontWeight.BOLD),
            ft.Row([ft.ElevatedButton("Respaldar DB", on_click=on_backup), export_start_tf, export_end_tf, ft.ElevatedButton("Exportar todo", on_click=on_export_all)], wrap=True),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

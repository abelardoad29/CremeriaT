from __future__ import annotations

from datetime import date
import flet as ft

from services import expenses_service, sales_service


def build_expenses_view(page: ft.Page, conn, state: dict):
    date_tf = ft.TextField(label="Fecha (YYYY-MM-DD)", value=date.today().isoformat(), width=220)
    category_dd = ft.Dropdown(label="Categoría", width=220)
    amount_tf = ft.TextField(label="Monto", width=140, keyboard_type=ft.KeyboardType.NUMBER)
    vendor_tf = ft.TextField(label="Proveedor", width=200)
    store_dd = ft.Dropdown(label="Tienda (opcional)", width=200)
    notes_tf = ft.TextField(label="Notas", width=220)

    range_start_tf = ft.TextField(label="Inicio", value=date.today().isoformat(), width=180)
    range_end_tf = ft.TextField(label="Fin", value=date.today().isoformat(), width=180)

    def refresh_categories():
        category_dd.options = []
        for c in expenses_service.list_categories(conn):
            category_dd.options.append(ft.dropdown.Option(str(c["id"]), c["name"]))
        if category_dd.options:
            category_dd.value = category_dd.options[0].key
        page.update()

    def refresh_stores():
        store_dd.options = [ft.dropdown.Option("", "(Sin tienda)")]
        for s in sales_service.list_stores(conn):
            store_dd.options.append(ft.dropdown.Option(str(s["id"]), s["name"]))
        store_dd.value = ""
        page.update()

    def on_add_expense(_):
        if not category_dd.value:
            return
        try:
            amount = float(amount_tf.value or "0")
        except Exception:
            return
        if amount <= 0:
            return
        store_id = int(store_dd.value) if store_dd.value else None
        expenses_service.add_expense(
            conn,
            date_tf.value.strip(),
            int(category_dd.value),
            amount,
            (vendor_tf.value or "").strip(),
            store_id,
            (notes_tf.value or "").strip(),
        )
        amount_tf.value = ""
        vendor_tf.value = ""
        notes_tf.value = ""
        refresh_tables()

    expenses_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Fecha")),
            ft.DataColumn(ft.Text("Categoría")),
            ft.DataColumn(ft.Text("Monto")),
            ft.DataColumn(ft.Text("Proveedor")),
            ft.DataColumn(ft.Text("Tienda")),
            ft.DataColumn(ft.Text("Notas")),
        ],
        rows=[],
    )

    summary_table = ft.DataTable(
        columns=[ft.DataColumn(ft.Text("Categoría")), ft.DataColumn(ft.Text("Total $"))],
        rows=[],
    )

    def refresh_tables():
        rows = expenses_service.list_expenses_range(conn, range_start_tf.value, range_end_tf.value)
        expenses_table.rows = []
        for r in rows:
            expenses_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(r["date"])),
                        ft.DataCell(ft.Text(r["category"])),
                        ft.DataCell(ft.Text(f"${float(r['amount']):.2f}")),
                        ft.DataCell(ft.Text(r["vendor"] or "")),
                        ft.DataCell(ft.Text(r["store"] or "")),
                        ft.DataCell(ft.Text(r["notes"] or "")),
                    ]
                )
            )
        summary_table.rows = []
        for r in expenses_service.expense_summary_by_category(conn, range_start_tf.value, range_end_tf.value):
            summary_table.rows.append(
                ft.DataRow(cells=[ft.DataCell(ft.Text(r["category"])), ft.DataCell(ft.Text(f"${float(r['total']):.2f}"))])
            )
        page.update()

    # Category admin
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

    def on_add_category(_):
        name = (cat_name_tf.value or "").strip()
        if not name:
            return
        try:
            expenses_service.add_category(conn, name, cat_freq_dd.value)
            cat_name_tf.value = ""
            refresh_categories()
        except Exception:
            page.snack_bar = ft.SnackBar(ft.Text("No se pudo agregar categoría"))
            page.snack_bar.open = True
            page.update()

    categories_table = ft.DataTable(
        columns=[ft.DataColumn(ft.Text("Categoría")), ft.DataColumn(ft.Text("Activa"))],
        rows=[],
    )

    def refresh_categories_table():
        categories_table.rows = []
        for c in expenses_service.list_categories(conn, active_only=False):
            switch = ft.Switch(value=bool(c["active"]), on_change=lambda e, cid=c["id"]: expenses_service.set_category_active(conn, cid, e.control.value))
            categories_table.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(c["name"])), ft.DataCell(switch)]))
        page.update()

    refresh_categories()
    refresh_stores()
    refresh_tables()
    refresh_categories_table()

    body = ft.Column(
        [
            ft.Text("Gastos", size=18, weight=ft.FontWeight.BOLD),
            ft.Row([date_tf, category_dd, amount_tf, vendor_tf, store_dd, notes_tf, ft.ElevatedButton("Guardar", on_click=on_add_expense)], wrap=True),
            ft.Divider(),
            ft.Text("Consultar por rango", weight=ft.FontWeight.BOLD),
            ft.Row([range_start_tf, range_end_tf, ft.ElevatedButton("Refrescar", on_click=lambda e: refresh_tables())], wrap=True),
            expenses_table,
            ft.Text("Resumen por categoría", weight=ft.FontWeight.BOLD),
            summary_table,
            ft.Divider(),
            ft.Text("Administrar categorías", weight=ft.FontWeight.BOLD),
            ft.Row([cat_name_tf, cat_freq_dd, ft.ElevatedButton("Agregar", on_click=on_add_category)], wrap=True),
            categories_table,
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

    return body

from __future__ import annotations

from datetime import date
import flet as ft

from services import suppliers_service


def build_suppliers_view(page: ft.Page, conn, state: dict):
    # Suppliers list
    supplier_name_tf = ft.TextField(label="Nuevo proveedor", width=220)

    suppliers_table = ft.DataTable(
        columns=[ft.DataColumn(ft.Text("Proveedor")), ft.DataColumn(ft.Text("Activo"))],
        rows=[],
    )

    def refresh_suppliers_table():
        suppliers_table.rows = []
        for s in suppliers_service.list_suppliers(conn, active_only=False):
            switch = ft.Switch(value=bool(s["active"]), on_change=lambda e, sid=s["id"]: suppliers_service.set_supplier_active(conn, sid, e.control.value))
            suppliers_table.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(s["name"])), ft.DataCell(switch)]))
        page.update()

    def refresh_suppliers_dd(dropdown: ft.Dropdown):
        dropdown.options = []
        for s in suppliers_service.list_suppliers(conn):
            dropdown.options.append(ft.dropdown.Option(str(s["id"]), s["name"]))
        if dropdown.options:
            dropdown.value = dropdown.options[0].key

    def on_add_supplier(_):
        name = (supplier_name_tf.value or "").strip()
        if not name:
            return
        try:
            suppliers_service.add_supplier(conn, name)
            supplier_name_tf.value = ""
            refresh_suppliers_table()
            refresh_suppliers_dd(delivery_supplier_dd)
            refresh_suppliers_dd(payment_supplier_dd)
        except Exception:
            page.snack_bar = ft.SnackBar(ft.Text("No se pudo agregar proveedor"))
            page.snack_bar.open = True
            page.update()

    # Deliveries
    delivery_date_tf = ft.TextField(label="Fecha", value=date.today().isoformat(), width=160)
    delivery_supplier_dd = ft.Dropdown(label="Proveedor", width=220)
    delivery_liters_tf = ft.TextField(label="Litros", width=120, keyboard_type=ft.KeyboardType.NUMBER)
    delivery_price_tf = ft.TextField(label="Precio", value="12", width=120, keyboard_type=ft.KeyboardType.NUMBER)
    delivery_total_tf = ft.TextField(label="Total", width=140, read_only=True)
    delivery_notes_tf = ft.TextField(label="Notas", width=200)

    def on_delivery_change(_):
        try:
            liters = float(delivery_liters_tf.value or "0")
            price = float(delivery_price_tf.value or "0")
            delivery_total_tf.value = f"{liters * price:.2f}"
        except Exception:
            delivery_total_tf.value = ""
        page.update()

    delivery_liters_tf.on_change = on_delivery_change
    delivery_price_tf.on_change = on_delivery_change

    deliveries_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Fecha")),
            ft.DataColumn(ft.Text("Proveedor")),
            ft.DataColumn(ft.Text("Litros")),
            ft.DataColumn(ft.Text("Precio")),
            ft.DataColumn(ft.Text("Total")),
            ft.DataColumn(ft.Text("Notas")),
        ],
        rows=[],
    )

    deliveries_start_tf = ft.TextField(label="Inicio", value=date.today().isoformat(), width=160)
    deliveries_end_tf = ft.TextField(label="Fin", value=date.today().isoformat(), width=160)

    def refresh_deliveries():
        rows = suppliers_service.list_deliveries_range(conn, deliveries_start_tf.value, deliveries_end_tf.value)
        deliveries_table.rows = []
        for r in rows:
            deliveries_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(r["date"])),
                        ft.DataCell(ft.Text(r["supplier"])),
                        ft.DataCell(ft.Text(f"{float(r['liters']):.2f}")),
                        ft.DataCell(ft.Text(f"${float(r['unit_price']):.2f}")),
                        ft.DataCell(ft.Text(f"${float(r['total_amount']):.2f}")),
                        ft.DataCell(ft.Text(r["notes"] or "")),
                    ]
                )
            )
        page.update()

    def on_add_delivery(_):
        try:
            liters = float(delivery_liters_tf.value or "0")
            price = float(delivery_price_tf.value or "0")
        except Exception:
            return
        if liters <= 0:
            return
        total = liters * price
        suppliers_service.add_delivery(
            conn,
            delivery_date_tf.value.strip(),
            int(delivery_supplier_dd.value),
            liters,
            price,
            total,
            (delivery_notes_tf.value or "").strip(),
        )
        delivery_liters_tf.value = ""
        delivery_total_tf.value = ""
        delivery_notes_tf.value = ""
        refresh_deliveries()

    # Payments
    payment_date_tf = ft.TextField(label="Fecha", value=date.today().isoformat(), width=160)
    payment_supplier_dd = ft.Dropdown(label="Proveedor", width=220)
    payment_amount_tf = ft.TextField(label="Monto", width=140, keyboard_type=ft.KeyboardType.NUMBER)
    payment_notes_tf = ft.TextField(label="Notas", width=200)

    payments_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Fecha")),
            ft.DataColumn(ft.Text("Proveedor")),
            ft.DataColumn(ft.Text("Monto")),
            ft.DataColumn(ft.Text("Notas")),
        ],
        rows=[],
    )

    payments_start_tf = ft.TextField(label="Inicio", value=date.today().isoformat(), width=160)
    payments_end_tf = ft.TextField(label="Fin", value=date.today().isoformat(), width=160)

    def refresh_payments():
        rows = suppliers_service.list_payments_range(conn, payments_start_tf.value, payments_end_tf.value)
        payments_table.rows = []
        for r in rows:
            payments_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(r["date"])),
                        ft.DataCell(ft.Text(r["supplier"])),
                        ft.DataCell(ft.Text(f"${float(r['amount']):.2f}")),
                        ft.DataCell(ft.Text(r["notes"] or "")),
                    ]
                )
            )
        page.update()

    def on_add_payment(_):
        try:
            amount = float(payment_amount_tf.value or "0")
        except Exception:
            return
        if amount <= 0:
            return
        suppliers_service.add_payment(
            conn,
            payment_date_tf.value.strip(),
            int(payment_supplier_dd.value),
            amount,
            (payment_notes_tf.value or "").strip(),
        )
        payment_amount_tf.value = ""
        payment_notes_tf.value = ""
        refresh_payments()

    # Balances
    balances_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Proveedor")),
            ft.DataColumn(ft.Text("Entregas")),
            ft.DataColumn(ft.Text("Pagos")),
            ft.DataColumn(ft.Text("Saldo")),
        ],
        rows=[],
    )
    total_debt_text = ft.Text("$0.00", weight=ft.FontWeight.BOLD)

    def refresh_balances():
        rows = suppliers_service.supplier_balances(conn)
        balances_table.rows = []
        debt = 0.0
        for r in rows:
            debt += float(r["balance"])
            balances_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(r["name"])),
                        ft.DataCell(ft.Text(f"${float(r['deliveries_total']):.2f}")),
                        ft.DataCell(ft.Text(f"${float(r['payments_total']):.2f}")),
                        ft.DataCell(ft.Text(f"${float(r['balance']):.2f}")),
                    ]
                )
            )
        total_debt_text.value = f"${debt:,.2f}"
        page.update()

    refresh_suppliers_table()
    refresh_suppliers_dd(delivery_supplier_dd)
    refresh_suppliers_dd(payment_supplier_dd)
    refresh_deliveries()
    refresh_payments()
    refresh_balances()

    suppliers_tab = ft.Column(
        [
            ft.Row([supplier_name_tf, ft.ElevatedButton("Agregar", on_click=on_add_supplier)], wrap=True),
            suppliers_table,
        ],
        scroll=ft.ScrollMode.AUTO,
    )

    deliveries_tab = ft.Column(
        [
            ft.Row(
                [delivery_date_tf, delivery_supplier_dd, delivery_liters_tf, delivery_price_tf, delivery_total_tf, delivery_notes_tf, ft.ElevatedButton("Guardar", on_click=on_add_delivery)],
                wrap=True,
            ),
            ft.Row([deliveries_start_tf, deliveries_end_tf, ft.ElevatedButton("Refrescar", on_click=lambda e: refresh_deliveries())], wrap=True),
            deliveries_table,
        ],
        scroll=ft.ScrollMode.AUTO,
    )

    payments_tab = ft.Column(
        [
            ft.Row([payment_date_tf, payment_supplier_dd, payment_amount_tf, payment_notes_tf, ft.ElevatedButton("Guardar", on_click=on_add_payment)], wrap=True),
            ft.Row([payments_start_tf, payments_end_tf, ft.ElevatedButton("Refrescar", on_click=lambda e: refresh_payments())], wrap=True),
            payments_table,
        ],
        scroll=ft.ScrollMode.AUTO,
    )

    balances_tab = ft.Column(
        [ft.Text("Deuda total"), total_debt_text, balances_table],
        scroll=ft.ScrollMode.AUTO,
    )

    tab_bar = ft.TabBar(
        tabs=[
            ft.Tab(label="Proveedores"),
            ft.Tab(label="Entregas"),
            ft.Tab(label="Pagos"),
            ft.Tab(label="Saldos"),
        ]
    )

    tab_views = ft.TabBarView(
        expand=True,
        controls=[suppliers_tab, deliveries_tab, payments_tab, balances_tab],
    )

    tabs = ft.Tabs(
        length=4,
        selected_index=0,
        expand=True,
        content=ft.Column([tab_bar, tab_views], expand=True),
    )

    return ft.Column([ft.Text("Proveedores (Leche)", size=18, weight=ft.FontWeight.BOLD), tabs], expand=True)

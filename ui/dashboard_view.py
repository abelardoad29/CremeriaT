from __future__ import annotations

from datetime import date, timedelta
import flet as ft

from services import reports_service
from exporters.excel_exporter import export_range


def _range_from_preset(preset: str, start_tf: ft.TextField, end_tf: ft.TextField) -> tuple[str, str]:
    today = date.today()
    if preset == "today":
        start = today
        end = today
    elif preset == "week":
        start = today - timedelta(days=6)
        end = today
    elif preset == "month":
        start = today.replace(day=1)
        end = today
    else:
        start = date.fromisoformat(start_tf.value)
        end = date.fromisoformat(end_tf.value)
    return start.isoformat(), end.isoformat()


def build_dashboard(page: ft.Page, conn, state: dict):
    size_large = 48 if state.get("tablet") else 36

    range_dd = ft.Dropdown(
        label="Rango",
        width=180,
        options=[
            ft.dropdown.Option("today", "Hoy"),
            ft.dropdown.Option("week", "Semana"),
            ft.dropdown.Option("month", "Mes"),
            ft.dropdown.Option("custom", "Personalizado"),
        ],
        value="today",
    )
    start_tf = ft.TextField(label="Inicio (YYYY-MM-DD)", value=date.today().isoformat(), width=200)
    end_tf = ft.TextField(label="Fin (YYYY-MM-DD)", value=date.today().isoformat(), width=200)

    kpi_sales = ft.Text("$0.00", size=size_large, weight=ft.FontWeight.BOLD)
    kpi_expenses = ft.Text("$0.00", size=size_large, weight=ft.FontWeight.BOLD)
    kpi_profit = ft.Text("$0.00", size=size_large, weight=ft.FontWeight.BOLD)
    kpi_merma = ft.Text("0", size=size_large, weight=ft.FontWeight.BOLD)
    kpi_debt = ft.Text("$0.00", size=size_large, weight=ft.FontWeight.BOLD)

    top_stores = ft.DataTable(columns=[ft.DataColumn(ft.Text("Tienda")), ft.DataColumn(ft.Text("Total $"))], rows=[])
    top_products = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Producto")),
            ft.DataColumn(ft.Text("Unidad")),
            ft.DataColumn(ft.Text("Cantidad")),
            ft.DataColumn(ft.Text("Total $")),
        ],
        rows=[],
    )

    def refresh(_=None):
        try:
            start_date, end_date = _range_from_preset(range_dd.value, start_tf, end_tf)
        except Exception:
            page.snack_bar = ft.SnackBar(ft.Text("Revisa las fechas"))
            page.snack_bar.open = True
            page.update()
            return

        sales_total = reports_service.totals_sales_range(conn, start_date, end_date)
        expenses_total = reports_service.totals_expenses_range(conn, start_date, end_date)
        milk_total = reports_service.totals_milk_cost_range(conn, start_date, end_date)
        profit = sales_total - (expenses_total + milk_total)
        merma_rows = reports_service.totals_merma_range(conn, start_date, end_date)
        merma_text = ", ".join([f"{r['qty']:.2f} {r['unit']}" for r in merma_rows]) or "0"
        debt = reports_service.totals_supplier_debt(conn)

        kpi_sales.value = f"${sales_total:,.2f}"
        kpi_expenses.value = f"${expenses_total:,.2f}"
        kpi_profit.value = f"${profit:,.2f}"
        kpi_merma.value = merma_text
        kpi_debt.value = f"${debt:,.2f}"

        top_stores.rows = []
        for r in reports_service.top_stores_by_sales(conn, start_date, end_date):
            top_stores.rows.append(
                ft.DataRow(cells=[ft.DataCell(ft.Text(r["store"])), ft.DataCell(ft.Text(f"${float(r['total']):,.2f}"))])
            )

        top_products.rows = []
        for r in reports_service.top_products_by_sales(conn, start_date, end_date):
            top_products.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(r["product"])),
                        ft.DataCell(ft.Text(r["unit"])),
                        ft.DataCell(ft.Text(f"{float(r['qty']):,.2f}")),
                        ft.DataCell(ft.Text(f"${float(r['total']):,.2f}")),
                    ]
                )
            )

        page.update()

    def on_export(_):
        try:
            start_date, end_date = _range_from_preset(range_dd.value, start_tf, end_tf)
        except Exception:
            page.snack_bar = ft.SnackBar(ft.Text("Revisa las fechas"))
            page.snack_bar.open = True
            page.update()
            return
        out_name = f"dashboard_{start_date}_a_{end_date}.xlsx"
        export_range(conn, start_date, end_date, out_name)
        page.snack_bar = ft.SnackBar(ft.Text(f"Exportado: {out_name}"))
        page.snack_bar.open = True
        page.update()

    refresh_btn = ft.ElevatedButton("Refrescar", on_click=refresh, height=48)
    export_btn = ft.ElevatedButton("Exportar Excel", on_click=on_export, height=48)

    header = ft.Row([range_dd, start_tf, end_tf, refresh_btn, export_btn], wrap=True)

    kpis = ft.Row(
        [
            ft.Column([ft.Text("Ventas"), kpi_sales]),
            ft.Column([ft.Text("Gastos"), kpi_expenses]),
            ft.Column([ft.Text("Utilidad operativa"), kpi_profit]),
            ft.Column([ft.Text("Merma"), kpi_merma]),
            ft.Column([ft.Text("Deuda proveedores"), kpi_debt]),
        ],
        wrap=True,
        spacing=24,
    )

    body = ft.Column(
        [
            ft.Text("Dashboard", size=18, weight=ft.FontWeight.BOLD),
            header,
            kpis,
            ft.Text("Top tiendas", weight=ft.FontWeight.BOLD),
            top_stores,
            ft.Text("Top productos", weight=ft.FontWeight.BOLD),
            top_products,
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

    refresh()
    return body

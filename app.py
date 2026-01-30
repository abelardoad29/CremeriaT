import flet as ft

from db import init_db, db_connect, get_setting, set_setting
from ui.dashboard_view import build_dashboard
from ui.sales_view import build_sales_view
from ui.production_view import build_production_view
from ui.transformations_view import build_transformations_view
from ui.merma_view import build_merma_view
from ui.expenses_view import build_expenses_view
from ui.suppliers_view import build_suppliers_view
from ui.settings_view import build_settings_view


def main(page: ft.Page):
    page.title = "Quesería - Offline"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window.min_width = 900
    page.window.min_height = 600

    init_db()
    conn = db_connect()

    tablet_setting = get_setting(conn, "tablet_mode", "1")
    state = {"tablet": tablet_setting == "1"}

    def set_tablet_mode(enabled: bool):
        state["tablet"] = enabled
        page.text_scale_factor = 1.1 if enabled else 1.0
        set_setting(conn, "tablet_mode", "1" if enabled else "0")
        render_view(rail.selected_index)
    state["set_tablet_mode"] = set_tablet_mode

    views = [
        ("Dashboard", ft.Icons.DASHBOARD, build_dashboard),
        ("Ventas", ft.Icons.STORE, build_sales_view),
        ("Producción", ft.Icons.FACTORY, build_production_view),
        ("Transformaciones", ft.Icons.SWAP_HORIZ, build_transformations_view),
        ("Merma", ft.Icons.DELETE_SWEEP, build_merma_view),
        ("Gastos", ft.Icons.RECEIPT_LONG, build_expenses_view),
        ("Proveedores", ft.Icons.LOCAL_DRINK, build_suppliers_view),
        ("Configuración", ft.Icons.SETTINGS, build_settings_view),
    ]

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=80,
        min_extended_width=160,
        destinations=[ft.NavigationRailDestination(icon=icon, label=label) for label, icon, _ in views],
        on_change=lambda e: render_view(e.control.selected_index),
    )

    content = ft.Container(expand=True)

    def render_view(index: int):
        label, _, builder = views[index]
        content.content = builder(page, conn, state)
        page.update()

    page.add(
        ft.Row(
            [
                rail,
                ft.VerticalDivider(width=1),
                ft.Column([content], expand=True),
            ],
            expand=True,
        )
    )

    set_tablet_mode(state["tablet"])

    def on_close(_):
        conn.close()

    page.on_disconnect = on_close


ft.run(main)

import flet as ft

from db import init_db, db_connect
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
    page.window_min_width = 900
    page.window_min_height = 600

    init_db()
    conn = db_connect()

    state = {"tablet": True}

    def set_tablet_mode(enabled: bool):
        state["tablet"] = enabled
        page.text_scale_factor = 1.1 if enabled else 1.0
        render_view(rail.selected_index)

    tablet_switch = ft.Switch(label="Modo tablet", value=True, on_change=lambda e: set_tablet_mode(e.control.value))

    views = [
        ("Dashboard", ft.icons.DASHBOARD, build_dashboard),
        ("Ventas", ft.icons.STORE, build_sales_view),
        ("Producción", ft.icons.FACTORY, build_production_view),
        ("Transformaciones", ft.icons.SWAP_HORIZ, build_transformations_view),
        ("Merma", ft.icons.DELETE_SWEEP, build_merma_view),
        ("Gastos", ft.icons.RECEIPT_LONG, build_expenses_view),
        ("Proveedores", ft.icons.LOCAL_DRINK, build_suppliers_view),
        ("Configuración", ft.icons.SETTINGS, build_settings_view),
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
                ft.Column([tablet_switch, content], expand=True),
            ],
            expand=True,
        )
    )

    render_view(0)

    def on_close(_):
        conn.close()

    page.on_disconnect = on_close


ft.app(target=main)

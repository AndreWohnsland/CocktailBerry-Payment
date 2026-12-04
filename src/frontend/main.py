from pathlib import Path

from nicegui import app, ui

from src.frontend.components import ApiStatus
from src.frontend.core.config import config as cfg
from src.frontend.i18n.translator import translations as t
from src.frontend.navigation import Navigator
from src.frontend.services import NFCService
from src.frontend.tabs.config_tab import build_config_tab
from src.frontend.tabs.create_tab import build_create_tab
from src.frontend.tabs.history_tab import build_history_tab
from src.frontend.tabs.manage_tab import build_manage_tab
from src.frontend.tabs.topup_tab import build_topup_tab
from src.frontend.theme import apply_theme

static_file_path = Path(__file__).parent / "static"

APP_NAME = "CocktailBerry Payment Manager"


def _ui() -> None:
    # Apply theme before creating any UI elements
    apply_theme()

    service = NFCService()
    app.on_shutdown(service.aclose)
    app.add_static_files("/static", static_file_path)
    ui.button.default_classes("rounded-lg")

    with (
        ui.header().classes("bg-surface border-b border-[#2d2d2d] px-4 py-0"),
        ui.row().classes("w-full max-w-[1200px] mx-auto min-h-16 items-center no-wrap gap-4"),
    ):
        with ui.row().classes("items-center no-wrap gap-2.5 flex-1 basis-0"):
            ui.image("/static/berry.svg").classes("w-7 h-7").props(f'alt="{t.app_name}"')
            ui.label(t.app_name).classes("hide-sm text-[17px] font-bold whitespace-nowrap").props('aria-hidden="true"')
        with ui.tabs().classes("app-tabs").props("no-caps inline-label dense indicator-color=transparent") as tabs:
            tab_topup = ui.tab(t.tab_top_up, icon="payments")
            tab_create = ui.tab(t.tab_create, icon="person_add")
            tab_history = ui.tab(t.tab_history, icon="history_toggle_off")
            tab_manage = ui.tab(t.tab_manage, icon="manage_accounts")
            if cfg.can_change_settings:
                tab_config = ui.tab(t.tab_config, icon="settings")
        with ui.row().classes("flex-1 basis-0 justify-end"):
            ApiStatus(service)

    navigator = Navigator(tabs)
    with ui.tab_panels(tabs, value=tab_topup).classes("w-full max-w-[760px] mx-auto"):
        build_topup_tab(tab_topup, service, navigator)
        build_create_tab(tab_create, service, navigator)
        build_history_tab(tab_history, service, navigator)
        build_manage_tab(tab_manage, service, navigator)
        if cfg.can_change_settings:
            build_config_tab(tab_config)


def start_nicegui() -> None:
    ui.run(
        _ui,
        title=APP_NAME,
        reload=cfg.dev_mode,
        native=cfg.native_mode,
        fullscreen=cfg.full_screen,
        window_size=(1280, 860) if cfg.native_mode and not cfg.full_screen else None,
        favicon=static_file_path / "favicon.ico",
        language="en-US" if cfg.language == "en" else cfg.language,  # type: ignore[arg-type]  # ty:ignore[invalid-argument-type]
    )

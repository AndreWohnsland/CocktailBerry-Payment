import platform
from collections.abc import Callable
from typing import Any

import httpx
from nicegui import ui
from nicegui.elements.mixins.value_element import ValueElement
from nicegui.elements.tabs import Tab

from src.frontend.core.config import config as cfg
from src.frontend.core.payment_api import Err, PaymentApi
from src.frontend.i18n.translator import translations as t
from src.shared.helpers import read_env_file, set_user_env_vars, write_env_file

LANGUAGES = {"en": "English", "de": "Deutsch"}


def _required_text(raw: Any) -> str:
    text = str(raw or "").strip()
    if not text:
        raise ValueError
    return text


def _required_number(kind: type[int] | type[float]) -> Callable[[Any], Any]:
    def convert(raw: Any) -> Any:
        if raw is None or raw == "":
            raise ValueError
        return kind(raw)

    return convert


class ConfigTab:
    """Settings form: all fields editable at once, saved together."""

    def __init__(self, tab: Tab) -> None:
        self._fields: dict[str, ValueElement] = {}
        self._labels: dict[str, str] = {}
        self._converters: dict[str, Callable[[Any], Any]] = {}

        with (
            ui.tab_panel(tab).classes("p-0"),
            ui.column().classes("w-full max-w-3xl mx-auto gap-4 px-4 pt-4 pb-10"),
        ):
            self._connection_card()
            self._cards_card()
            self._display_card()
            self._save_bar()

    def _field(self, name: str, label: str, element: ValueElement, convert: Callable[[Any], Any]) -> ValueElement:
        element.on_value_change(self._refresh_bar)
        self._fields[name] = element
        self._labels[name] = label
        self._converters[name] = convert
        return element

    def _text_input(self, name: str, label: str, **kwargs: Any) -> ui.input:
        field = ui.input(label, value=str(getattr(cfg, name)), **kwargs).props("outlined dense")
        field.classes("w-full field-44")
        self._field(name, label, field, _required_text)
        return field

    def _number_input(self, name: str, label: str, kind: type[int] | type[float], **kwargs: Any) -> None:
        field = ui.number(label, value=getattr(cfg, name), min=0, **kwargs).props("outlined dense")
        field.classes("w-full field-44")
        self._field(name, label, field, _required_number(kind))

    def _switch_row(self, name: str, label: str, hint: str) -> None:
        with ui.row().classes("w-full items-center no-wrap gap-4 min-h-[52px]"):
            with ui.column().classes("flex-1 gap-0.5"):
                ui.label(label)
                ui.label(hint).classes("text-sm text-app-secondary")
            self._field(name, label, ui.switch(value=getattr(cfg, name)).props("color=primary"), bool)

    def _connection_card(self) -> None:
        with ui.card().classes("w-full p-5 gap-3.5"):
            with ui.row().classes("w-full items-center gap-2.5"):
                ui.label(t.settings_connection).classes("text-base font-bold flex-1")
                self._test_result = ui.label().classes("text-sm")
                ui.button(t.settings_test, on_click=self._test_connection).props(
                    "outline no-caps color=grey-5"
                ).classes("h-11")
            with ui.element("div").classes("grid grid-cols-3 gap-3 w-full"):
                self._text_input("api_address", t.settings_api_address).classes("col-span-2")
                self._number_input("api_port", t.settings_api_port, int, precision=0)
            self._text_input("api_key", t.settings_api_token, password=True, password_toggle_button=True)

    def _cards_card(self) -> None:
        with ui.card().classes("w-full p-5 gap-3.5"):
            ui.label(t.settings_cards).classes("text-base font-bold")
            with ui.element("div").classes("grid grid-cols-2 gap-3 w-full"):
                self._number_input("default_balance", t.settings_default_amount, float, step=0.5)
                self._number_input("nfc_timeout", t.settings_scan_timeout, float)

    def _display_card(self) -> None:
        with ui.card().classes("w-full p-5 gap-3.5"):
            with ui.row().classes("w-full items-center gap-2.5"):
                ui.label(t.settings_display).classes("text-base font-bold flex-1")
                ui.label(t.settings_restart_hint).classes("text-sm text-app-secondary")
            language = ui.select(LANGUAGES, label=t.settings_language, value=cfg.language).props("outlined dense")
            language.classes("w-full field-44")
            self._field("language", t.settings_language, language, str)
            self._switch_row("native_mode", t.settings_native, t.settings_native_hint)
            self._switch_row("full_screen", t.settings_fullscreen, t.settings_fullscreen_hint)

    def _save_bar(self) -> None:
        self._bar = ui.row().classes(
            "sticky bottom-4 w-full items-center gap-3 rounded-2xl border border-[#3a3a3a] bg-surface-elevated "
            "h-[76px] px-5 shadow-2xl z-10"
        )
        with self._bar:
            self._unsaved_label = ui.label().classes("flex-1 text-sm text-app-secondary")
            self._discard_button = (
                ui.button(t.settings_discard, color="white", on_click=self._discard)
                .props("outline no-caps")
                .classes("h-12 px-6")
            )
            self._save_button = (
                ui.button(t.settings_save, color="primary", on_click=self._save)
                .props("unelevated no-caps")
                .classes("h-12 px-6 text-lg font-bold")
            )
        self._refresh_bar()

    def _current(self, name: str) -> Any:
        """Form value converted to its config type; raises ValueError when invalid."""
        return self._converters[name](self._fields[name].value)

    def _changed(self) -> list[str]:
        changed = []
        for name in self._fields:
            try:
                if self._current(name) != getattr(cfg, name):
                    changed.append(name)
            except ValueError:
                changed.append(name)
        return changed

    def _refresh_bar(self) -> None:
        changed = self._changed()
        self._unsaved_label.text = t.settings_unsaved.format(count=len(changed)) if changed else t.settings_no_changes
        self._discard_button.set_enabled(bool(changed))
        self._save_button.set_enabled(bool(changed))

    def _discard(self) -> None:
        for name, field in self._fields.items():
            field.value = getattr(cfg, name)

    def _save(self) -> None:
        values: dict[str, Any] = {}
        for name in self._changed():
            try:
                values[name] = self._current(name)
            except ValueError:
                ui.notify(t.settings_invalid.format(field=self._labels[name]), type="negative", position="top-right")
                return

        env_values = read_env_file()
        for name, value in values.items():
            setattr(cfg, name, value)
            env_values[name.upper()] = str(value).lower() if isinstance(value, bool) else str(value)
        write_env_file(env_values)
        if platform.system() == "Windows":
            set_user_env_vars({name.upper(): env_values[name.upper()] for name in values})

        self._refresh_bar()
        ui.notify(t.settings_saved, type="positive", position="top-right")

    async def _test_connection(self) -> None:
        try:
            address, port, token = (self._current(n) for n in ("api_address", "api_port", "api_key"))
        except ValueError:
            self._show_test_result(t.settings_invalid.format(field=t.settings_connection), ok=False)
            return
        async with httpx.AsyncClient(base_url=f"{address}:{port}/api", headers={"x-api-key": token}) as client:
            result = await PaymentApi(client).health()
        if isinstance(result, Err):
            self._show_test_result(t.settings_test_failed.format(reason=result.error), ok=False)
        else:
            self._show_test_result(t.settings_test_ok.format(ms=result.data), ok=True)

    def _show_test_result(self, text: str, *, ok: bool) -> None:
        self._test_result.text = text
        self._test_result.classes(replace="text-sm " + ("text-positive" if ok else "text-negative"))


def build_config_tab(tab: Tab) -> ConfigTab:
    return ConfigTab(tab)

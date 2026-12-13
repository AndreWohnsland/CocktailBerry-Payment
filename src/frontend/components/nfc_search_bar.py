"""Reusable NFC search/filter bar for NiceGUI.

A clearable text input with a scan-to-fill button. Behavior-agnostic: it exposes the
value (and the underlying input, for binding) and fires `on_change` on value changes.
Typing is debounced via the input's Quasar `debounce` prop; filling the value from a
scan or a hand-over suppresses the change-handler and then fires `on_change`
immediately — so the debounce applies to typing only.
"""

from collections.abc import Awaitable, Callable
from typing import Any

from nicegui import ui

from src.frontend.i18n.translator import translations as t


class NfcSearchBar:
    """An NFC-id input with scan-to-fill; emits `on_change(value)`."""

    def __init__(
        self,
        label: str,
        scan_label: str,
        on_scan: Callable[[], Awaitable[str | None]],
        on_change: Callable[[str], Any] | None = None,
        debounce_ms: int = 0,
    ) -> None:
        self._on_scan = on_scan
        self._on_change = on_change
        self._suppress = False

        with ui.row().classes("items-center w-full gap-2 flex-nowrap"):
            self.input = (
                ui.input(label, on_change=self._handle_change)
                .props("outlined dense clearable hide-bottom-space")
                .classes("flex-grow field-48")
            )
            with self.input.add_slot("prepend"):
                ui.icon("search").classes("text-app-secondary")
            if debounce_ms > 0:
                self.input.props(f"debounce={debounce_ms}")
            self.scan_button = (
                ui.button(scan_label, icon="nfc", color="primary")
                .props("unelevated no-caps")
                .classes("h-12 px-5 shrink-0 !rounded-xl")
            )
            self.scan_button.on_click(self._scan)

    @property
    def value(self) -> str:
        """Current input text, trimmed."""
        return (self.input.value or "").strip()

    def fill(self, nfc_id: str) -> None:
        """Set the value and fire `on_change` at once, bypassing the debounce."""
        # NiceGUI invokes the change handler synchronously on assignment.
        self._suppress = True
        self.input.value = nfc_id
        self._suppress = False
        if self._on_change is not None:
            self._on_change(self.value)

    def _handle_change(self) -> None:
        if self._suppress or self._on_change is None:
            return
        self._on_change(self.value)

    async def _scan(self) -> None:
        self.scan_button.props("loading")
        self.scan_button.disable()
        self.input.disable()
        try:
            nfc_id = await self._on_scan()
        finally:
            self.scan_button.props(remove="loading")
            self.scan_button.enable()
            self.input.enable()

        if not nfc_id:
            ui.notify(t.card_no_card, type="warning", position="top-right")
            return
        self.fill(nfc_id)

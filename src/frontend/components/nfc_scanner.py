"""Card scanner: a large scan prompt while no card is loaded, then a strip with the card's ID, status and holder.

`on_scan_complete` may be sync or async; it also runs when a card is handed over with
`load()` (e.g. another tab opening this one for a card), so both paths share one flow.
"""

import inspect
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from nicegui import ui

from src.frontend.components.card_id import format_card_id
from src.frontend.components.holder_badge import HolderBadge
from src.frontend.i18n.translator import translations as t

type Tone = Literal["neutral", "warning", "error"]

_TONE_CLASSES: dict[Tone, str] = {
    "neutral": "text-app-secondary",
    "warning": "text-warning",
    "error": "text-negative",
}


class NfcScannerSection:
    def __init__(
        self,
        title: str,
        scan_hint: str,
        on_scan: Callable[[], Awaitable[str | None]],
        on_clear: Callable[[], None] | None = None,
        on_scan_complete: Callable[[str | None], Any] | None = None,
    ) -> None:
        self._scan_hint = scan_hint
        self._on_scan = on_scan
        self._on_clear = on_clear
        self._on_scan_complete = on_scan_complete
        self._nfc_id: str | None = None
        self._tone: Tone = "neutral"

        with ui.card().classes("w-full items-center text-center gap-3 px-8 pt-10 pb-8") as self._idle_view:
            with (
                ui.element("div")
                .classes("w-[88px] h-[88px] rounded-3xl flex items-center justify-center")
                .style("background: rgba(57, 72, 158, 0.3)")
            ):
                self._icon = ui.icon("nfc", size="44px").classes("text-primary-light")
                self._spinner = ui.spinner(size="44px", color="indigo-3")
                self._spinner.visible = False
            ui.label(title).classes("text-2xl font-medium mt-3")
            idle_status = ui.label(t.card_ready).classes("text-[15px] leading-6 text-app-secondary mb-4")
            self._scan_button = (
                ui.button(t.card_scan, icon="nfc", color="primary", on_click=self.scan)
                .props("unelevated no-caps")
                .classes("w-full h-16 text-lg font-bold")
            )

        with ui.card().classes("w-full p-4") as self._card_view, ui.row().classes("w-full items-center gap-4"):
            with ui.element("div").classes("w-12 h-12 rounded-xl bg-surface-elevated flex items-center justify-center"):
                ui.icon("nfc", size="26px").classes("text-app-secondary")
            with ui.column().classes("gap-1 grow min-w-[12rem]"):
                card_status = ui.label().classes("text-[13px] text-app-secondary")
                with ui.row().classes("h-8 items-center gap-2 flex-nowrap"):
                    self._card_label = ui.label().classes("text-[22px] leading-8 font-medium card-id")
                    self._holder = HolderBadge()
            ui.button(t.card_scan_another, icon="nfc", color="white", on_click=self.scan).props(
                "outline no-caps"
            ).classes("h-11 px-4")
            ui.button(icon="close", color=None, on_click=self._clear_scan).props(
                f'flat no-caps aria-label="{t.card_clear}"'
            ).classes("w-11 h-11 text-app-secondary")
        self._status_labels = (idle_status, card_status)
        self._show_idle()

    @property
    def nfc_id(self) -> str | None:
        return self._nfc_id

    async def scan(self) -> None:
        self._clear_scan()
        self._scan_button.disable()
        self._icon.visible = False
        self._spinner.visible = True
        self.set_status(self._scan_hint)
        nfc_id = await self._on_scan()
        self._scan_button.enable()
        self._icon.visible = True
        self._spinner.visible = False
        if not nfc_id:
            self.set_status(t.card_no_card, "warning")
        await self.load(nfc_id)

    async def load(self, nfc_id: str | None) -> None:
        """Show `nfc_id` as the current card and run the completion callback, as if it had been scanned."""
        if nfc_id:
            self._nfc_id = nfc_id
            self._card_label.text = format_card_id(nfc_id)
            self.set_status(t.card_found)
            self._idle_view.visible = False
            self._card_view.visible = True
        if self._on_scan_complete:
            result = self._on_scan_complete(nfc_id)
            if inspect.isawaitable(result):
                await result

    def _clear_scan(self) -> None:
        """Drop the current card here and, through `on_clear`, whatever the tab shows for it."""
        self.reset()
        if self._on_clear:
            self._on_clear()

    def _show_idle(self) -> None:
        self._nfc_id = None
        self.set_holder(None)
        self._card_view.visible = False
        self._idle_view.visible = True

    def set_status(self, text: str, tone: Tone = "neutral") -> None:
        for label in self._status_labels:
            label.text = text
            label.classes(remove=_TONE_CLASSES[self._tone], add=_TONE_CLASSES[tone])
        self._tone = tone

    def set_holder(self, is_adult: bool | None) -> None:
        self._holder.show(is_adult)

    def reset(self) -> None:
        """Back to the idle state, ready for the next scan."""
        self._show_idle()
        self.set_status(t.card_ready)

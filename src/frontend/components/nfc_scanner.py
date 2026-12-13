"""Card strip: one fixed-size row that shows the scan prompt, the scan in progress, the scanned card or a result.

The tab owns the scan button and starts a scan with `scan()`.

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

type Tone = Literal["neutral", "warning", "error", "success"]

_TONE_CLASSES: dict[Tone, str] = {
    "neutral": "text-app-secondary",
    "warning": "text-warning",
    "error": "text-negative",
    "success": "text-positive",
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
        self._title = title
        self._scan_hint = scan_hint
        self._on_scan = on_scan
        self._on_clear = on_clear
        self._on_scan_complete = on_scan_complete
        self._on_link: Callable[[], Any] | None = None
        self._nfc_id: str | None = None
        self._tone: Tone = "neutral"
        self.is_scanning = False

        with (
            ui.card().classes("w-full h-28 px-6 py-0 justify-center"),
            ui.row().classes("w-full items-center gap-5 flex-nowrap"),
        ):
            with ui.element("div").classes("scan-tile") as self._tile:
                self._icon = ui.icon("nfc", size="32px").classes("text-primary-light")
                self._spinner = ui.spinner(size="32px", color="indigo-3")
                self._check = ui.icon("check", size="32px", color="positive")
            with ui.column().classes("gap-1 grow min-w-0"):
                self._status = ui.label().classes("text-[13px] leading-5 text-app-secondary")
                with ui.row().classes("h-9 items-center gap-2.5 flex-nowrap"):
                    self._main = ui.label().classes("text-2xl font-medium truncate")
                    self._holder = HolderBadge()
            with ui.row().classes("items-center gap-1 flex-nowrap") as self._card_controls:
                ui.button(t.card_scan_another, icon="nfc", color="white", on_click=self.scan).props(
                    "outline no-caps"
                ).classes("h-11 px-4")
                ui.button(icon="close", color=None, on_click=self._clear_scan).props(
                    f'flat no-caps aria-label="{t.card_clear}"'
                ).classes("w-11 h-11 text-app-secondary")
            self._link = (
                ui.button(color=None, on_click=self._click_link)
                .props("outline no-caps")
                .classes("h-11 px-4 shrink-0 text-primary-light")
            )
        self.reset()

    @property
    def nfc_id(self) -> str | None:
        return self._nfc_id

    async def scan(self) -> None:
        if self.is_scanning:
            return
        self.is_scanning = True
        self._clear_scan()
        self._show_tile(self._spinner)
        self.set_status(t.card_busy)
        self._main.text = self._scan_hint
        nfc_id = await self._on_scan()
        self.is_scanning = False
        self._show_tile(self._icon)
        if not nfc_id:
            self._main.text = self._title
            self.set_status(t.card_no_card, "warning")
        await self.load(nfc_id)

    async def load(self, nfc_id: str | None) -> None:
        """Show `nfc_id` as the current card and run the completion callback, as if it had been scanned."""
        if nfc_id:
            self._nfc_id = nfc_id
            self._main.text = format_card_id(nfc_id)
            self._main.classes(add="card-id")
            self._show_tile(self._icon)
            self.set_status(t.card_found)
            self.set_link(None)
        if self._on_scan_complete:
            result = self._on_scan_complete(nfc_id)
            if inspect.isawaitable(result):
                await result

    def _clear_scan(self) -> None:
        """Drop the current card here and, through `on_clear`, whatever the tab shows for it."""
        self.reset()
        if self._on_clear:
            self._on_clear()

    def _show_tile(self, shown: ui.element) -> None:
        for element in (self._icon, self._spinner, self._check):
            element.visible = element is shown
        if shown is self._check:
            self._tile.classes(add="done")
        else:
            self._tile.classes(remove="done")

    async def _click_link(self) -> None:
        if self._on_link:
            result = self._on_link()
            if inspect.isawaitable(result):
                await result

    def set_status(self, text: str, tone: Tone = "neutral") -> None:
        self._status.text = text
        self._status.classes(remove=_TONE_CLASSES[self._tone], add=_TONE_CLASSES[tone])
        self._tone = tone

    def set_holder(self, is_adult: bool | None) -> None:
        self._holder.show(is_adult)

    def set_link(self, label: str | None, on_click: Callable[[], Any] | None = None) -> None:
        """Swap the card's scan/clear controls for a single follow-up button; `None` brings the controls back."""
        self._on_link = on_click
        self._link.text = label or ""
        self._link.visible = label is not None
        self._card_controls.visible = label is None and self._nfc_id is not None

    def show_done(self, status: str, link: str, on_link: Callable[[], Any]) -> None:
        """Mark the current card as finished: check mark, `status` in green and one follow-up link."""
        self._show_tile(self._check)
        self.set_status(status, "success")
        self.set_link(link, on_link)

    def reset(self) -> None:
        """Back to the idle state, ready for the next scan."""
        self._nfc_id = None
        self._main.text = self._title
        self._main.classes(remove="card-id")
        self._show_tile(self._icon)
        self.set_holder(None)
        self.set_link(None)
        self.set_status(t.card_ready)

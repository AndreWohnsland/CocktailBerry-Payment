"""Scanned-card strip: the scan/clear controls plus the current card's ID, status line and badge.

`on_scan_complete` may be sync or async; it also runs when a card is handed over with
`load()` (e.g. another tab opening this one for a card), so both paths share one flow.
"""

import inspect
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from nicegui import ui

from src.frontend.components.card_id import format_card_id
from src.frontend.i18n.translator import translations as t

type Tone = Literal["neutral", "warning", "error"]

_TONE_CLASSES: dict[Tone, str] = {
    "neutral": "text-app-secondary",
    "warning": "text-warning",
    "error": "text-negative",
}
_EMPTY_LABEL = "text-xl leading-8 text-app-muted truncate"
_CARD_LABEL = "text-[22px] leading-8 font-medium card-id text-app-primary"


class NfcScannerSection:
    def __init__(
        self,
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

        with ui.card().classes("w-full p-4"), ui.row().classes("w-full items-center gap-4"):
            with ui.element("div").classes("w-12 h-12 rounded-xl bg-surface-elevated flex items-center justify-center"):
                self._icon = ui.icon("nfc", size="26px").classes("text-app-secondary")
                self._spinner = ui.spinner(size="26px", color="grey-5")
                self._spinner.visible = False
            with ui.column().classes("gap-1 grow min-w-[12rem]"):
                self.status_label = ui.label(t.card_ready).classes("text-[13px] text-app-secondary")
                # Fixed height so swapping hint text for a card ID doesn't shift the strip.
                with ui.row().classes("h-8 items-center gap-2 flex-nowrap"):
                    self.card_label = ui.label(t.card_none).classes(_EMPTY_LABEL)
                    self._badge = ui.label().classes(
                        "text-xs font-bold px-2.5 py-0.5 rounded-full bg-surface-elevated text-app-primary"
                    )
                    self._badge.visible = False
            self.scan_button = (
                ui.button(t.card_scan, icon="nfc", color="primary", on_click=self.scan)
                .props("unelevated no-caps")
                .classes("h-11 px-4")
            )
            self.clear_button = (
                ui.button(icon="close", color=None, on_click=self._clear_scan)
                .props(f'flat outline no-caps aria-label="{t.card_clear}"')
                .classes("w-11 h-11 text-app-secondary")
            )
            self.clear_button.visible = False

    @property
    def nfc_id(self) -> str | None:
        return self._nfc_id

    async def scan(self) -> None:
        self._show_empty()
        self.scan_button.props("loading")
        self._icon.visible = False
        self._spinner.visible = True
        self.set_status(t.card_scanning)
        self.card_label.text = self._scan_hint
        nfc_id = await self._on_scan()
        self.scan_button.props(remove="loading")
        self._icon.visible = True
        self._spinner.visible = False
        if not nfc_id:
            self._show_empty()
            self.set_status(t.card_no_card, "warning")
        await self.load(nfc_id)

    async def load(self, nfc_id: str | None) -> None:
        """Show `nfc_id` as the current card and run the completion callback, as if it had been scanned."""
        if nfc_id:
            self._nfc_id = nfc_id
            self.card_label.text = format_card_id(nfc_id)
            self.card_label.classes(replace=_CARD_LABEL)
            self.set_status(t.card_found)
            self._set_has_card(True)
        if self._on_scan_complete:
            result = self._on_scan_complete(nfc_id)
            if inspect.isawaitable(result):
                await result

    def _clear_scan(self) -> None:
        self.reset()
        if self._on_clear:
            self._on_clear()

    def _show_empty(self) -> None:
        self._nfc_id = None
        self.card_label.text = t.card_none
        self.card_label.classes(replace=_EMPTY_LABEL)
        self.set_badge(None)
        self._set_has_card(False)

    def _set_has_card(self, has_card: bool) -> None:
        self.clear_button.visible = has_card
        # With a card on screen, scanning again is secondary to whatever the tab offers for that card.
        self.scan_button.text = t.card_scan_another if has_card else t.card_scan
        if has_card:
            self.scan_button.props("outline color=white")
        else:
            self.scan_button.props("color=primary", remove="outline")

    def set_status(self, text: str, tone: Tone = "neutral") -> None:
        self.status_label.text = text
        self.status_label.classes(remove=_TONE_CLASSES[self._tone], add=_TONE_CLASSES[tone])
        self._tone = tone

    def set_badge(self, text: str | None) -> None:
        self._badge.visible = text is not None
        self._badge.text = text or ""

    def reset(self) -> None:
        """Back to the idle state, ready for the next scan."""
        self._show_empty()
        self.set_status(t.card_ready)
        self.scan_button.enable()

"""The cards handled most recently since the app started, newest first, under a one-line summary."""

from nicegui import ui

from src.frontend.components.card_id import format_card_id
from src.frontend.i18n.translator import translations as t

_SIZE = 5


class SessionList:
    def __init__(self, empty_text: str) -> None:
        self._entries: list[tuple[str, str]] = []
        with ui.column().classes("w-full h-full gap-0") as self.view:
            with ui.row().classes("w-full justify-between text-[13px] text-app-secondary mb-2") as self._header:
                ui.label(t.session_last)
                self._summary = ui.label().classes("num")
            self._rows = ui.column().classes("w-full gap-0")
            self._empty = ui.label(empty_text).classes("m-auto text-[15px] text-app-muted")
        self._header.visible = False

    def add(self, nfc_id: str, detail: str, summary: str) -> None:
        self._entries.append((nfc_id, detail))
        self._empty.visible = False
        self._header.visible = True
        self._summary.text = summary
        self._rows.clear()
        with self._rows:
            for entry_id, entry_detail in self._entries[-_SIZE:][::-1]:
                with ui.row().classes("w-full h-12 items-center justify-between text-[15px] border-t border-[#2d2d2d]"):
                    ui.label(format_card_id(entry_id)).classes("card-id")
                    ui.label(entry_detail).classes("num text-[#d0d0d0]")

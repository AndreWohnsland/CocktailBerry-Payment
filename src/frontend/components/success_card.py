"""Confirmation shown after a card was changed: check mark, a headline naming the card, and its resulting balance."""

from nicegui import ui

from src.frontend.components.card_id import format_card_id


class SuccessCard:
    def __init__(self) -> None:
        with ui.card().classes("w-full items-center text-center gap-3 px-6 py-10"):
            with (
                ui.element("div")
                .classes("w-[72px] h-[72px] rounded-full flex items-center justify-center")
                .style("background: rgba(102, 187, 106, 0.15)")
            ):
                ui.icon("check", size="36px", color="positive")
            with ui.row().classes("items-baseline justify-center gap-x-2 mt-2"):
                self._title_before = ui.label().classes("text-[22px] font-medium text-app-secondary")
                self._card = ui.label().classes("text-[22px] font-medium card-id")
                self._title_after = ui.label().classes("text-[22px] font-medium text-app-secondary")
            self._badge = ui.label().classes(
                "text-[13px] font-bold px-3 py-1 rounded-full bg-surface-elevated text-[#d0d0d0]"
            )
            self._caption = ui.label().classes("text-[13px] text-app-secondary mt-2")
            self._balance = ui.label().classes("text-[56px] font-bold num leading-none")
            self._note = ui.label().classes("text-sm text-app-muted num")

    def show(self, title: str, nfc_id: str, caption: str, balance: float, note: str, badge: str | None = None) -> None:
        """`title` is a sentence containing the grouped card ID, which is set off in monospace."""
        card_id = format_card_id(nfc_id)
        before, _, after = title.partition(card_id)
        for label, text in ((self._title_before, before.strip()), (self._title_after, after.strip())):
            label.text = text
            label.visible = bool(text)
        self._card.text = card_id
        self._badge.text = badge or ""
        self._badge.visible = badge is not None
        self._caption.text = caption
        self._balance.text = f"€{balance:.2f}"
        self._note.text = note

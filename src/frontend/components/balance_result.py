"""A card's balance shown large and centred, with a caption above and two optional lines below."""

from nicegui import ui


class BalanceResult:
    def __init__(self) -> None:
        with ui.column().classes("w-full h-full items-center justify-center text-center gap-2") as self.view:
            self._caption = ui.label().classes("text-[13px] text-app-secondary")
            self._balance = ui.label().classes("text-[56px] font-bold num leading-none")
            # Fixed line heights so an empty line keeps the balance where it is.
            self._note = ui.label().classes("h-5 text-sm text-app-muted num")
            self._summary = ui.label().classes("h-5 mt-2 text-[13px] text-app-secondary num")

    def show(self, caption: str, balance: float, note: str = "", summary: str = "") -> None:
        self._caption.text = caption
        self._balance.text = f"€{balance:.2f}"
        self._note.text = note
        self._summary.text = summary

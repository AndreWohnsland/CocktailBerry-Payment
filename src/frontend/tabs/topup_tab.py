from nicegui import ui
from nicegui.elements.tabs import Tab

from src.frontend.components import AmountSelector, NfcScannerSection, SuccessCard, format_card_id
from src.frontend.core.config import config as cfg
from src.frontend.i18n.translator import translations as t
from src.frontend.models.nfc import Nfc
from src.frontend.navigation import Navigator
from src.frontend.services import NFCService, is_err, is_success

PRESETS = [5, 10, 20, 50]
SESSION_LIST_SIZE = 3


class TopUpTab:
    """Top-Up tab: scan a card, add an amount, then show the result. The session's recent top-ups stay listed."""

    def __init__(self, service: NFCService, tab: Tab, navigator: Navigator) -> None:
        self.service = service
        self._navigator = navigator
        self._done_nfc_id = ""
        self._card: Nfc | None = None
        self._session: list[tuple[str, float]] = []
        scan_hint = t.card_simulating if service.mock_nfc_enabled else t.card_scanning

        with ui.tab_panel(tab).classes("flex flex-col gap-4"):
            self._scan_view = ui.column().classes("w-full gap-4")
            with self._scan_view:
                self.nfc_scanner = NfcScannerSection(
                    title=t.topup_scan_title,
                    scan_hint=scan_hint,
                    on_scan=service.nfc.one_shot,
                    on_clear=self._hide_cards,
                    on_scan_complete=self._on_scan_complete,
                )
                self._register_button = (
                    ui.button(t.card_register, icon="person_add", color="primary", on_click=self._open_create)
                    .props("unelevated no-caps")
                    .classes("self-start h-11 px-4")
                )
                self._register_button.visible = False

                self._balance_card = ui.card().classes("w-full p-5")
                with self._balance_card, ui.element("div").classes("w-full grid grid-cols-[1fr_auto_1fr] items-center"):
                    self._current_label = self._balance_column(t.topup_current)
                    ui.icon("arrow_right_alt", size="40px").classes("text-app-muted")
                    self._after_label = self._balance_column(t.topup_after)

                self._amount_card = ui.card().classes("w-full p-5 gap-4")
                with self._amount_card:
                    self.amount_selector = AmountSelector(
                        presets=PRESETS, initial_value=cfg.default_balance, on_change=self._on_amount_change
                    )
                    self._add_button = (
                        ui.button(color="secondary", on_click=self._add_to_card)
                        .props("unelevated no-caps")
                        .classes("w-full h-[60px] text-lg font-bold")
                    )

            self._done_view = ui.column().classes("w-full gap-4")
            self._done_view.visible = False
            with self._done_view:
                self._build_done_view()

            with ui.card().classes("w-full px-5 py-4 gap-1") as self._session_card:
                with ui.row().classes("w-full justify-between text-[13px] text-app-secondary mb-1.5"):
                    self._session_title = ui.label()
                    self._session_total = ui.label().classes("num")
                self._session_rows = ui.column().classes("w-full gap-0")
        self._hide_cards()

        navigator.register("top_up", tab, self.open_card)

    @staticmethod
    def _balance_column(caption: str) -> ui.label:
        with ui.column().classes("items-center gap-1"):
            ui.label(caption).classes("text-[13px] text-app-secondary")
            return ui.label().classes("text-[28px] font-bold num")

    def _build_done_view(self) -> None:
        self._done_card = SuccessCard()

        ui.button(t.topup_scan_next, icon="nfc", color="primary", on_click=self._scan_next).props(
            "unelevated no-caps"
        ).classes("w-full h-[60px] text-lg font-bold")
        ui.button(
            t.topup_view_history, color=None, on_click=lambda: self._navigator.open("history", self._done_nfc_id)
        ).props("flat no-caps").classes("self-center min-h-11 text-[15px] text-primary-light")

    async def open_card(self, nfc_id: str) -> None:
        self._show_scan_view()
        await self.nfc_scanner.load(nfc_id)

    async def _on_scan_complete(self, nfc_id: str | None) -> None:
        self._hide_cards()
        if not nfc_id:
            return
        result = await self.service.get_nfc(nfc_id)
        if is_err(result):
            self.nfc_scanner.set_status(result.error, "error")
            return
        card = result.data if is_success(result) else None
        if card is None:
            self.nfc_scanner.set_status(t.card_not_registered.format(nfc_id=format_card_id(nfc_id)), "warning")
            self._register_button.visible = True
            return
        self._card = card
        self.nfc_scanner.set_holder(card.is_adult)
        self.amount_selector.reset(cfg.default_balance)
        self._balance_card.visible = True
        self._amount_card.visible = True
        self._session_card.visible = False

    def _hide_cards(self) -> None:
        self._card = None
        self._register_button.visible = False
        self._balance_card.visible = False
        self._amount_card.visible = False
        # The session's top-ups stay in view between cards, and step aside while one is being topped up.
        self._session_card.visible = bool(self._session)

    async def _open_create(self) -> None:
        if nfc_id := self.nfc_scanner.nfc_id:
            await self._navigator.open("create", nfc_id)

    def _on_amount_change(self, amount: float) -> None:
        self._add_button.text = t.topup_add_to_card.format(amount=amount)
        self._add_button.set_enabled(amount > 0)
        if self._card:
            self._current_label.text = f"€{self._card.balance:.2f}"
            self._after_label.text = f"€{self._card.balance + amount:.2f}"

    async def _add_to_card(self) -> None:
        card = self._card
        if not card:
            return
        amount = self.amount_selector.value
        self._add_button.disable()
        self.nfc_scanner.set_status(t.topup_adding)
        result = await self.service.update_balance(card.nfc_id, amount)
        self._add_button.enable()
        if is_success(result):
            self._show_success(card, amount, result.data)
        elif is_err(result):
            ui.notify(result.error, type="negative", position="top-right")
            self.nfc_scanner.set_status(t.topup_failed, "error")

    def _show_success(self, card: Nfc, amount: float, updated: Nfc) -> None:
        self._session.append((card.nfc_id, amount))
        self._done_nfc_id = card.nfc_id
        self._done_card.show(
            title=t.topup_done_title.format(amount=amount, nfc_id=format_card_id(card.nfc_id)),
            nfc_id=card.nfc_id,
            caption=t.topup_new_balance,
            balance=updated.balance,
            note=t.topup_was.format(balance=card.balance),
        )

        recent = self._session[-SESSION_LIST_SIZE:][::-1]
        self._session_title.text = t.topup_session.format(count=len(recent))
        self._session_total.text = t.topup_session_total.format(
            count=len(self._session), total=sum(a for _, a in self._session)
        )
        self._session_rows.clear()
        with self._session_rows:
            for i, (nfc_id, session_amount) in enumerate(recent):
                border = "" if i == len(recent) - 1 else "border-b border-[#2d2d2d]"
                with ui.row().classes(f"w-full justify-between py-2 text-[15px] {border}"):
                    ui.label(format_card_id(nfc_id)).classes("card-id")
                    ui.label(f"+ €{session_amount:.2f}").classes("num text-[#d0d0d0]")

        self._scan_view.visible = False
        self._done_view.visible = True
        self._session_card.visible = True

    def _show_scan_view(self) -> None:
        self._done_view.visible = False
        self._scan_view.visible = True

    async def _scan_next(self) -> None:
        self._show_scan_view()
        await self.nfc_scanner.scan()


def build_topup_tab(tab: Tab, service: NFCService, navigator: Navigator) -> TopUpTab:
    return TopUpTab(service, tab, navigator)

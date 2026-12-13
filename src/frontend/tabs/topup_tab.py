from nicegui import ui
from nicegui.elements.tabs import Tab

from src.frontend.components import AmountSelector, BalanceResult, NfcScannerSection, SessionList, format_card_id
from src.frontend.core.config import config as cfg
from src.frontend.i18n.translator import translations as t
from src.frontend.models.nfc import Nfc
from src.frontend.navigation import Navigator
from src.frontend.services import NFCService, is_err, is_success

PRESETS = [5, 10, 20, 50]
_ACTION = "grow h-16 text-lg font-bold"


class TopUpTab:
    """Top-Up tab: scan a card, add an amount, see the result.

    The card strip, the body and the action row keep their size in every state; only their content changes.
    """

    def __init__(self, service: NFCService, tab: Tab, navigator: Navigator) -> None:
        self.service = service
        self._navigator = navigator
        self._card: Nfc | None = None
        self._session_count = 0
        self._session_total = 0.0
        scan_hint = t.card_simulating if service.mock_nfc_enabled else t.card_scanning

        with ui.tab_panel(tab).classes("flex flex-col gap-4"):
            self.nfc_scanner = NfcScannerSection(
                title=t.topup_scan_title,
                scan_hint=scan_hint,
                on_scan=service.nfc.one_shot,
                on_clear=self._show_idle,
                on_scan_complete=self._on_scan_complete,
            )
            with ui.card().classes("w-full h-[332px] p-6"):
                self._session = SessionList(t.topup_session_empty)
                with ui.column().classes("w-full h-full justify-between") as self._amount_view:
                    with ui.element("div").classes("w-full h-[60px] grid grid-cols-[1fr_auto_1fr] items-center"):
                        self._current_label = self._balance_column(t.topup_current)
                        ui.icon("arrow_right_alt", size="36px").classes("text-app-muted")
                        self._after_label = self._balance_column(t.topup_after)
                    self.amount_selector = AmountSelector(
                        presets=PRESETS, initial_value=cfg.default_balance, on_change=self._on_amount_change
                    )
                self._result = BalanceResult()
                with ui.column().classes("w-full h-full items-center justify-center gap-2") as self._unregistered_view:
                    ui.label(t.topup_unregistered).classes("text-xl font-medium")
                    ui.label(t.topup_unregistered_hint).classes("text-[13px] text-app-secondary")
            with ui.row().classes("w-full h-16 gap-3 flex-nowrap"):
                self._scan_button = (
                    ui.button(icon="nfc", color="primary", on_click=self.nfc_scanner.scan)
                    .props("unelevated no-caps")
                    .classes(_ACTION)
                )
                self._add_button = (
                    ui.button(color="secondary", on_click=self._add_to_card)
                    .props("unelevated no-caps")
                    .classes(_ACTION)
                )
                self._register_button = (
                    ui.button(t.card_register, icon="person_add", color="primary", on_click=self._open_create)
                    .props("unelevated no-caps")
                    .classes(_ACTION)
                )
        self._show_idle()
        navigator.register("top_up", tab, self.nfc_scanner.load)

    @staticmethod
    def _balance_column(caption: str) -> ui.label:
        with ui.column().classes("items-center gap-0"):
            ui.label(caption).classes("text-[13px] text-app-secondary")
            return ui.label().classes("text-[28px] leading-9 font-bold num")

    def _show(self, body: ui.element, action: ui.button) -> None:
        for view in (self._session.view, self._amount_view, self._result.view, self._unregistered_view):
            view.visible = view is body
        for button in (self._scan_button, self._add_button, self._register_button):
            button.visible = button is action

    def _show_idle(self) -> None:
        self._card = None
        self._scan_button.text = t.card_scan
        self._scan_button.set_enabled(not self.nfc_scanner.is_scanning)
        self._show(self._session.view, self._scan_button)

    async def _on_scan_complete(self, nfc_id: str | None) -> None:
        self._show_idle()
        if not nfc_id:
            return
        result = await self.service.get_nfc(nfc_id)
        if is_err(result):
            self.nfc_scanner.set_status(result.error, "error")
            return
        card = result.data if is_success(result) else None
        if card is None:
            self.nfc_scanner.set_status(t.card_not_registered.format(nfc_id=format_card_id(nfc_id)), "warning")
            self._show(self._unregistered_view, self._register_button)
            return
        self._card = card
        self.nfc_scanner.set_holder(card.is_adult)
        self.amount_selector.reset(cfg.default_balance)
        self._show(self._amount_view, self._add_button)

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
            self._show_done(card, amount, result.data)
        elif is_err(result):
            ui.notify(result.error, type="negative", position="top-right")
            self.nfc_scanner.set_status(t.topup_failed, "error")

    def _show_done(self, card: Nfc, amount: float, updated: Nfc) -> None:
        self._session_count += 1
        self._session_total += amount
        summary = t.topup_session_total.format(count=self._session_count, total=self._session_total)
        self._session.add(card.nfc_id, f"+ €{amount:.2f}", summary)
        self.nfc_scanner.show_done(
            t.topup_added.format(amount=amount),
            link=t.topup_view_history,
            on_link=lambda: self._navigator.open("history", card.nfc_id),
        )
        self._result.show(t.topup_new_balance, updated.balance, t.topup_was.format(balance=card.balance), summary)
        self._scan_button.text = t.topup_scan_next
        self._show(self._result.view, self._scan_button)


def build_topup_tab(tab: Tab, service: NFCService, navigator: Navigator) -> TopUpTab:
    return TopUpTab(service, tab, navigator)

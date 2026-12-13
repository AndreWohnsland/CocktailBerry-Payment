from collections.abc import Callable
from typing import Any

from nicegui import ui
from nicegui.elements.tabs import Tab

from src.frontend.components import AmountSelector, BalanceResult, NfcScannerSection, SessionList
from src.frontend.core.config import config as cfg
from src.frontend.i18n.translator import translations as t
from src.frontend.models.nfc import Nfc
from src.frontend.navigation import Navigator
from src.frontend.services import NFCService, is_err, is_success

_HOLDER_SELECTED = "border-[#8c9eff] bg-[rgba(57,72,158,0.45)]"
_HOLDER_UNSELECTED = "border-[#2d2d2d] bg-[#2d2d2d]"
_ACTION = "grow basis-0 h-16 text-lg font-bold"


class CreateTab:
    """Create tab: register a scanned card, or reset one that already exists.

    The card strip, the body and the action row keep their size in every state; only their content changes.
    """

    def __init__(self, service: NFCService, tab: Tab, navigator: Navigator) -> None:
        self.service = service
        self.navigator = navigator
        self._existing: Nfc | None = None
        self._is_adult = True
        self._session_count = 0
        scan_hint = t.card_simulating if service.mock_nfc_enabled else t.card_scanning

        with ui.tab_panel(tab).classes("flex flex-col gap-4"):
            self.nfc_scanner = NfcScannerSection(
                title=t.create_scan_title,
                scan_hint=scan_hint,
                on_scan=service.nfc.one_shot,
                on_clear=self._show_idle,
                on_scan_complete=self._on_scan_complete,
            )
            with ui.card().classes("w-full h-[332px] p-6"):
                self._session = SessionList(t.create_session_empty)
                with ui.column().classes("w-full h-full gap-3") as self._form:
                    self._build_form()
                # The balance of a card that already exists, and of one just saved.
                self._result = BalanceResult()
                # Sits over the right half of the body, directly above the reset button it explains.
                self._reset_hint = ui.label(t.create_reset_hint).classes(
                    "absolute bottom-4 right-0 w-1/2 px-4 text-center text-[13px] text-app-secondary"
                )
            with ui.row().classes("w-full h-16 gap-3 flex-nowrap"):
                self._scan_button = self._action(self.nfc_scanner.scan, "primary", icon="nfc")
                self._save_button = self._action(self._save, "secondary")
                self._top_up_button = self._action(self._open_top_up, "primary", t.create_top_up_instead)
                self._reset_button = self._action(self._show_form, "negative", t.create_reset_open).props("outline")
        self._show_idle()
        navigator.register("create", tab, self.nfc_scanner.load)

    @staticmethod
    def _action(on_click: Callable[[], Any], color: str, text: str = "", icon: str | None = None) -> ui.button:
        return ui.button(text, icon=icon, color=color, on_click=on_click).props("unelevated no-caps").classes(_ACTION)

    def _build_form(self) -> None:
        ui.label(t.create_holder).classes("text-[13px] text-app-secondary")
        with ui.grid(columns=2).classes("w-full gap-2.5"):
            self._holder_buttons = {
                True: self._holder_button(True, t.holder_adult, t.create_adult_hint),
                False: self._holder_button(False, t.holder_minor, t.create_minor_hint),
            }
        self._balance_caption = ui.label().classes("text-[13px] text-app-secondary mt-1")
        self._amount = AmountSelector(
            presets=[0, 5, 10, 20, 50, 100],
            initial_value=cfg.default_balance,
            on_change=lambda _: self._update_save_button(),
        )

    def _holder_button(self, is_adult: bool, title: str, hint: str) -> ui.button:
        button = (
            ui.button(color=None, on_click=lambda: self._set_holder(is_adult))
            .props("flat no-caps align=left")
            .classes("h-16 px-4 border-2 border-solid rounded-xl normal-case")
        )
        with button, ui.column().classes("items-start gap-0.5"):
            ui.label(title).classes("text-base font-bold")
            ui.label(hint).classes("text-[13px] text-app-secondary font-normal")
        return button

    def _set_holder(self, is_adult: bool) -> None:
        self._is_adult = is_adult
        for value, button in self._holder_buttons.items():
            selected = value == is_adult
            button.classes(add=_HOLDER_SELECTED if selected else _HOLDER_UNSELECTED)
            button.classes(remove=_HOLDER_UNSELECTED if selected else _HOLDER_SELECTED)
            button.props(f'aria-pressed="{str(selected).lower()}"')

    def _show(self, body: ui.element, *actions: ui.button) -> None:
        for view in (self._session.view, self._form, self._result.view):
            view.visible = view is body
        for button in (self._scan_button, self._save_button, self._top_up_button, self._reset_button):
            button.visible = button in actions
        self._reset_hint.visible = self._reset_button in actions

    def _show_idle(self) -> None:
        self._existing = None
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
        elif is_success(result):
            self._existing = result.data
            if self._existing:
                self.nfc_scanner.set_holder(self._existing.is_adult)
                self._result.show(t.balance, self._existing.balance)
                self._show_choices()
            else:
                self._show_form()

    def _show_choices(self) -> None:
        """Offer the two things to do with a card that is already registered: top it up, or reset it."""
        self.nfc_scanner.set_link(None)
        self.nfc_scanner.set_status(t.create_exists, "warning")
        self._show(self._result.view, self._top_up_button, self._reset_button)

    def _show_form(self) -> None:
        self._set_holder(self._existing.is_adult if self._existing else True)
        self._amount.reset(cfg.default_balance)
        self._balance_caption.text = t.topup_new_balance if self._existing else t.create_starting_balance
        if self._existing:
            holder = t.holder_adult if self._existing.is_adult else t.holder_minor
            self.nfc_scanner.set_status(
                t.create_reset_now.format(holder=holder, balance=self._existing.balance), "warning"
            )
            self.nfc_scanner.set_link(t.cancel, self._show_choices)
        self._show(self._form, self._save_button)

    def _update_save_button(self) -> None:
        if self._existing is None:
            self._save_button.props("color=secondary").set_text(t.create_card)
        else:
            self._save_button.props("color=negative").set_text(t.create_reset_cta.format(amount=self._amount.value))

    async def _open_top_up(self) -> None:
        if nfc_id := self.nfc_scanner.nfc_id:
            await self.navigator.open("top_up", nfc_id)

    async def _save(self) -> None:
        nfc_id = self.nfc_scanner.nfc_id
        assert nfc_id
        save = self.service.update_nfc if self._existing else self.service.create_nfc

        self._save_button.disable()
        self.nfc_scanner.set_status(t.create_creating)
        result = await save(nfc_id=nfc_id, is_adult=self._is_adult, balance=self._amount.value)
        self._save_button.enable()
        if is_err(result):
            self.nfc_scanner.set_status(result.error, "error")
            ui.notify(result.error, type="negative", position="top-right")
            return
        self._show_done(nfc_id, previous=self._existing)

    def _show_done(self, nfc_id: str, previous: Nfc | None) -> None:
        self._session_count += 1
        holder = t.holder_adult if self._is_adult else t.holder_minor
        summary = t.create_session_total.format(count=self._session_count)
        self._session.add(nfc_id, f"{holder} · €{self._amount.value:.2f}", summary)
        self.nfc_scanner.set_holder(self._is_adult)
        self.nfc_scanner.show_done(
            t.create_reset_done if previous else t.create_done,
            link=t.create_top_up_instead,
            on_link=lambda: self.navigator.open("top_up", nfc_id),
        )
        self._result.show(
            t.topup_new_balance if previous else t.create_starting_balance,
            self._amount.value,
            t.topup_was.format(balance=previous.balance) if previous else "",
            summary,
        )
        self._scan_button.text = t.create_register_next
        self._show(self._result.view, self._scan_button)


def build_create_tab(tab: Tab, service: NFCService, navigator: Navigator) -> CreateTab:
    return CreateTab(service, tab, navigator)

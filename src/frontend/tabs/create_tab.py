from nicegui import ui
from nicegui.elements.tabs import Tab

from src.frontend.components import AmountSelector, NfcScannerSection, SuccessCard, format_card_id
from src.frontend.core.config import config as cfg
from src.frontend.i18n.translator import translations as t
from src.frontend.models.nfc import Nfc
from src.frontend.navigation import Navigator
from src.frontend.services import NFCService, is_err, is_success

_HOLDER_SELECTED = "border-[#8c9eff] bg-[rgba(57,72,158,0.45)]"
_HOLDER_UNSELECTED = "border-[#2d2d2d] bg-[#2d2d2d]"


class CreateTab:
    """Create tab: register a scanned card, or reset one that already exists."""

    def __init__(self, service: NFCService, tab: Tab, navigator: Navigator) -> None:
        self.service = service
        self.navigator = navigator
        self._existing: Nfc | None = None
        self._is_adult = True
        self._done_nfc_id = ""
        scan_hint = t.card_simulating if service.mock_nfc_enabled else t.card_scanning

        with ui.tab_panel(tab):
            with ui.column().classes("w-full gap-4") as self._scan_view:
                self.nfc_scanner = NfcScannerSection(
                    title=t.create_scan_title,
                    scan_hint=scan_hint,
                    on_scan=service.nfc.one_shot,
                    on_clear=self._hide_content,
                    on_scan_complete=self._on_scan_complete,
                )
                self._content = ui.column().classes("w-full gap-4")
                with self._content:
                    self._build_existing_card()
                    self._build_form_card()
                    self._cta = ui.button(color="secondary", on_click=self._save).props("unelevated no-caps")
                    self._cta.classes("w-full h-[60px] text-lg font-bold")
            with ui.column().classes("w-full gap-4") as self._done_view:
                self._build_done_view()
        self._content.visible = False
        self._done_view.visible = False
        navigator.register("create", tab, self.open_card)

    def _build_done_view(self) -> None:
        self._done_card = SuccessCard()
        ui.button(t.create_register_next, icon="nfc", color="primary", on_click=self._register_next).props(
            "unelevated no-caps"
        ).classes("w-full h-[60px] text-lg font-bold")
        ui.button(
            t.create_top_up_instead, color=None, on_click=lambda: self.navigator.open("top_up", self._done_nfc_id)
        ).props("flat no-caps").classes("self-center min-h-11 text-[15px] text-primary-light")

    async def open_card(self, nfc_id: str) -> None:
        self._show_scan_view()
        await self.nfc_scanner.load(nfc_id)

    def _build_existing_card(self) -> None:
        """Offer the two things to do with a card that is already registered: top it up, or reset it."""
        with ui.card().classes("w-full p-5 gap-4") as self._existing_card:
            with ui.column().classes("gap-1"):
                ui.label(t.balance).classes("text-[13px] text-app-secondary")
                self._balance_label = ui.label().classes("text-5xl font-bold num leading-none")
            with ui.grid(columns=2).classes("w-full gap-3"):
                ui.button(t.create_top_up_instead, color="primary", on_click=self._open_top_up).props(
                    "unelevated no-caps"
                ).classes("h-[60px] text-lg font-bold")
                ui.button(t.create_reset_open, color="negative", on_click=lambda: self._set_resetting(True)).props(
                    "outline no-caps"
                ).classes("h-[60px] text-lg font-bold")
            ui.label(t.create_reset_hint).classes("text-[13px] text-app-secondary")

    def _build_form_card(self) -> None:
        with ui.card().classes("w-full p-4 gap-4") as self._form_card:
            with ui.row().classes("w-full items-center justify-between") as self._reset_header:
                with ui.column().classes("gap-1"):
                    ui.label(t.create_reset).classes("text-lg font-bold")
                    self._reset_now = ui.label().classes("text-[13px] text-app-secondary num")
                ui.button(t.cancel, color=None, on_click=lambda: self._set_resetting(False)).props(
                    "flat no-caps"
                ).classes("h-11 px-4 text-primary-light")
            ui.label(t.create_holder).classes("text-[13px] text-app-secondary")
            with ui.grid(columns=2).classes("w-full gap-2.5"):
                self._holder_buttons = {
                    True: self._holder_button(True, t.holder_adult, t.create_adult_hint),
                    False: self._holder_button(False, t.holder_minor, t.create_minor_hint),
                }
            self._balance_caption = ui.label().classes("text-[13px] text-app-secondary mt-2")
            self._amount = AmountSelector(
                presets=[0, 5, 10, 20, 50, 100],
                initial_value=cfg.default_balance,
                on_change=lambda _: self._update_cta(),
            )

    def _holder_button(self, is_adult: bool, title: str, hint: str) -> ui.button:
        button = (
            ui.button(color=None, on_click=lambda: self._set_holder(is_adult))
            .props("flat no-caps align=left")
            .classes("min-h-16 px-4 border-2 border-solid rounded-xl normal-case")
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

    def _set_resetting(self, resetting: bool) -> None:
        """Swap an existing card's two choices for the form once reset is chosen, and back on cancel."""
        show_form = self._existing is None or resetting
        self._existing_card.visible = not show_form
        self._form_card.visible = self._cta.visible = show_form
        self._reset_header.visible = resetting
        self._balance_caption.text = t.topup_new_balance if resetting else t.create_starting_balance
        self._update_cta()

    def _update_cta(self) -> None:
        if self._existing is None:
            self._cta.props("color=secondary").set_text(t.create_card)
        else:
            self._cta.props("color=negative").set_text(t.create_reset_cta.format(amount=self._amount.value))
        self._cta.enable()

    async def _on_scan_complete(self, nfc_id: str | None) -> None:
        if not nfc_id:
            return
        result = await self.service.get_nfc(nfc_id)
        if is_err(result):
            self.nfc_scanner.set_status(result.error, "error")
        elif is_success(result):
            self._show_content(result.data)

    def _show_content(self, existing: Nfc | None) -> None:
        self._existing = existing
        self._set_holder(self._existing.is_adult if self._existing else True)
        self._amount.reset(cfg.default_balance)
        if self._existing:
            self.nfc_scanner.set_status(t.create_exists, "warning")
            self.nfc_scanner.set_holder(self._existing.is_adult)
            self._balance_label.text = f"€{self._existing.balance:.2f}"
            self._reset_now.text = t.create_reset_now.format(
                holder=t.holder_adult if self._existing.is_adult else t.holder_minor, balance=self._existing.balance
            )
        self._set_resetting(False)
        self._content.visible = True

    def _hide_content(self) -> None:
        self._content.visible = False
        self._existing = None

    async def _open_top_up(self) -> None:
        if nfc_id := self.nfc_scanner.nfc_id:
            await self.navigator.open("top_up", nfc_id)

    async def _save(self) -> None:
        nfc_id = self.nfc_scanner.nfc_id
        assert nfc_id
        is_reset = self._existing is not None
        save = self.service.update_nfc if is_reset else self.service.create_nfc

        self._cta.disable()
        self.nfc_scanner.set_status(t.create_creating)
        result = await save(nfc_id=nfc_id, is_adult=self._is_adult, balance=self._amount.value)
        if is_err(result):
            self.nfc_scanner.set_status(result.error, "error")
            ui.notify(result.error, type="negative", position="top-right")
            self._cta.enable()
            return

        self._show_done(nfc_id, previous=self._existing)

    def _show_done(self, nfc_id: str, previous: Nfc | None) -> None:
        self._done_nfc_id = nfc_id
        title = t.create_reset_done_title if previous else t.create_done_title
        self._done_card.show(
            title=title.format(nfc_id=format_card_id(nfc_id)),
            nfc_id=nfc_id,
            caption=t.topup_new_balance if previous else t.create_starting_balance,
            balance=self._amount.value,
            note=t.topup_was.format(balance=previous.balance) if previous else "",
            is_adult=self._is_adult,
        )
        self.nfc_scanner.reset()
        self._hide_content()
        self._scan_view.visible = False
        self._done_view.visible = True

    def _show_scan_view(self) -> None:
        self._done_view.visible = False
        self._scan_view.visible = True

    async def _register_next(self) -> None:
        self._show_scan_view()
        await self.nfc_scanner.scan()


def build_create_tab(tab: Tab, service: NFCService, navigator: Navigator) -> CreateTab:
    return CreateTab(service, tab, navigator)

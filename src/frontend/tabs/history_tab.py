import asyncio
from collections.abc import Coroutine
from datetime import datetime
from typing import Any

from nicegui import context, ui
from nicegui.elements.tabs import Tab

from src.frontend.components import NfcSearchBar, format_card_id
from src.frontend.i18n.translator import translations as t
from src.frontend.models.nfc import Nfc
from src.frontend.navigation import Navigator
from src.frontend.services import NFCService, is_err

TABLE_COLUMNS: list[dict[str, Any]] = [
    {"name": "when", "label": t.history_when, "field": "date", "align": "left"},
    {"name": "event", "label": t.history_event, "field": "description", "align": "left"},
    {"name": "amount", "label": t.history_amount, "field": "amount", "align": "right"},
    {
        "name": "balance",
        "label": t.history_balance_after,
        "field": "balance",
        "align": "right",
        "classes": "num text-app-secondary",
    },
]

WHEN_SLOT = """
<q-td :props="props" class="whitespace-nowrap">
    <div>{{ props.row.date }}</div>
    <div class="text-xs text-app-muted">{{ props.row.time }}</div>
</q-td>
"""

AMOUNT_SLOT = """
<q-td :props="props" class="num font-bold" :class="props.row.credit ? 'text-positive' : 'text-white'">
    {{ props.value }}
</q-td>
"""

# NFC UIDs are at least 8 hex chars (4-byte cards); don't fetch on shorter, partial input.
MIN_NFC_LEN = 8
SEARCH_DEBOUNCE_MS = 400


def _to_table_row(index: int, entry: dict[str, Any]) -> dict[str, Any]:
    created = datetime.fromisoformat(entry["created_at"])
    amount = entry["amount"]
    return {
        "id": index,
        "date": created.strftime("%d %b %Y"),
        "time": created.strftime("%H:%M"),
        "description": entry["description"],
        "credit": amount >= 0,
        "amount": f"{'+' if amount >= 0 else '\u2212'} €{abs(amount):.2f}",
        "balance": f"€{entry['current_balance']:.2f}",
    }


class HistoryTab:
    """History tab: search a card's transaction history by NFC ID (type, scan or hand-over)."""

    def __init__(self, service: NFCService, tab: Tab, navigator: Navigator) -> None:
        self.service = service
        self.navigator = navigator
        self._background_tasks: set[asyncio.Task] = set()

        with ui.tab_panel(tab).classes("flex flex-col gap-4"):
            # Captured here (a valid UI context) so background tasks can re-enter the
            # slot — asyncio tasks get an empty slot stack, which breaks ui.* calls.
            self._slot = context.slot

            with ui.card().classes("w-full p-4"):
                self.search = NfcSearchBar(
                    label=t.history_card_id,
                    scan_label=t.card_scan,
                    on_scan=self.service.nfc.one_shot,
                    on_change=self._on_search,
                    debounce_ms=SEARCH_DEBOUNCE_MS,
                )
            self.content = ui.column().classes("w-full gap-4")
            self._show_empty()

        navigator.register("history", tab, self.open_card)

    async def open_card(self, nfc_id: str) -> None:
        self.search.fill(nfc_id)

    def _add_task(self, coro: Coroutine) -> None:
        async def _runner() -> None:
            with self._slot:
                await coro

        task = asyncio.create_task(_runner())
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    def _on_search(self, value: str) -> None:
        self._add_task(self._load_history(value))

    async def _load_history(self, value: str) -> None:
        nfc_id = value.strip()
        if len(nfc_id) < MIN_NFC_LEN:
            self._show_empty()
            return

        nfc_result, history_result = await asyncio.gather(
            self.service.get_nfc(nfc_id), self.service.get_nfc_history(nfc_id)
        )

        # Discard a stale response if the input changed while the fetch was in flight.
        if nfc_id != self.search.value:
            return

        if is_err(nfc_result):
            ui.notify(str(nfc_result.error), type="negative", position="top-right")
            self._show_empty()
        elif nfc_result.data is None:
            self._show_not_registered(nfc_id)
        elif is_err(history_result):
            ui.notify(str(history_result.error), type="negative", position="top-right")
            self._show_empty()
        else:
            self._show_history(nfc_result.data, history_result.data)

    def _show_empty(self) -> None:
        self.content.clear()
        with self.content, ui.card().classes("w-full p-8 items-center"):
            ui.label(t.history_empty).classes("text-app-secondary text-center")

    def _show_not_registered(self, nfc_id: str) -> None:
        self.content.clear()
        with (
            self.content,
            ui.card().classes("w-full p-5 flex-row items-center justify-between gap-4"),
        ):
            ui.label(t.card_not_registered.format(nfc_id=format_card_id(nfc_id))).classes("text-warning font-medium")
            ui.button(
                t.card_register,
                icon="person_add",
                color="primary",
                on_click=lambda: self.navigator.open("create", nfc_id),
            ).props("unelevated no-caps").classes("h-11 px-4")

    def _show_history(self, nfc: Nfc, entries: list[dict[str, Any]]) -> None:
        holder = t.holder_adult if nfc.is_adult else t.holder_minor
        self.content.clear()
        with self.content:
            with ui.card().classes("w-full px-5 py-4 flex-row items-center gap-5 flex-wrap"):
                with ui.column().classes("gap-1 flex-1"):
                    ui.label(format_card_id(nfc.nfc_id)).classes("card-id text-xl font-medium")
                    ui.label(f"{holder} · {t.history_entries.format(count=len(entries))}").classes(
                        "text-sm text-app-secondary"
                    )
                with ui.column().classes("items-end gap-0"):
                    ui.label(t.balance).classes("text-sm text-app-secondary")
                    ui.label(f"€{nfc.balance:.2f}").classes("num text-3xl font-bold")
                ui.button(t.history_top_up, on_click=lambda: self.navigator.open("top_up", nfc.nfc_id)).props(
                    "outline no-caps"
                ).classes("h-11 px-4 text-primary-light")

            with ui.card().classes("w-full px-4 pt-2 pb-4"):
                table = (
                    ui.table(
                        columns=TABLE_COLUMNS,
                        rows=[_to_table_row(i, entry) for i, entry in enumerate(entries)],
                        row_key="id",
                        pagination={"rowsPerPage": 0},
                    )
                    .props("flat hide-bottom")
                    .classes("w-full bg-transparent")
                )
                table.add_slot("body-cell-when", WHEN_SLOT)
                table.add_slot("body-cell-amount", AMOUNT_SLOT)


def build_history_tab(tab: Tab, service: NFCService, navigator: Navigator) -> HistoryTab:
    return HistoryTab(service, tab, navigator)

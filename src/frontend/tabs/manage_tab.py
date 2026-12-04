import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

from nicegui import context, events, ui
from nicegui.elements.tabs import Tab

from src.frontend.components import NfcSearchBar, format_card_id
from src.frontend.i18n.translator import translations as t
from src.frontend.navigation import Navigator
from src.frontend.services import NFCService, is_err, is_success

TABLE_COLUMNS: list[dict[str, Any]] = [
    {"name": "nfc_id", "label": t.manage_col_card, "field": "nfc_id", "align": "left", "sortable": True},
    {"name": "is_adult", "label": t.manage_col_age, "field": "is_adult", "align": "left"},
    {"name": "balance", "label": t.manage_col_balance, "field": "balance", "align": "right", "sortable": True},
    {"name": "action", "label": "", "field": "action", "align": "right"},
]

CARD_ID_SLOT = """
<q-td :props="props" class="card-id">{{ props.row.card_id }}</q-td>
"""

AGE_SLOT = f"""
<q-td :props="props">
    <q-badge v-if="!props.row.is_adult" color="grey-9" text-color="grey-4" class="px-3 py-1 text-xs font-bold">
        {t.holder_minor}
    </q-badge>
</q-td>
"""

BALANCE_SLOT = """
<q-td :props="props" class="num font-bold" :class="props.row.balance === 0 ? 'text-app-muted' : 'text-white'">
    €{{ props.row.balance.toFixed(2) }}
</q-td>
"""

ACTION_SLOT = f"""
<q-td :props="props" class="whitespace-nowrap">
    <q-btn flat no-caps icon="add" label="{t.manage_top_up}" class="h-11 px-3 text-primary-light"
        :aria-label="props.row.top_up_label" @click="() => $parent.$emit('top_up', props.row)" />
    <q-btn flat icon="more_horiz" class="w-11 h-11 ml-1 text-app-secondary"
        :aria-label="props.row.more_label">
        <q-menu>
            <q-list>
                <q-item clickable v-close-popup @click="() => $parent.$emit('history', props.row)">
                    <q-item-section>{t.manage_history}</q-item-section>
                </q-item>
                <q-item clickable v-close-popup class="text-negative"
                    @click="() => $parent.$emit('delete', props.row)">
                    <q-item-section>{t.delete}</q-item-section>
                </q-item>
            </q-list>
        </q-menu>
    </q-btn>
</q-td>
"""

# The bottom slot's scope has no row count; the QTable instance ($parent) does, after the text filter.
_PAGE_RANGE = t.manage_page_range.format(
    first="{{ (props.pagination.page - 1) * props.pagination.rowsPerPage + 1 }}",
    last="{{ Math.min(props.pagination.page * props.pagination.rowsPerPage, $parent.computedRowsNumber) }}",
    total="{{ $parent.computedRowsNumber }}",
)
PAGINATION_SLOT = f"""
<div v-if="props.pagesNumber > 1" class="w-full flex justify-end items-center gap-3 pt-3 text-sm text-app-secondary">
    <span class="num">{_PAGE_RANGE}</span>
    <q-btn outline icon="chevron_left" class="w-11 h-11 text-white" aria-label="{t.manage_prev_page}"
        :disable="props.isFirstPage" @click="props.prevPage" />
    <q-btn outline icon="chevron_right" class="w-11 h-11 text-white" aria-label="{t.manage_next_page}"
        :disable="props.isLastPage" @click="props.nextPage" />
</div>
"""

PAGE_SIZE = 10

type RowFilter = Callable[[dict[str, Any]], bool]
FILTERS: dict[str, tuple[str, RowFilter]] = {
    "all": (t.manage_filter_all, lambda _: True),
    "adult": (t.holder_adult, lambda row: row["is_adult"]),
    "minor": (t.holder_minor, lambda row: not row["is_adult"]),
    "empty": (t.manage_filter_empty, lambda row: row["balance"] == 0),
}


def _to_table_row(row: dict[str, Any]) -> dict[str, Any]:
    card_id = format_card_id(row["nfc_id"])
    return {
        **row,
        "card_id": card_id,
        "top_up_label": t.manage_top_up_card.format(nfc_id=card_id),
        "more_label": t.manage_more.format(nfc_id=card_id),
    }


class ManageTab:
    """Manage tab: paginated list of cards with top-up, history and delete actions."""

    def __init__(self, service: NFCService, tab: Tab, navigator: Navigator) -> None:
        self.service = service
        self.navigator = navigator
        self._rows: list[dict[str, Any]] = []
        self._filter = "all"

        with ui.tab_panel(tab).classes("flex flex-col gap-4"):
            # Captured here (a valid UI context) so background tasks can re-enter the
            # slot — asyncio tasks get an empty slot stack, which breaks ui.* calls.
            self._slot = context.slot

            with ui.grid(columns=3).classes("w-full gap-3"):
                self._cards_stat = self._stat(t.manage_stat_cards)
                self._minors_stat = self._stat(t.holder_minor)
                self._total_stat = self._stat(t.manage_stat_total)

            with ui.card().classes("w-full p-4 gap-3"):
                with ui.row().classes("w-full items-center gap-2 flex-nowrap"):
                    self.search = NfcSearchBar(
                        label=t.manage_filter,
                        scan_label=t.manage_scan_filter,
                        on_scan=self.service.nfc.one_shot,
                    )
                    self.refresh_button = (
                        ui.button(icon="refresh", color=None)
                        .props(f'outline aria-label="{t.manage_refresh}"')
                        .classes("w-12 h-12 shrink-0 !rounded-xl text-app-secondary")
                        .on_click(self._on_refresh_click)
                    )

                with ui.row().classes("gap-2"):
                    self._chips = {
                        key: ui.button(color=None, on_click=lambda k=key: self._set_filter(k))
                        .props("no-caps")
                        .classes("chip")
                        for key in FILTERS
                    }

                self.table = (
                    ui.table(columns=TABLE_COLUMNS, rows=[], row_key="nfc_id", pagination=PAGE_SIZE)
                    .classes("w-full bg-transparent manage-table")
                    .props("flat")
                )
                self.table.add_slot("body-cell-nfc_id", CARD_ID_SLOT)
                self.table.add_slot("body-cell-is_adult", AGE_SLOT)
                self.table.add_slot("body-cell-balance", BALANCE_SLOT)
                self.table.add_slot("body-cell-action", ACTION_SLOT)
                self.table.add_slot("bottom", PAGINATION_SLOT)

                self.table.on("top_up", self._on_top_up)
                self.table.on("history", self._on_history)
                self.table.on("delete", self._on_delete)

        # Client-side filter: bind the search box (incl. scanned ids) to the table's built-in filter.
        self.search.input.bind_value_to(self.table, "filter")
        self._show_rows([])

        self._background_tasks: set[asyncio.Task] = set()
        self.service.add_listener(lambda: self._add_task(self.refresh()))
        ui.timer(0, lambda: self._add_task(self.refresh(notify=False)), once=True)

    def _add_task(self, coro: Coroutine) -> None:
        async def _runner() -> None:
            with self._slot:
                await coro

        task = asyncio.create_task(_runner())
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    async def _on_refresh_click(self) -> None:
        self.refresh_button.disable()
        await self.refresh()
        self.refresh_button.enable()

    async def _on_top_up(self, e: events.GenericEventArguments) -> None:
        await self.navigator.open("top_up", e.args["nfc_id"])

    async def _on_history(self, e: events.GenericEventArguments) -> None:
        await self.navigator.open("history", e.args["nfc_id"])

    async def _on_delete(self, e: events.GenericEventArguments) -> None:
        nfc_id = e.args["nfc_id"]
        card_id = format_card_id(nfc_id)

        with ui.dialog() as dialog, ui.card().classes("gap-4 p-5"):
            ui.label(t.manage_delete_card_confirm.format(nfc_id=card_id, balance=e.args["balance"]))
            with ui.row().classes("w-full justify-end gap-2"):
                ui.button(t.cancel, color=None, on_click=dialog.close).props("flat no-caps").classes("h-11 px-4")
                ui.button(t.delete, color="negative", on_click=lambda: dialog.submit(True)).props("no-caps").classes(
                    "h-11 px-4"
                )

        if not await dialog:
            return
        api_result = await self.service.delete_nfc(nfc_id)
        if is_err(api_result):
            ui.notify(api_result.error, type="negative", position="top-right")
            return
        ui.notify(t.manage_card_deleted_msg.format(nfc_id=card_id), type="warning", position="top-right")

    @staticmethod
    def _stat(caption: str) -> ui.label:
        with ui.card().classes("px-4 py-3.5 gap-0.5"):
            ui.label(caption).classes("text-[13px] text-app-secondary")
            return ui.label().classes("num text-2xl font-bold")

    def _set_filter(self, key: str) -> None:
        self._filter = key
        self._show_rows(self._rows)

    def _show_rows(self, rows: list[dict[str, Any]]) -> None:
        self._rows = rows
        self._cards_stat.text = str(len(rows))
        self._minors_stat.text = str(sum(not row["is_adult"] for row in rows))
        self._total_stat.text = f"€{sum(row['balance'] for row in rows):.2f}"
        for key, chip in self._chips.items():
            label, matches = FILTERS[key]
            chip.text = f"{label} · {sum(map(matches, rows))}"
            chip.props(f'aria-pressed="{str(key == self._filter).lower()}"')
        matches = FILTERS[self._filter][1]
        self.table.update_rows([_to_table_row(row) for row in rows if matches(row)])

    async def refresh(self, notify: bool = True) -> None:
        result = await self.service.get_all_nfc()
        if is_err(result):
            if notify:
                ui.notify(result.error, type="negative", position="top-right")
            return
        if is_success(result):
            self._show_rows([data.model_dump() for data in sorted(result.data, key=lambda x: x.nfc_id)])


def build_manage_tab(tab: Tab, service: NFCService, navigator: Navigator) -> ManageTab:
    return ManageTab(service, tab, navigator)

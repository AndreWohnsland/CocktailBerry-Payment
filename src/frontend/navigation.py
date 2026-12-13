"""Lets one tab send the user to another with a card already loaded (e.g. Manage row → Top-Up)."""

from collections.abc import Awaitable, Callable
from typing import Literal

from nicegui import ui
from nicegui.elements.tabs import Tab

type Destination = Literal["top_up", "create", "history"]


class Navigator:
    def __init__(self, tabs: ui.tabs) -> None:
        self._tabs = tabs
        self._routes: dict[Destination, tuple[Tab, Callable[[str], Awaitable[None]]]] = {}

    def register(self, destination: Destination, tab: Tab, open_card: Callable[[str], Awaitable[None]]) -> None:
        self._routes[destination] = (tab, open_card)

    async def open(self, destination: Destination, nfc_id: str) -> None:
        tab, open_card = self._routes[destination]
        self._tabs.set_value(tab)
        await open_card(nfc_id)

"""Header pill showing whether the backend answers; address and last check on hover, focus or tap."""

from datetime import datetime

from nicegui import ui

from src.frontend.core.config import config as cfg
from src.frontend.i18n.translator import translations as t
from src.frontend.services import NFCService, is_success

POLL_SECONDS = 15


class ApiStatus:
    def __init__(self, service: NFCService) -> None:
        self._service = service
        with ui.element("button").classes("api-status").props('type=button aria-describedby="api-tip"') as self._root:
            ui.element("span").classes("api-dot")
            self._label = ui.label(t.api_connected).classes("hide-sm")
            with ui.element("span").classes("api-tip").props('id="api-tip" role="tooltip"'):
                self._title = ui.label(t.api_status_connected).classes("text-app-secondary")
                ui.label(f"{cfg.api_address}:{cfg.api_port}").classes("card-id")
                self._checked = ui.label().classes("text-app-secondary")
        self._root.on("click", lambda: self._root.classes(toggle="open"))
        ui.timer(POLL_SECONDS, self.check)
        ui.timer(0, self.check, once=True)

    async def check(self) -> None:
        result = await self._service.health()
        now = datetime.now().strftime("%H:%M:%S")
        online = is_success(result)
        if online:
            self._root.classes(remove="offline")
        else:
            self._root.classes(add="offline")
        self._label.text = t.api_connected if online else t.api_offline
        self._title.text = t.api_status_connected if online else t.api_status_offline
        self._checked.text = (
            t.api_status_checked.format(time=now, ms=result.data)
            if is_success(result)
            else t.api_status_checked_failed.format(time=now)
        )

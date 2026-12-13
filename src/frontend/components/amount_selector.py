"""Amount picker: preset buttons, ±1/±5 steppers and one large readout. Amounts are never negative."""

from collections.abc import Callable

from nicegui import ui

_STEPS = (-5, -1, 1, 5)
_MAX_AMOUNT = 1000.0


class AmountSelector:
    def __init__(
        self,
        presets: list[int],
        initial_value: float,
        on_change: Callable[[float], None] | None = None,
    ) -> None:
        self._value = initial_value
        self._on_change = on_change
        self._preset_buttons: dict[int, ui.button] = {}

        with ui.column().classes("w-full gap-4"):
            with ui.grid(columns=len(presets)).classes("w-full gap-2.5"):
                for amount in presets:
                    self._preset_buttons[amount] = (
                        ui.button(f"€{amount}", color=None, on_click=lambda a=amount: self.set_value(a))
                        .props("unelevated no-caps")
                        .classes("amount-btn h-14 text-lg")
                    )
            with ui.row().classes("w-full items-center no-wrap gap-2.5"):
                for step in _STEPS[:2]:
                    self._step_button(step)
                self._readout = ui.label().classes("grow basis-0 text-center text-[52px] font-bold num leading-none")
                for step in _STEPS[2:]:
                    self._step_button(step)
        self._render()

    def _step_button(self, step: int) -> None:
        label = f"\u2212{abs(step)}" if step < 0 else f"+{step}"  # typographic minus lines up with "+"
        ui.button(label, color=None, on_click=lambda s=step: self.set_value(self._value + s)).props(
            "unelevated no-caps"
        ).classes("amount-btn amount-step h-14 grow basis-0 max-w-[6rem] text-base")

    @property
    def value(self) -> float:
        return self._value

    def set_value(self, amount: float) -> None:
        self._value = min(max(amount, 0.0), _MAX_AMOUNT)
        self._render()
        if self._on_change:
            self._on_change(self._value)

    def reset(self, value: float) -> None:
        self.set_value(value)

    def _render(self) -> None:
        self._readout.text = f"€{self._value:.2f}"
        for amount, button in self._preset_buttons.items():
            if amount == self._value:
                button.classes(add="selected")
            else:
                button.classes(remove="selected")

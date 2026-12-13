"""Pill naming a card's holder group; adult and under 18 share the shape and differ in hue."""

from nicegui import ui

from src.frontend.i18n.translator import translations as t


class HolderBadge:
    def __init__(self) -> None:
        self._label = ui.label().classes("holder-badge")

    def show(self, is_adult: bool | None) -> None:
        """`None` hides the badge, for cards whose holder isn't known (yet)."""
        self._label.visible = is_adult is not None
        self._label.text = t.holder_adult if is_adult else t.holder_minor
        self._label.classes(remove="minor") if is_adult else self._label.classes(add="minor")

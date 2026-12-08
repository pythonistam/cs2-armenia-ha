"""Текст: карта Мастерской по ссылке, сообщение в чат сервера."""

from __future__ import annotations

from typing import Any

from homeassistant.components.text import TextEntity

from .entity import Cs2Entity, setup_platform


class Cs2Text(Cs2Entity, TextEntity):
    def __init__(self, hub, desc: dict[str, Any]) -> None:
        super().__init__(hub, desc)
        self._attr_native_max = int(desc.get("max", 255))

    @property
    def native_value(self) -> str | None:
        v = self.value
        return "" if v is None else str(v)

    async def async_set_value(self, value: str) -> None:
        await self.command(value)


async_setup_entry = setup_platform("text", Cs2Text)

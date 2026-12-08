"""Выбор: режим сервера и раунда, карта, карта Мастерской, уровень ботов, настройки раунда."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity

from .entity import Cs2Entity, setup_platform


class Cs2Select(Cs2Entity, SelectEntity):
    @property
    def options(self) -> list[str]:
        return [str(o) for o in self.desc.get("options", [])]

    @property
    def current_option(self) -> str | None:
        v = self.value
        return v if v in self.options else None

    async def async_select_option(self, option: str) -> None:
        await self.command(option)


async_setup_entry = setup_platform("select", Cs2Select)

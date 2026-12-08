"""Переключатели: бой насмерть в разминке, рулетка раундов, статистика, запись демо, уведомления."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity

from .entity import Cs2Entity, setup_platform


class Cs2Switch(Cs2Entity, SwitchEntity):
    @property
    def is_on(self) -> bool | None:
        v = self.value
        return None if v is None else v == self.desc.get("payload_on", "ON")

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.command(self.desc.get("payload_on", "ON"))

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.command(self.desc.get("payload_off", "OFF"))


async_setup_entry = setup_platform("switch", Cs2Switch)

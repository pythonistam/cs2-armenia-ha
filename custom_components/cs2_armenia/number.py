"""Числа: ботов на сервере, шанс рулетки, сколько дней хранить демо."""

from __future__ import annotations

from typing import Any

from homeassistant.components.number import NumberEntity, NumberMode

from .entity import Cs2Entity, setup_platform


class Cs2Number(Cs2Entity, NumberEntity):
    def __init__(self, hub, desc: dict[str, Any]) -> None:
        super().__init__(hub, desc)
        self._attr_native_min_value = float(desc.get("min", 0))
        self._attr_native_max_value = float(desc.get("max", 100))
        self._attr_native_step = float(desc.get("step", 1))
        mode = desc.get("mode", "auto")
        self._attr_mode = NumberMode(mode) if mode in NumberMode._value2member_map_ else NumberMode.AUTO
        self._attr_native_unit_of_measurement = desc.get("unit_of_measurement")

    @property
    def native_value(self) -> float | None:
        try:
            return float(self.value)
        except (TypeError, ValueError):
            return None

    async def async_set_native_value(self, value: float) -> None:
        await self.command(str(int(value)) if float(value).is_integer() else str(value))


async_setup_entry = setup_platform("number", Cs2Number)

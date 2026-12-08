"""Двоичные датчики: сервер в сети, идёт запись демо."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .entity import Cs2Entity, setup_platform


class Cs2BinarySensor(Cs2Entity, BinarySensorEntity):
    def __init__(self, hub, desc: dict[str, Any]) -> None:
        super().__init__(hub, desc)
        dc = desc.get("device_class")
        self._attr_device_class = BinarySensorDeviceClass(dc) if dc in BinarySensorDeviceClass._value2member_map_ else None

    @property
    def available(self) -> bool:
        # «Сервер в сети» доступен всегда — иначе не видно, что сервер выключен.
        return True if self.follows_status else super().available

    @property
    def is_on(self) -> bool | None:
        if self.follows_status:
            return self.hub.online
        v = self.value
        return None if v is None else v == self.desc.get("payload_on", "ON")


async_setup_entry = setup_platform("binary_sensor", Cs2BinarySensor)

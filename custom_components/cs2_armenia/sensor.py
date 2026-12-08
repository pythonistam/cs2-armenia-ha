"""Датчики: игроки, карта, счёт, стадия, лидеры, подвисания, демо, место на дисках, время запуска."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.util import dt as dt_util

from .entity import Cs2Entity, setup_platform


class Cs2Sensor(Cs2Entity, SensorEntity):
    # Таблицы игроков, топ и список демо — только в текущем состоянии, не в истории (база не раздувается).
    _unrecorded_attributes = frozenset({"players", "humans", "max", "week_key", "week", "all", "demos", "total"})

    def __init__(self, hub, desc: dict[str, Any]) -> None:
        super().__init__(hub, desc)
        dc = desc.get("device_class")
        self._attr_device_class = SensorDeviceClass(dc) if dc in SensorDeviceClass._value2member_map_ else None
        sc = desc.get("state_class")
        self._attr_state_class = SensorStateClass(sc) if sc in SensorStateClass._value2member_map_ else None
        self._attr_native_unit_of_measurement = desc.get("unit_of_measurement")

    @property
    def native_value(self) -> Any:
        v = self.value
        if v is None or v == "":
            return None
        if self._attr_device_class == SensorDeviceClass.TIMESTAMP:
            parsed = dt_util.parse_datetime(str(v))
            return parsed if isinstance(parsed, datetime) else None
        if self._attr_state_class is not None or self._attr_device_class is not None:
            try:
                return float(v) if not isinstance(v, int) else v
            except (TypeError, ValueError):
                return None
        return v


async_setup_entry = setup_platform("sensor", Cs2Sensor)

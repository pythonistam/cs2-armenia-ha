"""Событие «Игрок зашёл или вышел» — для уведомлений о входе друзей."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import SIGNAL_EVENT
from .entity import Cs2Entity, setup_platform


class Cs2Event(Cs2Entity, EventEntity):
    def __init__(self, hub, desc: dict[str, Any]) -> None:
        super().__init__(hub, desc)
        self._attr_event_types = [str(t) for t in desc.get("event_types", [])]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_EVENT, self._handle_event))

    @callback
    def _handle_event(self, data: dict[str, Any]) -> None:
        kind = data.get("event_type")
        if kind not in self.event_types:
            return
        self._trigger_event(kind, {k: v for k, v in data.items() if k != "event_type"})
        self.async_write_ha_state()


async_setup_entry = setup_platform("event", Cs2Event)

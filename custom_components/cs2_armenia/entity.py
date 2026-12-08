"""Общая часть сущностей: одно устройство «CS2 Server Armenia», описание сущности — от сервера."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DEVICE_ID, DEVICE_NAME, DOMAIN, SIGNAL_UPDATE, TOPIC_STATUS
from .hub import Cs2Hub


def setup_platform(
    component: str, factory: Callable[[Cs2Hub, dict[str, Any]], Entity]
) -> Callable[[HomeAssistant, Any, AddEntitiesCallback], Any]:
    """async_setup_entry платформы: по одной сущности на каждое описание этого вида."""

    async def async_setup_entry(hass: HomeAssistant, entry: Any, async_add_entities: AddEntitiesCallback) -> None:
        hub: Cs2Hub = entry.runtime_data
        async_add_entities(factory(hub, d) for d in hub.entities if d.get("component") == component)

    return async_setup_entry


class Cs2Entity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub: Cs2Hub, desc: dict[str, Any]) -> None:
        self.hub = hub
        self.component: str = desc["component"]
        self.key: str = desc["key"]
        self._attr_unique_id = f"{DOMAIN}_{self.key}"
        # Прежние entity_id аддона (sensor.cs2_players …), чтобы дашборды и автоматизации не менялись.
        self.entity_id = f"{self.component}.cs2_{self.key}"
        self._attr_name = desc.get("name") or self.key
        self._attr_icon = desc.get("icon")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, DEVICE_ID)},
            name=DEVICE_NAME,
            manufacturer=DEVICE_NAME,
            model="Выделенный сервер Counter-Strike 2",
            sw_version=hub.version,
        )

    @property
    def desc(self) -> dict[str, Any]:
        """Свежее описание (например, список карт меняется без перезагрузки)."""
        return self.hub.description(self.component, self.key)

    @property
    def value(self) -> Any:
        return self.hub.state.get(self.key)

    @property
    def available(self) -> bool:
        return self.hub.online

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        topic = self.desc.get("json_attributes_topic")
        return self.hub.attrs.get(topic) if topic else None

    @property
    def follows_status(self) -> bool:
        return self.desc.get("state_topic") == TOPIC_STATUS

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_UPDATE, self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    async def command(self, payload: str) -> None:
        await self.hub.async_command(self.key, payload)

"""CS2 Server Armenia: выделенный сервер Counter-Strike 2 (аддон Home Assistant) как устройство HA.

Связь — через MQTT (брокер Mosquitto), без опроса. Какие сущности создать, говорит сам сервер
(тема cs2armenia/entities): новая версия аддона с новыми датчиками или кнопками сразу появляется
в HA без обновления интеграции. Пока интеграция установлена, аддон не создаёт свои MQTT-сущности,
а при её удалении возвращает их.
"""

from __future__ import annotations

import logging

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import (
    DOMAIN,
    ENTITIES_TIMEOUT,
    MQTT_DEVICE_ID,
    MQTT_DISCOVERY,
    MQTT_UNIQUE_PREFIX,
    PLATFORMS,
    TOPIC_INTEGRATION,
)
from .hub import Cs2Hub
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

type Cs2ConfigEntry = ConfigEntry[Cs2Hub]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: Cs2ConfigEntry) -> bool:
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT не подключён")
    hub = Cs2Hub(hass, entry)
    if not await hub.async_start(ENTITIES_TIMEOUT):
        hub.async_stop()
        raise ConfigEntryNotReady("Сервер CS2 ещё не прислал список сущностей (аддон запущен?)")
    await _async_remove_mqtt_duplicates(hass, hub)
    entry.runtime_data = hub
    entry.async_on_unload(hub.async_stop)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: Cs2ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: Cs2ConfigEntry) -> None:
    """Интеграцию удалили — аддон снова создаёт свои MQTT-сущности."""
    try:
        await mqtt.async_publish(hass, TOPIC_INTEGRATION, "", qos=1, retain=True)
    except Exception:  # noqa: BLE001 — MQTT мог быть уже выключен
        _LOGGER.debug("Не удалось снять флаг интеграции в MQTT")


async def _async_remove_mqtt_duplicates(hass: HomeAssistant, hub: Cs2Hub) -> None:
    """Убрать сущности, которые аддон создавал через MQTT discovery до установки интеграции,
    чтобы новые получили прежние entity_id (sensor.cs2_players и т. д.)."""
    for e in hub.entities:
        await mqtt.async_publish(hass, MQTT_DISCOVERY.format(e["component"], e["key"]), "", qos=1, retain=True)
    ent_reg = er.async_get(hass)
    removed = 0
    for reg in list(ent_reg.entities.values()):
        if reg.platform == "mqtt" and (reg.unique_id or "").startswith(MQTT_UNIQUE_PREFIX):
            ent_reg.async_remove(reg.entity_id)
            removed += 1
    dev_reg = dr.async_get(hass)
    device = dev_reg.async_get_device(identifiers={("mqtt", MQTT_DEVICE_ID)})
    if device is not None:
        dev_reg.async_remove_device(device.id)
    if removed:
        _LOGGER.info("CS2 Server Armenia: убрано %s прежних MQTT-сущностей, их заменяет интеграция", removed)

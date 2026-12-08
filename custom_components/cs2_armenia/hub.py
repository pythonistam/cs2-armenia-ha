"""Связь с сервером через MQTT: описание сущностей, состояние, атрибуты, события, команды."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store

from .const import (
    ATTR_TOPICS,
    DOMAIN,
    SIGNAL_EVENT,
    SIGNAL_UPDATE,
    TOPIC_CMD,
    TOPIC_ENTITIES,
    TOPIC_EVENT,
    TOPIC_INTEGRATION,
    TOPIC_STATE,
    TOPIC_STATUS,
)

_LOGGER = logging.getLogger(__name__)


def _json(payload: Any) -> Any:
    try:
        return json.loads(payload) if payload else None
    except (ValueError, TypeError):
        return None


class Cs2Hub:
    """Одно подключение на весь сервер; сущности читают отсюда и обновляются по сигналу."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.entities: list[dict[str, Any]] = []
        self.version: str | None = None
        self.state: dict[str, Any] = {}
        self.attrs: dict[str, dict[str, Any]] = {}
        self.online = False
        self._got_entities = asyncio.Event()
        self._unsubs: list[Any] = []
        # Последнее описание сущностей хранится на диске HA: после перезапуска HA сущности
        # создаются сразу, даже если сервер выключен (тогда они просто недоступны).
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.entities")

    def _apply(self, data: Any) -> bool:
        if not isinstance(data, dict) or not isinstance(data.get("entities"), list):
            return False
        self.entities = [e for e in data["entities"] if isinstance(e, dict) and e.get("component") and e.get("key")]
        self.version = data.get("version") or self.version
        return True

    @staticmethod
    def keys(entities: list[dict[str, Any]]) -> set[tuple[str, str]]:
        return {(e.get("component", ""), e.get("key", "")) for e in entities}

    def description(self, component: str, key: str) -> dict[str, Any]:
        for e in self.entities:
            if e.get("component") == component and e.get("key") == key:
                return e
        return {}

    async def async_start(self, timeout: float) -> bool:
        """Подписаться на темы сервера; True — описание сущностей есть (с сервера или сохранённое)."""
        if self._apply(await self._store.async_load()):
            self._got_entities.set()
        subs = [
            (TOPIC_ENTITIES, self._on_entities),
            (TOPIC_STATE, self._on_state),
            (TOPIC_STATUS, self._on_status),
            (TOPIC_EVENT, self._on_event),
        ] + [(t, self._on_attrs) for t in ATTR_TOPICS]
        for topic, cb in subs:
            self._unsubs.append(await mqtt.async_subscribe(self.hass, topic, cb, qos=0))
        # Флаг для плагина: свои MQTT-сущности больше не нужны.
        await mqtt.async_publish(self.hass, TOPIC_INTEGRATION, "on", qos=1, retain=True)
        try:
            async with asyncio.timeout(timeout):
                await self._got_entities.wait()
        except TimeoutError:
            return False
        return True

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

    async def async_command(self, key: str, payload: str) -> None:
        await mqtt.async_publish(self.hass, TOPIC_CMD.format(key), payload, qos=0, retain=False)

    # ---------- входящие сообщения ----------
    @callback
    def _on_entities(self, msg: mqtt.ReceiveMessage) -> None:
        data = _json(msg.payload)
        old = self.keys(self.entities)
        first = not self._got_entities.is_set()
        if not self._apply(data):
            return
        self._store.async_delay_save(lambda: {"version": self.version, "entities": self.entities}, 2)
        changed = not first and self.keys(self.entities) != old
        if first:
            self._got_entities.set()
            return
        if changed:
            # Новая версия сервера добавила или убрала сущности — пересоздать всё.
            _LOGGER.info("CS2 Server Armenia: список сущностей изменился, перезагружаю интеграцию")
            self.hass.async_create_task(self._async_save_and_reload())
            return
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    async def _async_save_and_reload(self) -> None:
        await self._store.async_save({"version": self.version, "entities": self.entities})
        self.hass.config_entries.async_schedule_reload(self.entry.entry_id)

    @callback
    def _on_state(self, msg: mqtt.ReceiveMessage) -> None:
        data = _json(msg.payload)
        if isinstance(data, dict):
            self.state = data
            async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    @callback
    def _on_status(self, msg: mqtt.ReceiveMessage) -> None:
        online = msg.payload == "online"
        if online != self.online:
            self.online = online
            async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    @callback
    def _on_attrs(self, msg: mqtt.ReceiveMessage) -> None:
        data = _json(msg.payload)
        if isinstance(data, dict):
            self.attrs[msg.topic] = data
            async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    @callback
    def _on_event(self, msg: mqtt.ReceiveMessage) -> None:
        data = _json(msg.payload)
        # Сохранённое (retained) событие при подписке не повторяем.
        if isinstance(data, dict) and not msg.retain:
            async_dispatcher_send(self.hass, SIGNAL_EVENT, data)

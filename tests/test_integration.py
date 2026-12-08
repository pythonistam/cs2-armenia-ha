"""Проверка интеграции на поддельном MQTT: сущности по описанию от сервера, команды, замена MQTT-сущностей."""

import asyncio
import json

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_mqtt_message

from custom_components.cs2_armenia.const import DOMAIN

ENTITIES = {
    "version": "1.0.17",
    "entities": [
        {"component": "sensor", "key": "players", "name": "Игроков на сервере", "icon": "mdi:account-group",
         "state_topic": "cs2armenia/state", "unit_of_measurement": "чел.", "state_class": "measurement",
         "json_attributes_topic": "cs2armenia/players"},
        {"component": "sensor", "key": "map", "name": "Карта", "icon": "mdi:map", "state_topic": "cs2armenia/state"},
        {"component": "sensor", "key": "started", "name": "Сервер запущен", "icon": "mdi:clock-start",
         "state_topic": "cs2armenia/state", "device_class": "timestamp"},
        {"component": "sensor", "key": "disk_free", "name": "Свободно на диске сервера", "icon": "mdi:harddisk",
         "state_topic": "cs2armenia/state", "unit_of_measurement": "GB", "state_class": "measurement", "device_class": "data_size"},
        {"component": "binary_sensor", "key": "online", "name": "Сервер в сети", "icon": "mdi:server",
         "state_topic": "cs2armenia/status", "payload_on": "online", "payload_off": "offline", "device_class": "connectivity"},
        {"component": "binary_sensor", "key": "recording", "name": "Идёт запись демо", "icon": "mdi:record-rec",
         "state_topic": "cs2armenia/state", "payload_on": "ON", "payload_off": "OFF"},
        {"component": "select", "key": "server_mode", "name": "Режим сервера", "icon": "mdi:gamepad-variant",
         "state_topic": "cs2armenia/state", "command_topic": "cs2armenia/cmd/server_mode",
         "options": ["Стандартный", "Раскидка гранат", "Retakes", "Бой насмерть"]},
        {"component": "switch", "key": "roulette", "name": "Рулетка раундов", "icon": "mdi:dice-multiple",
         "state_topic": "cs2armenia/state", "command_topic": "cs2armenia/cmd/roulette", "payload_on": "ON", "payload_off": "OFF"},
        {"component": "number", "key": "bot_quota", "name": "Ботов на сервере", "icon": "mdi:robot",
         "state_topic": "cs2armenia/state", "command_topic": "cs2armenia/cmd/bot_quota", "min": 0, "max": 20, "step": 1, "mode": "slider"},
        {"component": "text", "key": "chat", "name": "Сообщение в чат сервера", "icon": "mdi:message-text",
         "state_topic": "cs2armenia/state", "command_topic": "cs2armenia/cmd/chat", "max": 120},
        {"component": "button", "key": "mode_retakes", "name": "Режим: Retakes", "icon": "mdi:bomb",
         "command_topic": "cs2armenia/cmd/mode_retakes"},
        {"component": "event", "key": "player_event", "name": "Игрок зашёл или вышел", "icon": "mdi:account-arrow-right",
         "state_topic": "cs2armenia/event", "event_types": ["Вошёл", "Вышел"]},
    ],
}
STATE = {"players": 2, "map": "de_mirage", "started": "2026-12-08T10:00:00.0000000Z", "disk_free": 55.3,
         "recording": "ON", "server_mode": "Стандартный", "roulette": "OFF", "bot_quota": 4, "chat": ""}


async def _setup(hass: HomeAssistant, mqtt_mock) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, title="CS2 Server Armenia")
    entry.add_to_hass(hass)
    task = asyncio.ensure_future(hass.config_entries.async_setup(entry.entry_id))
    await asyncio.sleep(0.3)  # подписки созданы — сохранённые сообщения брокер отдаёт сразу после подписки
    async_fire_mqtt_message(hass, "cs2armenia/entities", json.dumps(ENTITIES), retain=True)
    async_fire_mqtt_message(hass, "cs2armenia/state", json.dumps(STATE), retain=True)
    async_fire_mqtt_message(hass, "cs2armenia/status", "online", retain=True)
    async_fire_mqtt_message(hass, "cs2armenia/players", json.dumps({"players": [{"name": "A"}], "humans": 1, "max": 10}), retain=True)
    assert await task
    await hass.async_block_till_done()
    return entry


async def test_entities_and_commands(hass: HomeAssistant, mqtt_mock) -> None:
    reg = er.async_get(hass)
    # прежняя MQTT-сущность аддона с тем же entity_id
    old = reg.async_get_or_create("sensor", "mqtt", "cs2armenia_players", suggested_object_id="cs2_players")
    assert old.entity_id == "sensor.cs2_players"

    entry = await _setup(hass, mqtt_mock)
    assert reg.async_get_entity_id("sensor", "mqtt", "cs2armenia_players") is None
    mqtt_mock.async_publish.assert_any_call("cs2armenia/integration", "on", 1, True)
    mqtt_mock.async_publish.assert_any_call("homeassistant/sensor/cs2armenia/players/config", "", 1, True)

    st = hass.states.get("sensor.cs2_players")
    assert st is not None and st.state == "2", st
    assert st.attributes["players"] == [{"name": "A"}]
    assert st.attributes["unit_of_measurement"] == "чел."
    assert reg.async_get("sensor.cs2_players").platform == DOMAIN
    assert hass.states.get("sensor.cs2_map").state == "de_mirage"
    assert hass.states.get("sensor.cs2_started").state.startswith("2026-12-08T10:00:00")
    assert hass.states.get("sensor.cs2_disk_free").state == "55.3"
    assert hass.states.get("binary_sensor.cs2_online").state == "on"
    assert hass.states.get("binary_sensor.cs2_recording").state == "on"
    sel = hass.states.get("select.cs2_server_mode")
    assert sel.state == "Стандартный" and "Retakes" in sel.attributes["options"]
    assert hass.states.get("switch.cs2_roulette").state == "off"
    assert hass.states.get("number.cs2_bot_quota").state in ("4", "4.0")
    assert hass.states.get("text.cs2_chat").state == ""
    assert hass.states.get("button.cs2_mode_retakes") is not None
    assert hass.states.get("event.cs2_player_event") is not None

    mqtt_mock.async_publish.reset_mock()
    await hass.services.async_call("button", "press", {"entity_id": "button.cs2_mode_retakes"}, blocking=True)
    await hass.services.async_call("select", "select_option", {"entity_id": "select.cs2_server_mode", "option": "Retakes"}, blocking=True)
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.cs2_roulette"}, blocking=True)
    await hass.services.async_call("number", "set_value", {"entity_id": "number.cs2_bot_quota", "value": 6}, blocking=True)
    await hass.services.async_call("text", "set_value", {"entity_id": "text.cs2_chat", "value": "привет"}, blocking=True)
    calls = [c.args[:2] for c in mqtt_mock.async_publish.call_args_list]
    assert ("cs2armenia/cmd/mode_retakes", "PRESS") in calls
    assert ("cs2armenia/cmd/server_mode", "Retakes") in calls
    assert ("cs2armenia/cmd/roulette", "ON") in calls
    assert ("cs2armenia/cmd/bot_quota", "6") in calls
    assert ("cs2armenia/cmd/chat", "привет") in calls

    # службы
    mqtt_mock.async_publish.reset_mock()
    await hass.services.async_call(DOMAIN, "console", {"command": "mp_restartgame 1"}, blocking=True)
    await hass.services.async_call(DOMAIN, "player_action", {"player": "Друг", "action": "kick"}, blocking=True)
    calls = [c.args[:2] for c in mqtt_mock.async_publish.call_args_list]
    assert calls == [("cs2armenia/cmd/console", "mp_restartgame 1"), ("cs2armenia/cmd/player_target", "Друг"),
                     ("cs2armenia/cmd/player_kick", "PRESS")]

    # событие входа игрока
    async_fire_mqtt_message(hass, "cs2armenia/event", json.dumps({"event_type": "Вошёл", "name": "Друг", "owner": False}))
    await hass.async_block_till_done()
    ev = hass.states.get("event.cs2_player_event")
    assert ev.attributes["event_type"] == "Вошёл" and ev.attributes["name"] == "Друг"

    # обновление состояния и офлайн
    async_fire_mqtt_message(hass, "cs2armenia/state", json.dumps({**STATE, "players": 5}))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.cs2_players").state == "5"
    async_fire_mqtt_message(hass, "cs2armenia/status", "offline")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.cs2_players").state == "unavailable"
    assert hass.states.get("binary_sensor.cs2_online").state == "off"

    # новая версия сервера с новой сущностью — интеграция перезагружается и создаёт её
    async_fire_mqtt_message(hass, "cs2armenia/status", "online")
    more = {"version": "1.0.18", "entities": ENTITIES["entities"] + [
        {"component": "sensor", "key": "bots", "name": "Ботов", "icon": "mdi:robot", "state_topic": "cs2armenia/state"}]}
    async_fire_mqtt_message(hass, "cs2armenia/entities", json.dumps(more))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.cs2_bots") is not None

    # удаление интеграции снимает флаг
    mqtt_mock.async_publish.reset_mock()
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    mqtt_mock.async_publish.assert_any_call("cs2armenia/integration", "", 1, True)


async def test_not_ready_without_server(hass: HomeAssistant, mqtt_mock, monkeypatch) -> None:
    monkeypatch.setattr("custom_components.cs2_armenia.ENTITIES_TIMEOUT", 0.2)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state.name == "SETUP_RETRY"


async def test_config_flow(hass: HomeAssistant, mqtt_mock) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "form" and result["step_id"] == "confirm"


async def test_setup_from_saved_entities(hass: HomeAssistant, mqtt_mock, hass_storage) -> None:
    """После перезапуска HA при выключенном сервере сущности есть, но недоступны."""
    hass_storage["cs2_armenia.entities"] = {"version": 1, "minor_version": 1, "key": "cs2_armenia.entities", "data": ENTITIES}
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.cs2_players").state == "unavailable"
    assert hass.states.get("binary_sensor.cs2_online").state == "off"

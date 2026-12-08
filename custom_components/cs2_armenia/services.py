"""Службы для автоматизаций и скриптов: команда в консоль сервера, действие с игроком, сообщение в чат."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN
from .hub import Cs2Hub

ACTIONS = ["kick", "slay", "t", "ct", "spec", "mute", "unmute"]


def _hub(hass: HomeAssistant) -> Cs2Hub:
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        return entry.runtime_data
    raise ServiceValidationError("Интеграция CS2 Server Armenia не загружена")


def async_setup_services(hass: HomeAssistant) -> None:
    async def console(call: ServiceCall) -> None:
        await _hub(hass).async_command("console", call.data["command"])

    async def chat(call: ServiceCall) -> None:
        await _hub(hass).async_command("chat", call.data["message"])

    async def player_action(call: ServiceCall) -> None:
        hub = _hub(hass)
        await hub.async_command("player_target", call.data["player"])
        await hub.async_command(f"player_{call.data['action']}", "PRESS")

    hass.services.async_register(DOMAIN, "console", console, schema=vol.Schema({vol.Required("command"): cv.string}))
    hass.services.async_register(DOMAIN, "chat", chat, schema=vol.Schema({vol.Required("message"): cv.string}))
    hass.services.async_register(
        DOMAIN,
        "player_action",
        player_action,
        schema=vol.Schema({vol.Required("player"): cv.string, vol.Required("action"): vol.In(ACTIONS)}),
    )

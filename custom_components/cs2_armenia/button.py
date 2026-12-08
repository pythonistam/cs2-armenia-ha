"""Кнопки: режимы сервера и раунда (включаются после конца раунда), матч, боты, карта, перезагрузка."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity

from .entity import Cs2Entity, setup_platform


class Cs2Button(Cs2Entity, ButtonEntity):
    async def async_press(self) -> None:
        await self.command("PRESS")


async_setup_entry = setup_platform("button", Cs2Button)

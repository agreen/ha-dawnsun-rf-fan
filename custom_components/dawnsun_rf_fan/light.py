"""The fan's light: separate on and off codes, so it cannot get out of step like a toggle."""

from typing import Any, override

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DawnSunConfigEntry, DawnSunPart
from .protocol import Button

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DawnSunConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the light."""
    async_add_entities([DawnSunLight(entry)])


class DawnSunLight(DawnSunPart, LightEntity):
    """The fan's light."""

    _part = "light"
    _attr_translation_key = "light"
    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}

    @override
    @callback
    def _show(self, is_on: bool) -> None:
        self._attr_is_on = is_on

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on."""
        await self._press(Button.LIGHT_ON)
        self._sent(True)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off."""
        await self._press(Button.LIGHT_OFF)
        self._sent(False)

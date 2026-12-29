"""The fan motor: off and a few speeds, each with its own code."""

from typing import Any, override

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)

from .entity import DawnSunConfigEntry, DawnSunPart
from .models import Button

PARALLEL_UPDATES = 1

_SPEED = "speed"  # 1 is the slowest
# Up to version 0.4.0 the speed was stored as the button byte used then
_OLD_LAST_SPEED = "last_speed"
_OLD_SPEEDS = {0x76: 1, 0x75: 2, 0x74: 3}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DawnSunConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the fan."""
    async_add_entities([DawnSunFan(entry)])


class DawnSunFan(DawnSunPart, FanEntity):
    """The fan motor."""

    _part = "fan"
    _attr_name = None
    _attr_percentage = 0
    _attr_supported_features = (
        FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
        | FanEntityFeature.SET_SPEED
    )

    def __init__(self, entry: DawnSunConfigEntry) -> None:
        """Initialize the fan."""
        super().__init__(entry)
        self._speeds = list(self._model.speeds)
        self._attr_speed_count = len(self._speeds)
        self._last_speed = self._speeds[0]

    @override
    def _stored(self) -> dict[str, Any]:
        return {**super()._stored(), _SPEED: self._speeds.index(self._last_speed) + 1}

    @override
    @callback
    def _restore(self, stored: dict[str, Any]) -> None:
        super()._restore(stored)
        speed = stored.get(_SPEED, _OLD_SPEEDS.get(stored.get(_OLD_LAST_SPEED)))
        if speed is not None and 1 <= speed <= len(self._speeds):
            self._last_speed = self._speeds[speed - 1]

    @override
    @callback
    def _show(self, is_on: bool) -> None:
        """Show the last speed, or off."""
        self._attr_percentage = self._percentage(self._last_speed) if is_on else 0

    @override
    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on at the given speed, or the last one used."""
        if percentage is None:
            percentage = self._percentage(self._last_speed)
        await self.async_set_percentage(percentage)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the fan off."""
        await self.async_set_percentage(0)

    @override
    async def async_set_percentage(self, percentage: int) -> None:
        """Pick the nearest speed at or above the percentage."""
        if percentage == 0:
            await self._press(self._model.fan_off)
        else:
            speed = percentage_to_ordered_list_item(self._speeds, percentage)
            await self._press(speed)
            self._last_speed = speed
        self._sent(percentage > 0)

    def _percentage(self, speed: Button) -> int:
        return ordered_list_item_to_percentage(self._speeds, speed)

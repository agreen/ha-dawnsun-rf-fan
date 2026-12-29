"""The fan motor: off and three speeds, each with its own code."""

from typing import Any, override

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)

from .entity import DawnSunConfigEntry, DawnSunPart
from .protocol import Button

PARALLEL_UPDATES = 1

_SPEEDS = [Button.FAN_LOW, Button.FAN_MEDIUM, Button.FAN_HIGH]
_SPEED = "speed"  # 1 (low) to 3 (high)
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
    _attr_speed_count = len(_SPEEDS)
    _attr_supported_features = (
        FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
        | FanEntityFeature.SET_SPEED
    )
    _last_speed = Button.FAN_LOW

    @override
    def _stored(self) -> dict[str, Any]:
        return {**super()._stored(), _SPEED: _SPEEDS.index(self._last_speed) + 1}

    @override
    @callback
    def _restore(self, stored: dict[str, Any]) -> None:
        super()._restore(stored)
        speed = stored.get(_SPEED, _OLD_SPEEDS.get(stored.get(_OLD_LAST_SPEED)))
        if speed is not None:
            self._last_speed = _SPEEDS[speed - 1]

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
            await self._press(Button.FAN_OFF)
        else:
            speed = percentage_to_ordered_list_item(_SPEEDS, percentage)
            await self._press(speed)
            self._last_speed = speed
        self._sent(percentage > 0)

    @staticmethod
    def _percentage(speed: Button) -> int:
        return ordered_list_item_to_percentage(_SPEEDS, speed)

"""The fan motor: off and three speeds, each with its own code."""

from typing import Any, override

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import ExtraStoredData, RestoredExtraData
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)

from .entity import DawnSunEntity
from .protocol import Button

PARALLEL_UPDATES = 1

_SPEEDS = [Button.FAN_LOW, Button.FAN_MEDIUM, Button.FAN_HIGH]
_LAST_SPEED = "last_speed"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the fan."""
    async_add_entities([DawnSunFan(entry)])


class DawnSunFan(DawnSunEntity, FanEntity):
    """The fan motor."""

    _attr_name = None
    _attr_percentage = 0
    _attr_speed_count = len(_SPEEDS)
    _attr_supported_features = (
        FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
        | FanEntityFeature.SET_SPEED
    )
    _last_speed = Button.FAN_LOW

    @property
    @override
    def extra_restore_state_data(self) -> ExtraStoredData:
        """Remember the last speed while the fan is off."""
        return RestoredExtraData({_LAST_SPEED: int(self._last_speed)})

    @override
    async def async_added_to_hass(self) -> None:
        """Restore the last known speed."""
        await super().async_added_to_hass()
        if (extra := await self.async_get_last_extra_data()) is not None:
            speed = extra.as_dict().get(_LAST_SPEED)
            if speed in _SPEEDS:
                self._last_speed = Button(speed)
        state = await self.async_get_last_state()
        if state is not None:
            self._attr_percentage = {
                STATE_ON: self._percentage(self._last_speed),
                STATE_OFF: 0,
            }.get(state.state)

    @property
    @override
    def is_on(self) -> bool | None:
        """Return None while it is not known whether the fan is running."""
        return None if self.percentage is None else self.percentage > 0

    @override
    @callback
    def _power_changed(self, is_on: bool | None) -> None:
        """Follow the power buttons."""
        self._attr_percentage = 0 if is_on is False else None
        self.async_write_ha_state()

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
            percentage = self._percentage(speed)
        self._attr_percentage = percentage
        self.async_write_ha_state()

    @staticmethod
    def _percentage(speed: Button) -> int:
        return ordered_list_item_to_percentage(_SPEEDS, speed)

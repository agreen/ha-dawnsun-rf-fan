"""Shared base for all entities."""

from dataclasses import dataclass
from typing import override

from homeassistant.components.radio_frequency import async_send_command
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import Event, EventStateChangedData, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_SWITCHES, CONF_TRANSMITTER, DOMAIN
from .protocol import Button, FanCommand


@dataclass
class DawnSunData:
    """What a fan's entities share while it is loaded."""

    brightness_hold_seconds: float


type DawnSunConfigEntry = ConfigEntry[DawnSunData]


class DawnSunEntity(RestoreEntity):
    """An entity that presses remote buttons.

    The fan never answers, so the state is only what was last sent. assumed_state is left
    off on purpose: it would replace the normal switch with separate on and off buttons.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: DawnSunConfigEntry) -> None:
        """Initialize the entity."""
        self._transmitter: str = entry.data[CONF_TRANSMITTER]
        self._switches = [entry.data[key] for key in CONF_SWITCHES]
        self._attr_unique_id = entry.entry_id
        self._power_signal = f"{DOMAIN}_{entry.entry_id}_power"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="DawnSun",
            model="TX028C-S compatible fan",
        )

    @property
    @override
    def available(self) -> bool:
        """Available while the transmitter is."""
        state = self.hass.states.get(self._transmitter)
        return state is not None and state.state != STATE_UNAVAILABLE

    @override
    async def async_added_to_hass(self) -> None:
        """Follow the transmitter's availability."""
        await super().async_added_to_hass()

        # Home Assistant has a base class for this, but its internals changed between
        # 2026.10 and 2026.12, so only the public functions are used here.
        @callback
        def transmitter_changed(event: Event[EventStateChangedData]) -> None:
            self.async_write_ha_state()

        self.async_on_remove(
            async_track_state_change_event(
                self.hass, self._transmitter, transmitter_changed
            )
        )

        self.async_on_remove(
            async_dispatcher_connect(self.hass, self._power_signal, self._power_changed)
        )

    @callback
    def _power_changed(self, is_on: bool | None) -> None:
        """React to a power button. None means the fan was told to come back on.

        What it comes back to (speed, light) is not known.
        """

    @callback
    def _announce_power(self, is_on: bool | None) -> None:
        """Tell this fan's other entities about a power button."""
        async_dispatcher_send(self.hass, self._power_signal, is_on)

    async def _press(self, button: Button, hold_seconds: float = 0) -> None:
        """Send one button press. Raises if the transmitter could not be used."""
        await async_send_command(
            self.hass,
            self._transmitter,
            FanCommand(self._switches, button, hold_seconds),
            context=self._context,
        )

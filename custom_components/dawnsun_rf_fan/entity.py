"""Shared base for all entities."""

from dataclasses import dataclass, field
from typing import Any, override

from homeassistant.components.radio_frequency import async_send_command
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import Event, EventStateChangedData, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.restore_state import (
    ExtraStoredData,
    RestoredExtraData,
    RestoreEntity,
)

from .const import CONF_MODEL, CONF_SWITCHES, CONF_TRANSMITTER, DOMAIN
from .models import MODELS, Button, build_command


@dataclass
class DawnSunData:
    """What a fan's entities share while it is loaded."""

    brightness_hold_seconds: float
    parts_on: dict[str, bool] = field(default_factory=dict)  # fan and light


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
        self._model = MODELS[entry.data[CONF_MODEL]]
        self._transmitter: str = entry.data[CONF_TRANSMITTER]
        self._switches = [entry.data[key] for key in CONF_SWITCHES]
        self._attr_unique_id = entry.entry_id
        self._data = entry.runtime_data
        self._power_signal = f"{DOMAIN}_{entry.entry_id}_power"
        self._part_signal = f"{DOMAIN}_{entry.entry_id}_part"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer=None,  # not known, and older versions named one
            model=f"{self._model.name} compatible fan",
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

    async def _press(self, button: Button, hold_seconds: float = 0) -> None:
        """Send one button press. Raises if the transmitter could not be used."""
        await async_send_command(
            self.hass,
            self._transmitter,
            build_command(button, self._switches, hold_seconds),
            context=self._context,
        )


class DawnSunPart(DawnSunEntity):
    """The fan motor or the light: a part that the power code switches along with the other.

    The fan remembers its settings while the power is off, so power on is taken to bring
    back what was on before.
    """

    _part: str
    _before_power_off: bool | None = None

    @callback
    def _show(self, is_on: bool) -> None:
        """Set what the entity shows, without sending anything."""
        raise NotImplementedError

    @property
    @override
    def extra_restore_state_data(self) -> ExtraStoredData:
        """Keep what the state alone can't tell, also while unavailable."""
        return RestoredExtraData(self._stored())

    def _stored(self) -> dict[str, Any]:
        return {
            "on": self._data.parts_on[self._part],
            "before_power_off": self._before_power_off,
        }

    @callback
    def _restore(self, stored: dict[str, Any]) -> None:
        self._before_power_off = stored.get("before_power_off")

    @override
    async def async_added_to_hass(self) -> None:
        """Restore what was last sent. A new fan starts as off."""
        await super().async_added_to_hass()
        extra = await self.async_get_last_extra_data()
        stored = extra.as_dict() if extra else {}
        state = await self.async_get_last_state()
        self._restore(stored)
        self._update(stored.get("on", state is not None and state.state == STATE_ON))
        async_dispatcher_send(self.hass, self._part_signal, False)
        self.async_on_remove(
            async_dispatcher_connect(self.hass, self._power_signal, self._power_changed)
        )

    @callback
    def _update(self, is_on: bool) -> None:
        self._data.parts_on[self._part] = is_on
        self._show(is_on)

    @callback
    def _sent(self, is_on: bool) -> None:
        """Take over the state after this part's own code was sent."""
        self._before_power_off = None
        self._update(is_on)
        self.async_write_ha_state()
        async_dispatcher_send(self.hass, self._part_signal, True)

    @callback
    def _power_changed(self, is_on: bool) -> None:
        """Follow the power switch."""
        if is_on:
            if self._before_power_off is not None:
                self._update(self._before_power_off)
                self._before_power_off = None
        else:
            if self._before_power_off is None:
                self._before_power_off = self._data.parts_on[self._part]
            self._update(False)
        self.async_write_ha_state()

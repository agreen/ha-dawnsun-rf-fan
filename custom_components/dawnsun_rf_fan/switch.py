"""Power for the whole fan, motor and light together."""

from typing import Any, override

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import ExtraStoredData, RestoredExtraData

from .const import CONF_MODEL
from .entity import DawnSunConfigEntry, DawnSunEntity
from .models import MODELS, Button

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DawnSunConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the power switch, if it is known which codes are on and off."""
    if codes := MODELS[entry.data[CONF_MODEL]].power:
        async_add_entities([DawnSunPowerSwitch(entry, *codes)])


class DawnSunPowerSwitch(DawnSunEntity, SwitchEntity):
    """On while the fan or the light is on. It has separate codes for on and off."""

    _attr_translation_key = "power"
    # Power on was sent, but neither part is known to have been on before
    _on_without_parts = False

    def __init__(self, entry: DawnSunConfigEntry, on: Button, off: Button) -> None:
        """Initialize the switch."""
        super().__init__(entry)
        self._attr_unique_id = f"{entry.entry_id}_power"
        self._on = on
        self._off = off

    @property
    @override
    def is_on(self) -> bool:
        """Return whether anything is on."""
        return self._on_without_parts or any(self._data.parts_on.values())

    @property
    @override
    def extra_restore_state_data(self) -> ExtraStoredData:
        """Keep what the fan and light can't tell."""
        return RestoredExtraData({"on_without_parts": self._on_without_parts})

    @override
    async def async_added_to_hass(self) -> None:
        """Restore, and follow the fan and light."""
        await super().async_added_to_hass()
        if (extra := await self.async_get_last_extra_data()) is not None:
            self._on_without_parts = extra.as_dict().get("on_without_parts", False)
        self.async_on_remove(
            async_dispatcher_connect(self.hass, self._part_signal, self._part_changed)
        )

    @callback
    def _part_changed(self, was_sent: bool) -> None:
        """The fan or light was used, or restored."""
        if was_sent:
            self._on_without_parts = False
        self.async_write_ha_state()

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the power on."""
        await self._press(self._on)
        async_dispatcher_send(self.hass, self._power_signal, True)
        self._on_without_parts = not any(self._data.parts_on.values())
        self.async_write_ha_state()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the power off."""
        await self._press(self._off)
        async_dispatcher_send(self.hass, self._power_signal, False)
        self._on_without_parts = False
        self.async_write_ha_state()

"""How long the brightness button is held."""

from typing import override

from homeassistant.components.number import NumberDeviceClass, RestoreNumber
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_MODEL, MAX_HOLD_SECONDS, MIN_HOLD_SECONDS
from .entity import DawnSunConfigEntry, DawnSunEntity
from .models import MODELS

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DawnSunConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the hold time, if the remote has a brightness button."""
    if MODELS[entry.data[CONF_MODEL]].brightness is not None:
        async_add_entities([DawnSunHoldTime(entry)])


class DawnSunHoldTime(DawnSunEntity, RestoreNumber):
    """A setting kept in Home Assistant. Changing it sends nothing."""

    _attr_translation_key = "brightness_hold"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_device_class = NumberDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_native_min_value = MIN_HOLD_SECONDS
    _attr_native_max_value = MAX_HOLD_SECONDS
    _attr_native_step = 0.1

    def __init__(self, entry: DawnSunConfigEntry) -> None:
        """Initialize the number."""
        super().__init__(entry)
        self._attr_unique_id = f"{entry.entry_id}_brightness_hold"

    @property
    @override
    def native_value(self) -> float:
        """Return the hold time."""
        return self._data.brightness_hold_seconds

    @override
    async def async_added_to_hass(self) -> None:
        """Restore the last hold time."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            self._data.brightness_hold_seconds = min(
                max(last.native_value, MIN_HOLD_SECONDS), MAX_HOLD_SECONDS
            )

    @override
    async def async_set_native_value(self, value: float) -> None:
        """Set the hold time."""
        self._data.brightness_hold_seconds = value
        self.async_write_ha_state()

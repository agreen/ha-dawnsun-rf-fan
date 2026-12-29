"""Power for the whole fan, motor and light together."""

from typing import override

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DawnSunEntity
from .protocol import Button

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the power buttons."""
    async_add_entities(
        [
            DawnSunPowerButton(entry, "power_on", Button.POWER_ON, None),
            DawnSunPowerButton(entry, "power_off", Button.POWER_OFF, False),
        ]
    )


class DawnSunPowerButton(DawnSunEntity, ButtonEntity):
    """Switches the motor and light together."""

    def __init__(
        self, entry: ConfigEntry, key: str, button: Button, result: bool | None
    ) -> None:
        """Initialize the button. The result is what the fan and light then show."""
        super().__init__(entry)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._button = button
        self._result = result

    @override
    async def async_press(self) -> None:
        """Send the code, then update the fan and light."""
        await self._press(self._button)
        self._announce_power(self._result)

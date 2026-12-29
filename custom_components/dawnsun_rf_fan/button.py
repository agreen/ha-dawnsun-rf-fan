"""Buttons for the light settings that can only be cycled through."""

from typing import override

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DawnSunConfigEntry, DawnSunEntity
from .protocol import Button

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DawnSunConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    async_add_entities(
        [
            DawnSunColorButton(entry),
            DawnSunBrightnessButton(entry),
        ]
    )


class DawnSunColorButton(DawnSunEntity, ButtonEntity):
    """Moves the light to its next color. The fan never says which one that is."""

    _attr_translation_key = "change_color"

    def __init__(self, entry: DawnSunConfigEntry) -> None:
        """Initialize the button."""
        super().__init__(entry)
        self._attr_unique_id = f"{entry.entry_id}_change_color"

    @override
    async def async_press(self) -> None:
        """Send the code once."""
        await self._press(Button.LIGHT_COLOR)


class DawnSunBrightnessButton(DawnSunEntity, ButtonEntity):
    """Holds the brightness button for the time set in the number entity.

    The light gets brighter or dimmer while it is held and turns around at the ends.
    """

    _attr_translation_key = "change_brightness"

    def __init__(self, entry: DawnSunConfigEntry) -> None:
        """Initialize the button."""
        super().__init__(entry)
        self._attr_unique_id = f"{entry.entry_id}_change_brightness"

    @override
    async def async_press(self) -> None:
        """Send the code for the chosen time."""
        await self._press(Button.LIGHT_BRIGHTNESS, self._data.brightness_hold_seconds)

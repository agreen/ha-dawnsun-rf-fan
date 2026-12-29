"""Buttons for codes whose result can't be known, such as the light's next color."""

from typing import override

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_MODEL
from .entity import DawnSunConfigEntry, DawnSunEntity
from .models import MODELS, Button

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DawnSunConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons that the remote has."""
    model = MODELS[entry.data[CONF_MODEL]]
    entities: list[ButtonEntity] = [
        DawnSunCodeButton(entry, key, code) for key, code in model.buttons.items()
    ]
    if model.brightness is not None:
        entities.append(DawnSunBrightnessButton(entry, model.brightness))
    async_add_entities(entities)


class DawnSunCodeButton(DawnSunEntity, ButtonEntity):
    """Sends one code. What it changed can't be known, for example which color is next."""

    def __init__(self, entry: DawnSunConfigEntry, key: str, code: Button) -> None:
        """Initialize the button."""
        super().__init__(entry)
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._code = code

    @override
    async def async_press(self) -> None:
        """Send the code once."""
        await self._press(self._code)


class DawnSunBrightnessButton(DawnSunEntity, ButtonEntity):
    """Holds the brightness button for the time set in the number entity.

    The light gets brighter or dimmer while it is held and turns around at the ends.
    """

    _attr_translation_key = "change_brightness"

    def __init__(self, entry: DawnSunConfigEntry, code: Button) -> None:
        """Initialize the button."""
        super().__init__(entry)
        self._attr_unique_id = f"{entry.entry_id}_change_brightness"
        self._code = code

    @override
    async def async_press(self) -> None:
        """Send the code for the chosen time."""
        await self._press(self._code, self._data.brightness_hold_seconds)

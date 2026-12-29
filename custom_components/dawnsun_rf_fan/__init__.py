"""The DawnSun RF Ceiling Fan integration."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import CONF_MODEL, DEFAULT_HOLD_SECONDS, DOMAIN
from .entity import DawnSunConfigEntry, DawnSunData
from .models import DEFAULT_MODEL

PLATFORMS = [
    Platform.BUTTON,
    Platform.FAN,
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SWITCH,
]


async def async_migrate_entry(hass: HomeAssistant, entry: DawnSunConfigEntry) -> bool:
    """Up to version 0.4.0 there was only one remote model, so it was not stored."""
    if entry.version == 1 and entry.minor_version < 2:
        hass.config_entries.async_update_entry(
            entry, data={CONF_MODEL: DEFAULT_MODEL, **entry.data}, minor_version=2
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: DawnSunConfigEntry) -> bool:
    """Set up a fan from a config entry."""
    entry.runtime_data = DawnSunData(DEFAULT_HOLD_SECONDS)

    # Version 0.3.0 had two power buttons where there is now one switch
    registry = er.async_get(hass)
    for key in ("power_on", "power_off"):
        if entity_id := registry.async_get_entity_id(
            Platform.BUTTON, DOMAIN, f"{entry.entry_id}_{key}"
        ):
            registry.async_remove(entity_id)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DawnSunConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

"""The DawnSun RF Ceiling Fan integration."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DEFAULT_HOLD_SECONDS
from .entity import DawnSunConfigEntry, DawnSunData

PLATFORMS = [Platform.BUTTON, Platform.FAN, Platform.LIGHT, Platform.NUMBER]


async def async_setup_entry(hass: HomeAssistant, entry: DawnSunConfigEntry) -> bool:
    """Set up a fan from a config entry."""
    entry.runtime_data = DawnSunData(DEFAULT_HOLD_SECONDS)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DawnSunConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

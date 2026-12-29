"""The fan and light entities."""

import pytest
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dawnsun_rf_fan.const import DOMAIN

FAN = "fan.bedroom"
LIGHT = "light.bedroom_light"
TRANSMITTER = "radio_frequency.fake"
SWITCHES = {"switch_1": True, "switch_2": False, "switch_3": True, "switch_4": False}


@pytest.fixture
def entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, title="Bedroom", data={"transmitter": TRANSMITTER, **SWITCHES}
    )
    entry.add_to_hass(hass)
    return entry


async def _setup(hass, entry) -> None:
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _call(hass, entity_id, service, **data) -> None:
    await hass.services.async_call(
        entity_id.split(".")[0],
        service,
        {"entity_id": entity_id, **data},
        blocking=True,
    )


async def test_light(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, LIGHT, "turn_on")
    assert hass.states.get(LIGHT).state == "on"
    # Shown as a normal switch, not as separate on and off buttons
    for entity_id in (FAN, LIGHT):
        assert "assumed_state" not in hass.states.get(entity_id).attributes
    await _call(hass, LIGHT, "turn_off")
    assert hass.states.get(LIGHT).state == "off"
    assert transmitter.codes == ["FC6572", "FC6571"]


@pytest.mark.parametrize(
    ("asked", "code", "shown"),
    [
        (1, "FC6576", 33),
        (33, "FC6576", 33),
        (34, "FC6575", 66),
        (66, "FC6575", 66),
        (67, "FC6574", 100),
        (100, "FC6574", 100),
    ],
)
async def test_fan_speed(hass, transmitter, entry, asked, code, shown) -> None:
    await _setup(hass, entry)
    await _call(hass, FAN, "set_percentage", percentage=asked)
    assert transmitter.codes == [code]
    assert hass.states.get(FAN).attributes["percentage"] == shown


async def test_fan_off_then_on_uses_last_speed(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, FAN, "turn_on")
    await _call(hass, FAN, "set_percentage", percentage=66)
    await _call(hass, FAN, "turn_off")
    assert hass.states.get(FAN).state == "off"
    await _call(hass, FAN, "turn_on")
    await _call(hass, FAN, "set_percentage", percentage=0)
    assert transmitter.codes == ["FC6576", "FC6575", "FC6577", "FC6575", "FC6577"]


async def test_restore(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, FAN, "set_percentage", percentage=66)
    await _call(hass, LIGHT, "turn_on")
    transmitter.sent.clear()

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(FAN).attributes["percentage"] == 66
    assert hass.states.get(LIGHT).state == "on"
    assert transmitter.sent == []

    await _call(hass, FAN, "turn_off")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(FAN).state == "off"
    await _call(hass, FAN, "turn_on")
    assert transmitter.codes == ["FC6577", "FC6575"]


async def test_power_off(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, FAN, "set_percentage", percentage=66)
    await _call(hass, LIGHT, "turn_on")
    transmitter.sent.clear()
    await _call(hass, "button.bedroom_power_off", "press")
    assert transmitter.codes == ["FC657D"]
    assert hass.states.get(FAN).state == "off"
    assert hass.states.get(LIGHT).state == "off"
    await _call(hass, FAN, "turn_on")
    assert transmitter.codes[-1] == "FC6575"


async def test_power_on_makes_state_unknown(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, "button.bedroom_power_off", "press")
    await _call(hass, "button.bedroom_power_on", "press")
    assert transmitter.codes == ["FC657D", "FC657E"]
    assert hass.states.get(FAN).state == "unknown"
    assert hass.states.get(LIGHT).state == "unknown"

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(FAN).state == "unknown"
    assert hass.states.get(LIGHT).state == "unknown"

    await _call(hass, FAN, "turn_off")
    await _call(hass, LIGHT, "turn_on")
    assert hass.states.get(FAN).state == "off"
    assert hass.states.get(LIGHT).state == "on"


async def test_power_only_affects_its_own_fan(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    other = MockConfigEntry(
        domain=DOMAIN,
        title="Office",
        data={"transmitter": TRANSMITTER, **SWITCHES, "switch_4": True},
    )
    other.add_to_hass(hass)
    await _setup(hass, other)
    await _call(hass, LIGHT, "turn_on")
    await _call(hass, "button.office_power_off", "press")
    assert hass.states.get(LIGHT).state == "on"


async def test_failed_power_off_keeps_state(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, LIGHT, "turn_on")
    transmitter.fail = True
    with pytest.raises(HomeAssistantError):
        await _call(hass, "button.bedroom_power_off", "press")
    assert hass.states.get(LIGHT).state == "on"


async def test_failed_send_keeps_state(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, LIGHT, "turn_off")
    transmitter.fail = True
    with pytest.raises(HomeAssistantError):
        await _call(hass, LIGHT, "turn_on")
    assert hass.states.get(LIGHT).state == "off"


async def test_follows_transmitter_availability_and_unloads(
    hass, transmitter, entry
) -> None:
    await _setup(hass, entry)
    hass.states.async_set(TRANSMITTER, "unavailable")
    await hass.async_block_till_done()
    assert hass.states.get(FAN).state == "unavailable"
    assert hass.states.get(LIGHT).state == "unavailable"
    assert await hass.config_entries.async_unload(entry.entry_id)

"""The entities of a fan."""

from dataclasses import replace
from unittest.mock import patch

import pytest
from homeassistant.core import State
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_load_restore_state_from_storage,
)

from custom_components.dawnsun_rf_fan.const import DOMAIN
from custom_components.dawnsun_rf_fan.models import MODELS

FAN = "fan.bedroom"
LIGHT = "light.bedroom_light"
POWER = "switch.bedroom_power"
COLOR = "button.bedroom_change_light_color"
BRIGHTNESS = "button.bedroom_change_brightness"
HOLD = "number.bedroom_brightness_hold_time"
TRANSMITTER = "radio_frequency.fake"
SWITCHES = {"switch_1": True, "switch_2": False, "switch_3": True, "switch_4": False}


@pytest.fixture
def entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Bedroom",
        data={"model": "tx028c_s", "transmitter": TRANSMITTER, **SWITCHES},
        minor_version=2,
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
    await _call(hass, LIGHT, "turn_off")
    assert hass.states.get(LIGHT).state == "off"
    assert transmitter.codes == ["039A8D", "039A8E"]


@pytest.mark.parametrize(
    ("asked", "code", "shown"),
    [
        (1, "039A89", 33),
        (33, "039A89", 33),
        (34, "039A8A", 66),
        (66, "039A8A", 66),
        (67, "039A8B", 100),
        (100, "039A8B", 100),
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
    assert transmitter.codes == ["039A89", "039A8A", "039A88", "039A8A", "039A88"]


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
    assert transmitter.codes == ["039A88", "039A8A"]


def _states(hass) -> tuple[str, str, str]:
    return tuple(hass.states.get(entity_id).state for entity_id in (POWER, FAN, LIGHT))


async def _reload(hass, entry) -> None:
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


async def test_new_fan_is_off(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    assert _states(hass) == ("off", "off", "off")
    # Shown as normal switches, not as separate on and off buttons
    for entity_id in (POWER, FAN, LIGHT):
        assert "assumed_state" not in hass.states.get(entity_id).attributes


async def test_power_follows_fan_and_light(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, LIGHT, "turn_on")
    await _call(hass, FAN, "turn_on")
    await _call(hass, LIGHT, "turn_off")
    assert _states(hass) == ("on", "on", "off")
    await _call(hass, FAN, "turn_off")
    assert _states(hass) == ("off", "off", "off")


@pytest.mark.parametrize("reload", [False, True])
async def test_power_brings_back_what_was_on(hass, transmitter, entry, reload) -> None:
    await _setup(hass, entry)
    await _call(hass, FAN, "set_percentage", percentage=66)
    await _call(hass, LIGHT, "turn_on")
    transmitter.sent.clear()
    await _call(hass, POWER, "turn_off")
    await _call(hass, POWER, "turn_off")
    assert _states(hass) == ("off", "off", "off")
    if reload:
        await _reload(hass, entry)
        assert _states(hass) == ("off", "off", "off")
    await _call(hass, POWER, "turn_on")
    assert _states(hass) == ("on", "on", "on")
    assert hass.states.get(FAN).attributes["percentage"] == 66
    assert transmitter.codes == ["039A82", "039A82", "039A81"]


async def test_power_brings_back_only_what_was_on(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, LIGHT, "turn_on")
    await _call(hass, POWER, "turn_off")
    await _call(hass, POWER, "turn_on")
    assert _states(hass) == ("on", "off", "on")


async def test_power_on_with_nothing_on_before(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, POWER, "turn_on")
    assert _states(hass) == ("on", "off", "off")
    await _reload(hass, entry)
    assert _states(hass) == ("on", "off", "off")
    await _call(hass, LIGHT, "turn_on")
    await _call(hass, LIGHT, "turn_off")
    assert _states(hass) == ("off", "off", "off")


async def test_state_survives_restart_while_offline(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, FAN, "set_percentage", percentage=100)
    hass.states.async_set(TRANSMITTER, "unavailable")
    await hass.async_block_till_done()
    assert hass.states.get(FAN).state == "unavailable"
    await _reload(hass, entry)
    hass.states.async_set(TRANSMITTER, "unknown")
    await hass.async_block_till_done()
    assert _states(hass) == ("on", "on", "off")
    assert hass.states.get(FAN).attributes["percentage"] == 100


async def test_update_from_0_3_0(hass, hass_storage, transmitter) -> None:
    """The fan keeps sending the same codes without being set up again.

    Unknown states become off, and the two power buttons go away.
    """
    # As version 0.3.0 and 0.4.0 stored it
    old_data = {"transmitter": TRANSMITTER, **SWITCHES}
    entry = MockConfigEntry(domain=DOMAIN, title="Bedroom", data=old_data)
    assert (entry.version, entry.minor_version) == (1, 1)
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    for domain, suffix, name in (
        ("button", "_power_on", "bedroom_power_on"),
        ("button", "_power_off", "bedroom_power_off"),
        ("fan", "", "bedroom"),
        ("light", "", "bedroom_light"),
    ):
        registry.async_get_or_create(
            domain,
            DOMAIN,
            f"{entry.entry_id}{suffix}",
            config_entry=entry,
            suggested_object_id=name,
        )
    now = dt_util.utcnow().isoformat()
    hass_storage["core.restore_state"] = {
        "version": 1,
        "key": "core.restore_state",
        "data": [
            {"state": state.as_dict(), "extra_data": extra, "last_seen": now}
            for state, extra in (
                (State(FAN, "unknown"), {"last_speed": 0x75}),
                (State(LIGHT, "on"), None),
            )
        ],
    }
    await async_mock_load_restore_state_from_storage(hass)
    await _setup(hass, entry)
    assert entry.data == {"model": "tx028c_s", **old_data}
    assert entry.minor_version == 2
    assert _states(hass) == ("on", "off", "on")
    await _call(hass, FAN, "turn_on")
    assert transmitter.codes == ["039A8A"]
    buttons = [e for e in registry.entities if e.startswith("button.")]
    assert sorted(buttons) == [BRIGHTNESS, COLOR]


async def test_power_only_affects_its_own_fan(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    other = MockConfigEntry(
        domain=DOMAIN,
        title="Office",
        data={**entry.data, "switch_4": True},
        minor_version=2,
    )
    other.add_to_hass(hass)
    await _setup(hass, other)
    await _call(hass, LIGHT, "turn_on")
    assert hass.states.get("switch.office_power").state == "off"
    await _call(hass, "switch.office_power", "turn_off")
    assert hass.states.get(LIGHT).state == "on"


async def test_failed_power_keeps_state(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, LIGHT, "turn_on")
    transmitter.fail = True
    with pytest.raises(HomeAssistantError):
        await _call(hass, POWER, "turn_off")
    assert _states(hass) == ("on", "off", "on")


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


async def test_color(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    await _call(hass, LIGHT, "turn_on")
    await _call(hass, COLOR, "press")
    assert transmitter.codes == ["039A8D", "039A92"]
    assert transmitter.sent[-1].repeat_count == 6
    assert hass.states.get(LIGHT).state == "on"


@pytest.mark.parametrize(
    ("seconds", "frames"), [(None, 23), (0.3, 7), (2, 46), (4, 93)]
)
async def test_brightness_hold(hass, transmitter, entry, seconds, frames) -> None:
    await _setup(hass, entry)
    if seconds is not None:
        await _call(hass, HOLD, "set_value", value=seconds)
    assert transmitter.sent == []
    await _call(hass, BRIGHTNESS, "press")
    assert transmitter.codes == ["039A91"]
    command = transmitter.sent[0]
    assert command.repeat_count + 1 == frames
    # Must stay under an ESP32's 5 second watchdog
    frame_us = sum(abs(timing) for timing in command.get_raw_timings())
    assert frame_us * frames < 4_100_000


async def test_hold_time_limits_and_restore(hass, transmitter, entry) -> None:
    await _setup(hass, entry)
    assert float(hass.states.get(HOLD).state) == 1
    with pytest.raises(ServiceValidationError):
        await _call(hass, HOLD, "set_value", value=5)
    await _call(hass, HOLD, "set_value", value=2.5)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert float(hass.states.get(HOLD).state) == 2.5
    await _call(hass, BRIGHTNESS, "press")
    assert transmitter.sent[0].repeat_count + 1 == 58


async def test_tr220a(hass, transmitter) -> None:
    """Only what this remote can do, and nothing that pretends to know the light."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Office",
        data={
            "model": "tr220a",
            "transmitter": TRANSMITTER,
            "switch_1": False,
            "switch_2": True,
            "switch_3": True,
            "switch_4": False,
        },
        minor_version=2,
    )
    entry.add_to_hass(hass)
    await _setup(hass, entry)
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert sorted(entity.entity_id for entity in entities) == [
        "button.office_power_code_64",
        "button.office_power_code_65",
        "button.office_toggle_light",
        "fan.office",
    ]
    for percentage in (33, 66, 100, 0):
        await _call(hass, "fan.office", "set_percentage", percentage=percentage)
    for button in ("toggle_light", "power_code_64", "power_code_65"):
        await _call(hass, f"button.office_{button}", "press")
    assert transmitter.codes == [
        "0006FC",
        "0006FD",
        "0006FE",
        "0006FF",
        "0006E4",
        "000664",
        "000665",
    ]

    # Once it is known which power code is on, they can become a normal switch
    tr220a = MODELS["tr220a"]
    known = replace(
        tr220a,
        power=(tr220a.buttons["power_65"], tr220a.buttons["power_64"]),
        buttons={"toggle_light": tr220a.buttons["toggle_light"]},
    )
    transmitter.sent.clear()
    with patch.dict(MODELS, tr220a=known):
        await _reload(hass, entry)
        entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        assert sorted(entity.entity_id for entity in entities) == [
            "button.office_toggle_light",
            "fan.office",
            "switch.office_power",
        ]
        await _call(hass, "fan.office", "set_percentage", percentage=66)
        await _call(hass, "switch.office_power", "turn_off")
        assert hass.states.get("fan.office").state == "off"
        await _call(hass, "switch.office_power", "turn_on")
        assert hass.states.get("fan.office").attributes["percentage"] == 66
    assert transmitter.codes == ["0006FD", "000664", "000665"]

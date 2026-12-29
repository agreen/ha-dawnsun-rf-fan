"""Setting up a fan from the UI."""

from unittest.mock import patch

import probatio
import pytest

from custom_components.dawnsun_rf_fan.const import DOMAIN

SWITCHES = {"switch_1": True, "switch_2": False, "switch_3": True, "switch_4": False}
DATA = {"transmitter": "radio_frequency.fake", **SWITCHES}  # as stored
FORM = {"transmitter": "radio_frequency.fake", "remote": "A"}  # as filled in


@pytest.fixture(autouse=True)
def _no_pause():
    with patch("custom_components.dawnsun_rf_fan.config_flow._TEST_PAUSE", 0):
        yield


async def _start(hass):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})


async def _next(hass, result, data):
    result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    await hass.async_block_till_done()
    return result


async def _pick(hass, result, option):
    return await _next(hass, result, {"next_step_id": option})


async def test_add_with_test_and_change(hass, transmitter) -> None:
    result = await _start(hass)
    assert result["step_id"] == "user"
    [remote] = [key for key in result["data_schema"].schema if key == "remote"]
    assert remote.default is probatio.UNDEFINED
    options = result["data_schema"].schema[remote].config["options"]
    assert len(options) == 16
    assert options[10] == {"value": "A", "label": "up, down, up, down = A (039A)"}

    wrong = {**FORM, "remote": "B"}
    result = await _next(hass, result, {"name": "Bedroom", **wrong})
    assert result["step_id"] == "ready"
    assert result["description_placeholders"] == {
        "remote": "up, down, up, up = B (039B)"
    }
    assert transmitter.sent == []

    result = await _pick(hass, result, "test")
    assert result["step_id"] == "tested"
    assert transmitter.codes == ["039B8E", "039B8D"]

    result = await _pick(hass, result, "change")
    defaults = {str(key): key.default() for key in result["data_schema"].schema}
    assert defaults == {"name": "Bedroom", **wrong}

    result = await _next(hass, result, {"name": "Bedroom", **FORM})
    result = await _pick(hass, result, "finish")
    assert result["type"] == "create_entry"
    assert result["title"] == "Bedroom"
    assert result["data"] == DATA
    assert hass.states.get("fan.bedroom") is not None


async def test_test_fails(hass, transmitter) -> None:
    transmitter.fail = True
    result = await _next(hass, await _start(hass), {"name": "Bedroom", **FORM})
    result = await _pick(hass, result, "test")
    assert result["step_id"] == "test_failed"
    transmitter.fail = False
    result = await _pick(hass, result, "test")
    assert result["step_id"] == "tested"


async def test_duplicate_and_reconfigure(hass, transmitter) -> None:
    result = await _next(hass, await _start(hass), {"name": "Bedroom", **FORM})
    await _pick(hass, result, "finish")

    result = await _next(hass, await _start(hass), {"name": "Again", **FORM})
    assert result["reason"] == "already_configured"

    [entry] = hass.config_entries.async_entries(DOMAIN)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
    )
    assert result["step_id"] == "reconfigure"
    defaults = {str(key): key.default() for key in result["data_schema"].schema}
    assert defaults == FORM
    result = await _next(hass, result, {**FORM, "remote": "2"})
    result = await _pick(hass, result, "finish")
    assert result["reason"] == "reconfigure_successful"
    assert entry.data == {**DATA, "switch_1": False}


async def test_no_transmitters(hass) -> None:
    result = await _start(hass)
    assert result["reason"] == "no_transmitters"


async def test_transmitter_cannot_send_at_304_mhz(hass, add_transmitter) -> None:
    await add_transmitter(low=433_000_000, high=434_000_000)
    result = await _start(hass)
    assert result["reason"] == "no_compatible_transmitters"

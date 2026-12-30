"""Setting up a fan from the UI."""

from unittest.mock import patch

import probatio
import pytest

from custom_components.dawnsun_rf_fan.const import DOMAIN

SWITCHES = {"switch_1": True, "switch_2": False, "switch_3": True, "switch_4": False}
DATA = {
    "model": "tx028c_s",
    "transmitter": "radio_frequency.fake",
    **SWITCHES,
}  # as stored
FORM = {"transmitter": "radio_frequency.fake", "remote": "A"}  # as filled in


@pytest.fixture(autouse=True)
def _no_pause():
    with patch("custom_components.dawnsun_rf_fan.config_flow._TEST_PAUSE", 0):
        yield


async def _start(hass):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})


async def _start_remote(hass, name="Bedroom", model="tx028c_s"):
    """Start, and fill in the first form."""
    return await _next(hass, await _start(hass), {"name": name, "model": model})


async def _next(hass, result, data):
    result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    await hass.async_block_till_done()
    return result


async def _pick(hass, result, option):
    return await _next(hass, result, {"next_step_id": option})


async def test_add_with_test_and_change(hass, transmitter) -> None:
    result = await _start(hass)
    assert result["step_id"] == "manual"
    result = await _next(hass, result, {"name": "Bedroom", "model": "tx028c_s"})
    assert result["step_id"] == "remote"
    [remote] = [key for key in result["data_schema"].schema if key == "remote"]
    assert remote.default is probatio.UNDEFINED
    options = result["data_schema"].schema[remote].config["options"]
    assert len(options) == 16
    assert options[10] == {"value": "A", "label": "up, down, up, down = 1010 (FC65)"}

    wrong = {**FORM, "remote": "B"}
    result = await _next(hass, result, wrong)
    assert result["step_id"] == "ready"
    assert result["description_placeholders"] == {
        "remote": "TX028C-S: up, down, up, up = 1011 (FC64)"
    }
    assert transmitter.sent == []

    result = await _pick(hass, result, "test")
    assert result["step_id"] == "tested"
    assert transmitter.codes == ["FC6471", "FC6472"]

    result = await _pick(hass, result, "change")
    defaults = {str(key): key.default() for key in result["data_schema"].schema}
    assert defaults == {"name": "Bedroom", "model": "tx028c_s"}
    result = await _next(hass, result, defaults)
    defaults = {str(key): key.default() for key in result["data_schema"].schema}
    assert defaults == wrong

    result = await _next(hass, result, FORM)
    result = await _pick(hass, result, "finish")
    assert result["type"] == "create_entry"
    assert result["title"] == "Bedroom"
    assert result["data"] == DATA
    assert hass.states.get("fan.bedroom") is not None


async def test_test_fails(hass, transmitter) -> None:
    transmitter.fail = True
    result = await _next(hass, await _start_remote(hass), FORM)
    result = await _pick(hass, result, "test")
    assert result["step_id"] == "test_failed"
    transmitter.fail = False
    result = await _pick(hass, result, "test")
    assert result["step_id"] == "tested"


async def test_duplicate_and_reconfigure(hass, transmitter) -> None:
    result = await _next(hass, await _start_remote(hass), FORM)
    await _pick(hass, result, "finish")

    result = await _next(hass, await _start_remote(hass, "Again"), FORM)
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


async def test_add_tr220a(hass, transmitter) -> None:
    result = await _start_remote(hass, "Office", "tr220a")
    [remote] = [key for key in result["data_schema"].schema if key == "remote"]
    options = result["data_schema"].schema[remote].config["options"]
    assert options[6] == {"value": "6", "label": "off, on, on, off = 0110 (FFF9)"}
    result = await _next(hass, result, {**FORM, "remote": "6"})
    result = await _pick(hass, result, "test")
    assert transmitter.codes == ["FFF91B", "FFF91B"]
    assert transmitter.sent[0].frequency == 304_250_000

    # Another remote starts without the switches of this one
    result = await _pick(hass, result, "change")
    result = await _next(hass, result, {"name": "Office", "model": "tx028c_s"})
    [remote] = [key for key in result["data_schema"].schema if key == "remote"]
    assert remote.default is probatio.UNDEFINED


async def test_save_tr220a_without_testing(hass, transmitter) -> None:
    result = await _start_remote(hass, "Office", "tr220a")
    result = await _next(hass, result, {**FORM, "remote": "6"})
    result = await _pick(hass, result, "finish")
    assert result["data"]["model"] == "tr220a"
    assert hass.states.get("fan.office") is not None
    assert transmitter.sent == []


async def test_no_transmitters(hass) -> None:
    result = await _start_remote(hass)
    assert result["reason"] == "no_transmitters"


async def test_transmitter_cannot_send_at_304_mhz(hass, add_transmitter) -> None:
    await add_transmitter(low=433_000_000, high=434_000_000)
    result = await _start_remote(hass)
    assert result["reason"] == "no_compatible_transmitters"
    assert result["description_placeholders"] == {"frequency": "304"}

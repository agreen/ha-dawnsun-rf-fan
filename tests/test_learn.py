"""Recognizing remotes, and learning one during setup."""

import asyncio

import pytest
from homeassistant.data_entry_flow import FlowResultType
from received import TR223A_LIGHT, TX028C_LIGHT_OFF

from custom_components.dawnsun_rf_fan import learn
from custom_components.dawnsun_rf_fan.const import DOMAIN
from custom_components.dawnsun_rf_fan.decode import HeardButton, decode
from custom_components.dawnsun_rf_fan.models import MODELS

LIGHT_OFF = HeardButton("tx028c_s", 0b1010, 0x71)
TR223A = HeardButton("tr220a", 0b1000, 0x1A)


@pytest.mark.parametrize(
    ("timings", "heard"), [(TX028C_LIGHT_OFF, LIGHT_OFF), (TR223A_LIGHT, TR223A)]
)
def test_decode_received(timings, heard) -> None:
    assert list(decode(timings)) == [heard]
    assert list(decode(timings[:-1])) == [heard]  # no pause at the end
    assert list(decode([90, -60, 2000, -200, *timings, *timings])) == [heard, heard]


@pytest.mark.parametrize("model_key", MODELS)
def test_decode_what_we_send(model_key) -> None:
    """Every switch setting and button byte comes back."""
    for remote_id in range(16):
        for button in MODELS[model_key].speeds:
            timings = button.to_command(remote_id=remote_id).get_raw_timings()
            assert list(decode(timings)) == [
                HeardButton(model_key, remote_id, int(button))
            ]


@pytest.mark.parametrize(
    "timings",
    [
        [],
        [-10000],
        [400, -10000],
        TX028C_LIGHT_OFF[2:],  # a bit is missing
        [400, -800, *TX028C_LIGHT_OFF],  # a longer code
        [-timing for timing in TX028C_LIGHT_OFF],  # pulses and pauses swapped
        [timing * 2 for timing in TX028C_LIGHT_OFF],  # too slow
        [400, *[-400, 800] * 24, -10000],  # another remote's code, 000000
        [80, -70] * 60,  # noise
    ],
)
def test_decode_ignores_other_signals(timings) -> None:
    assert list(decode(timings)) == []


@pytest.fixture(autouse=True)
def _short_waits(monkeypatch) -> None:
    monkeypatch.setattr(learn, "WAIT_SECONDS", 0.5)
    monkeypatch.setattr(learn, "RELEASED_SECONDS", 0.05)


async def _start(hass, option: str = "learn"):
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["learn", "manual"]
    result = await flow.async_configure(result["flow_id"], {"next_step_id": option})
    await asyncio.sleep(0)
    return result


async def _press(hass, receiver, timings: list[int]):
    """Press a button: the remote repeats its frame. Return where setup is then."""
    receiver.hear(*[timings] * 7)
    return await _wait(hass)


async def _wait(hass):
    """Return the step after the one that is listening now."""
    flows = hass.config_entries.flow
    [flow] = flows.async_progress()
    task = flows._progress[flow["flow_id"]]._listening
    await asyncio.wait([task])
    await hass.async_block_till_done()
    return await flows.async_configure(flow["flow_id"])


@pytest.mark.parametrize(
    ("timings", "model_key", "shown", "switches"),
    [
        (
            TX028C_LIGHT_OFF,
            "tx028c_s",
            "up, down, up, down = 1010 (FC65)",
            [True, False, True, False],
        ),
        (
            TR223A_LIGHT,
            "tr220a",
            "on, off, off, off = 1000 (FFF7)",
            [True, False, False, False],
        ),
    ],
)
async def test_learn(
    hass, transmitter, receiver, timings, model_key, shown, switches
) -> None:
    result = await _start(hass)
    assert result["type"] is FlowResultType.SHOW_PROGRESS
    assert result["progress_action"] == "first_press"

    result = await _press(hass, receiver, timings)
    assert result["progress_action"] == "second_press"

    result = await _press(hass, receiver, timings)
    assert result["step_id"] == "learned"
    assert result["description_placeholders"]["model"] == MODELS[model_key].name
    assert result["description_placeholders"]["example"] == shown
    assert transmitter.codes == []

    configure = hass.config_entries.flow.async_configure
    result = await configure(
        result["flow_id"], {"name": "Bedroom", "transmitter": transmitter.entity_id}
    )
    assert result["step_id"] == "ready"
    result = await configure(result["flow_id"], {"next_step_id": "finish"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Bedroom"
    assert result["data"] == {
        "model": model_key,
        "transmitter": transmitter.entity_id,
        **{f"switch_{i}": is_on for i, is_on in enumerate(switches, 1)},
    }


async def test_learn_two_different_remotes(hass, receiver) -> None:
    await _start(hass)
    await _press(hass, receiver, TX028C_LIGHT_OFF)
    result = await _press(hass, receiver, TR223A_LIGHT)
    assert result["step_id"] == "different_remotes"

    # Trying again starts over
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "learn"}
    )
    assert result["progress_action"] == "first_press"


async def test_learn_nothing_heard(hass, receiver) -> None:
    """One frame isn't enough, and neither are other signals."""
    await _start(hass)
    receiver.hear(TX028C_LIGHT_OFF, [400, -800] * 30, TR223A_LIGHT)
    result = await _wait(hass)
    assert result["step_id"] == "nothing_heard"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    assert result["step_id"] == "manual"


async def test_closing_setup_stops_listening(hass, receiver) -> None:
    result = await _start(hass)
    callbacks = receiver._RadioFrequencyReceiverEntity__signal_callbacks
    assert len(callbacks) == 1
    hass.config_entries.flow.async_abort(result["flow_id"])
    await hass.async_block_till_done()
    assert not callbacks


async def test_offline_receiver_goes_to_manual(hass, receiver) -> None:
    receiver._attr_available = False
    receiver.async_write_ha_state()
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["step_id"] == "manual"

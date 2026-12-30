"""Fixtures: a fake transmitter that records what it is asked to send, and a receiver."""

import pytest
from homeassistant.components.radio_frequency import (
    DATA_COMPONENT,
    RadioFrequencyReceivedSignal,
    RadioFrequencyReceiverEntity,
    RadioFrequencyTransmitterEntity,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component


class FakeTransmitter(RadioFrequencyTransmitterEntity):
    """Records commands instead of sending them."""

    _attr_name = "Fake"
    _attr_unique_id = "fake"

    def __init__(self, low: int = 300_000_000, high: int = 928_000_000) -> None:
        self._range = (low, high)
        self.sent = []
        self.fail = False

    @property
    def supported_frequency_ranges(self) -> list[tuple[int, int]]:
        return [self._range]

    async def async_send_command(self, command) -> None:
        if self.fail:
            raise HomeAssistantError("offline")
        self.sent.append(command)

    @property
    def codes(self) -> list[str]:
        return [f"{command.code:06X}" for command in self.sent]


class FakeReceiver(RadioFrequencyReceiverEntity):
    """Hears what a test tells it to."""

    _attr_name = "Fake receiver"
    _attr_unique_id = "fake_receiver"

    @property
    def supported_frequency_ranges(self) -> list[tuple[int, int]]:
        return [(0, 0xFFFFFFFF)]

    def hear(self, *signals: list[int]) -> None:
        for timings in signals:
            self._handle_received_signal(RadioFrequencyReceivedSignal(timings))


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    """Let Home Assistant load custom_components."""


@pytest.fixture
async def add_transmitter(hass):
    async def add(**kwargs) -> FakeTransmitter:
        assert await async_setup_component(hass, "radio_frequency", {})
        transmitter = FakeTransmitter(**kwargs)
        await hass.data[DATA_COMPONENT].async_add_entities([transmitter])
        return transmitter

    return add


@pytest.fixture
async def transmitter(add_transmitter) -> FakeTransmitter:
    return await add_transmitter()


@pytest.fixture
async def receiver(hass, transmitter) -> FakeReceiver:
    receiver = FakeReceiver()
    await hass.data[DATA_COMPONENT].async_add_entities([receiver])
    return receiver

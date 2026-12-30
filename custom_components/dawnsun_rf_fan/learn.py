"""Listen for a press of a supported remote."""

import asyncio
from collections import Counter

from homeassistant.components.radio_frequency import (
    RadioFrequencyReceivedSignal,
    async_get_receivers,
    async_subscribe_receiver,
)
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .decode import HeardButton, decode
from .models import MODELS, MODULATION

WAIT_SECONDS = 60
# A remote repeats a frame every 40 ms while a button is held
RELEASED_SECONDS = 1
# The same code twice, so a frame with a wrong bit doesn't count
_FRAMES_NEEDED = 2


@callback
def async_find_receivers(hass: HomeAssistant) -> list[str]:
    """Return the online receivers that could hear one of the remotes."""
    found: set[str] = set()
    for model in MODELS.values():
        try:
            found.update(async_get_receivers(hass, model.signal.frequency, MODULATION))
        except HomeAssistantError:
            return []  # no radio, or none that can receive
    return sorted(
        entity_id
        for entity_id in found
        if (state := hass.states.get(entity_id)) and state.state != STATE_UNAVAILABLE
    )


async def async_wait_for_press(hass: HomeAssistant) -> HeardButton | None:
    """Return the next press once the button is let go, or None if there was none."""
    heard: asyncio.Queue[HeardButton] = asyncio.Queue()

    @callback
    def received(signal: RadioFrequencyReceivedSignal) -> None:
        for button in decode(signal.timings):
            heard.put_nowait(button)

    unsubscribe = [
        async_subscribe_receiver(hass, receiver, received)
        for receiver in async_find_receivers(hass)
    ]
    try:
        counts: Counter[HeardButton] = Counter()
        async with asyncio.timeout(WAIT_SECONDS):
            while True:
                press = await heard.get()
                counts[press] += 1
                if counts[press] == _FRAMES_NEEDED:
                    break
        while True:
            try:
                async with asyncio.timeout(RELEASED_SECONDS):
                    await heard.get()
            except TimeoutError:
                return press
    except TimeoutError:
        return None
    finally:
        for stop in unsubscribe:
            stop()

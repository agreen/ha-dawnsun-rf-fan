"""Recognize the supported remotes in a received signal.

Nothing in this file depends on Home Assistant.
"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from .models import MODELS

_BITS = 24
_FRAME_LENGTH = 1 + 2 * _BITS  # a start pulse, then a pause and a pulse per bit
_MIN_GAP_US = 3000  # the pause after a frame, about 13 ms on these remotes

# A bit is a short and a long part, together 1150 to 1200 us. Receivers move the edges,
# most at the start of a frame, so only the total has to fit.
_MIN_BIT_US = 950
_MAX_BIT_US = 1450
_MIN_PART_US = 150


@dataclass(frozen=True, slots=True)
class HeardButton:
    """A button press of a supported remote."""

    model_key: str  # a key of MODELS
    remote_id: int  # the switches, 0 to 15, as in models.py
    button: int


def decode(timings: Sequence[int]) -> Iterator[HeardButton]:
    """Yield the button of every frame from a supported remote.

    Pulses are positive and pauses negative, in microseconds. The signal can hold
    several frames, and noise in front of them.
    """
    ends = [i for i, timing in enumerate(timings) if timing <= -_MIN_GAP_US]
    for end in (*ends, len(timings)):
        if (code := _read_frame(timings, end)) is None:
            continue
        for key, model in MODELS.items():
            if code >> 12 == model.signal.prefix:
                # A switch that is on is sent as 0
                yield HeardButton(key, code >> 8 & 0xF ^ 0xF, code & 0xFF)


def _read_frame(timings: Sequence[int], end: int) -> int | None:
    """Return the 24 bits just before end, or None if they aren't a frame."""
    start = end - _FRAME_LENGTH
    if start < 0 or timings[start] < _MIN_PART_US:
        return None
    # One more bit in front means that this is a longer code
    if start >= 2 and _is_bit(timings[start - 1], timings[start]):
        return None
    code = 0
    for i in range(start + 1, end, 2):
        pause, pulse = timings[i], timings[i + 1]
        if not _is_bit(pause, pulse):
            return None
        code = code << 1 | (-pause > pulse)  # a short pulse is a 1
    return code


def _is_bit(pause: int, pulse: int) -> bool:
    return (
        -pause >= _MIN_PART_US
        and pulse >= _MIN_PART_US
        and _MIN_BIT_US <= pulse - pause <= _MAX_BIT_US
    )

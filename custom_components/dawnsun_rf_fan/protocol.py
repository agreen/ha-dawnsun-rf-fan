"""The radio signal of TX028C-S style ceiling fan remotes.

Nothing in this file depends on Home Assistant. A button press is one 24-bit code:

    039     A             8B
    fixed   DIP switches  button

It is sent on/off keyed at 304 MHz, most significant bit first, 7 times in a row. A long
pulse counts as 1. Up to version 0.4.0 a short pulse did, so FC6574 then is 039A8B now.
"""

from collections.abc import Sequence
from enum import IntEnum
from typing import override

from rf_protocols import ModulationType, RadioFrequencyCommand

FREQUENCY = 304_000_000
MODULATION = ModulationType.OOK

_PREFIX = 0x039
_SHORT_US = 400
_LONG_US = 800
_GAP_US = 13_900
_FRAMES_PER_PRESS = 7
_FRAME_US = _SHORT_US + 24 * (_SHORT_US + _LONG_US) + _GAP_US


class Button(IntEnum):
    """The last byte of the code."""

    POWER_ON = 0x81
    POWER_OFF = 0x82
    FAN_OFF = 0x88
    FAN_LOW = 0x89
    FAN_MEDIUM = 0x8A
    FAN_HIGH = 0x8B
    LIGHT_ON = 0x8D
    LIGHT_OFF = 0x8E
    LIGHT_BRIGHTNESS = 0x91  # changes for as long as it is held
    LIGHT_COLOR = 0x92  # next color


def switches_to_digit(switches: Sequence[bool]) -> int:
    """Return the remote's own part of the code, 0 to 15 (True = up)."""
    if len(switches) != 4:
        raise ValueError("expected 4 DIP switches")
    digit = 0
    for is_up in switches:
        digit = digit << 1 | is_up
    return digit


def digit_to_switches(digit: int) -> list[bool]:
    """Return DIP switches 1 to 4 (True = up) for the remote's part of the code."""
    return [bool(digit >> position & 1) for position in (3, 2, 1, 0)]


def describe_remote(digit: int) -> str:
    """Return for example: up, down, up, down = A (039A)."""
    switches = ", ".join("up" if up else "down" for up in digit_to_switches(digit))
    return f"{switches} = {digit:X} ({_PREFIX:03X}{digit:X})"


def build_code(switches: Sequence[bool], button: Button) -> int:
    """Return the 24-bit code for DIP switches 1 to 4 (True = up) and a button."""
    return _PREFIX << 12 | switches_to_digit(switches) << 8 | button


class FanCommand(RadioFrequencyCommand):
    """One button press, or a button held down for a while."""

    def __init__(
        self, switches: Sequence[bool], button: Button, hold_seconds: float = 0
    ) -> None:
        """Initialize the command. A hold is never shorter than a normal press."""
        frames = max(_FRAMES_PER_PRESS, round(hold_seconds * 1_000_000 / _FRAME_US))
        super().__init__(
            frequency=FREQUENCY,
            modulation=MODULATION,
            repeat_count=frames - 1,  # repeats after the first frame
        )
        self.code = build_code(switches, button)

    @override
    def get_raw_timings(self) -> list[int]:
        """Return one frame in microseconds: positive = on, negative = off."""
        timings = [_SHORT_US]
        for position in range(23, -1, -1):
            if self.code >> position & 1:
                timings += [-_SHORT_US, _LONG_US]
            else:
                timings += [-_LONG_US, _SHORT_US]
        return [*timings, -_GAP_US]

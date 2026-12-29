"""The radio signal of TX028C-S style ceiling fan remotes.

Nothing in this file depends on Home Assistant. A button press is one 24-bit code:

    FC6     5             74
    fixed   DIP switches  button

It is sent on/off keyed at 304 MHz, most significant bit first, 7 times in a row.
"""

from collections.abc import Sequence
from enum import IntEnum
from typing import override

from rf_protocols import ModulationType, RadioFrequencyCommand

FREQUENCY = 304_000_000
MODULATION = ModulationType.OOK

_PREFIX = 0xFC6
_SHORT_US = 400
_LONG_US = 800
_GAP_US = 13_900
_FRAMES_PER_PRESS = 7
_FRAME_US = _SHORT_US + 24 * (_SHORT_US + _LONG_US) + _GAP_US


class Button(IntEnum):
    """The last byte of the code."""

    LIGHT_COLOR = 0x6D  # next color
    LIGHT_BRIGHTNESS = 0x6E  # changes for as long as it is held
    LIGHT_OFF = 0x71
    LIGHT_ON = 0x72
    FAN_HIGH = 0x74
    FAN_MEDIUM = 0x75
    FAN_LOW = 0x76
    FAN_OFF = 0x77
    POWER_OFF = 0x7D
    POWER_ON = 0x7E  # not confirmed on our own fans yet


def switches_to_digit(switches: Sequence[bool]) -> int:
    """Return the remote's own part of the code, 0 to 15 (True = up)."""
    if len(switches) != 4:
        raise ValueError("expected 4 DIP switches")
    digit = 0
    for is_up in switches:
        digit = digit << 1 | (not is_up)  # up is sent as 0, down as 1
    return digit


def digit_to_switches(digit: int) -> list[bool]:
    """Return DIP switches 1 to 4 (True = up) for the remote's part of the code."""
    return [not digit >> position & 1 for position in (3, 2, 1, 0)]


def describe_remote(digit: int) -> str:
    """Return for example: up, down, up, down = 5 (FC65)."""
    switches = ", ".join("up" if up else "down" for up in digit_to_switches(digit))
    return f"{switches} = {digit:X} ({_PREFIX:X}{digit:X})"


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
                timings += [-_LONG_US, _SHORT_US]
            else:
                timings += [-_SHORT_US, _LONG_US]
        return [*timings, -_GAP_US]

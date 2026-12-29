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


class Button(IntEnum):
    """The last byte of the code."""

    LIGHT_OFF = 0x71
    LIGHT_ON = 0x72
    FAN_HIGH = 0x74
    FAN_MEDIUM = 0x75
    FAN_LOW = 0x76
    FAN_OFF = 0x77


def build_code(switches: Sequence[bool], button: Button) -> int:
    """Return the 24-bit code for DIP switches 1 to 4 (True = up) and a button."""
    if len(switches) != 4:
        raise ValueError("expected 4 DIP switches")
    digit = 0
    for is_up in switches:
        digit = digit << 1 | (not is_up)  # up is sent as 0, down as 1
    return _PREFIX << 12 | digit << 8 | button


class FanCommand(RadioFrequencyCommand):
    """One button press."""

    def __init__(self, switches: Sequence[bool], button: Button) -> None:
        """Initialize the command."""
        super().__init__(
            frequency=FREQUENCY,
            modulation=MODULATION,
            repeat_count=_FRAMES_PER_PRESS - 1,  # repeats after the first frame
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

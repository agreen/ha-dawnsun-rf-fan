"""Hampton Bay ceiling fan remotes with the prefix 0x000.

Only the TR220A (FCC ID KUJCE10318) is included. Its codes were received from one
remote, but not yet sent to a fan. rtl_433's decoder for the Hampton Bay Ashby Park fan
has the same frame, timing, and fan, light and power codes.

Remotes of another maker appear to use this button table too: the signal plots in the
FCC filings for A25-TX028 (model TX028-N), A25-TX029 and A25-TX031 each fit one of its
codes. None of them has been received or tried.
"""

from enum import IntEnum

from .hampton_bay_fan import HamptonBayFanCommand, HamptonBayFanModel

TR220A = HamptonBayFanModel(
    frequency=304_250_000,
    prefix=0x000,
    start_us=380,
    short_us=380,
    long_us=766,
    # The remote's own gap depends on the button: 12.3 to 13.4 ms
    frame_gap_us=12_650,
    frame_count=7,
)


class HamptonBayPrefix000Button(IntEnum):
    """Button codes, as received from a TR220A.

    Values are the button byte of the frame. The TR220A also has an O/D switch, which
    changes the light code and sends a code of its own when it is moved.
    """

    # The Power button sends either one. What each of them does is not known.
    POWER_64 = 0x64
    POWER_65 = 0x65
    OD_SWITCH_TO_O = 0x68
    OD_SWITCH_TO_D = 0x69
    # The remote has one light code for each position of the O/D switch
    LIGHT_D = 0xE4
    LIGHT_O = 0xE5
    FAN_LOW = 0xFC
    FAN_MEDIUM = 0xFD
    FAN_HIGH = 0xFE
    FAN_OFF = 0xFF

    def to_command(
        self,
        *,
        remote_id: int,
        model: HamptonBayFanModel = TR220A,
        frame_count: int | None = None,
    ) -> HamptonBayFanCommand:
        """Build a command for this button and remote."""
        return HamptonBayFanCommand(
            model=model,
            remote_id=remote_id,
            button=self.value,
            frame_count=frame_count,
        )

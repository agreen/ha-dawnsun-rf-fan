"""Hampton Bay ceiling fan remotes with the prefix 0xFFF.

Only the TR220A (FCC ID KUJCE10318) is included. Its codes were received from one
remote, but not yet sent to a fan. rtl_433's decoder for the Hampton Bay Ashby Park fan
has the same frame, timing, and fan, light and power codes.

A TR223A (KUJCE10321) was received too and sends the same codes, plus some that are not
in this table. Owners of a TX028-RS and an HD3 (2AAZPHD3) have published the same codes.
The TX028-N, TX029 and TX031 appear to match: the signal plot in each FCC filing fits
one of the codes.
"""

from enum import IntEnum

from .hampton_bay_fan import HamptonBayFanCommand, HamptonBayFanModel

TR220A = HamptonBayFanModel(
    frequency=304_250_000,
    prefix=0xFFF,
    start_us=380,
    short_us=380,
    long_us=766,
    # The remote's own gap depends on the button: 12.3 to 13.4 ms
    frame_gap_us=12_650,
    frame_count=7,
)


class HamptonBayPrefixFFFButton(IntEnum):
    """Button codes, as received from a TR220A.

    Values are the button byte of the frame. The TR220A also has an O/D switch, which
    changes the light code and sends a code of its own when it is moved.
    """

    # The Power button sends either one. Which is on and which is off comes from owners
    # of a TX028-RS and an HD3, and has not been tested with a TR220A.
    POWER_OFF = 0x9B
    POWER_ON = 0x9A
    OD_SWITCH_TO_O = 0x97
    OD_SWITCH_TO_D = 0x96
    # The remote has one light code for each position of the O/D switch
    LIGHT_D = 0x1B
    LIGHT_O = 0x1A
    FAN_LOW = 0x03
    FAN_MEDIUM = 0x02
    FAN_HIGH = 0x01
    FAN_OFF = 0x00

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

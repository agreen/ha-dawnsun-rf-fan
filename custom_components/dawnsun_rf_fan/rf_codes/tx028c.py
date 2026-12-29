"""Hampton Bay TX028C-S ceiling fan remote (FCC ID A25-TX028).

Owners of a TX028C-S and a TX028C-2 have published the same codes. Other remotes of the
TX028 family, such as the TX028-RS, use the codes in prefix_fff instead.
"""

from enum import IntEnum

from .hampton_bay_fan import HamptonBayFanCommand, HamptonBayFanModel

TX028C = HamptonBayFanModel(
    frequency=304_000_000,
    prefix=0x039,
    start_us=400,
    zero_us=400,
    one_us=800,
    frame_gap_us=13_900,
    frame_count=7,
)


class HamptonBayTX028CButton(IntEnum):
    """Buttons of the Hampton Bay TX028C-S remote.

    Values are the button byte of the frame. On this remote, up is on. So switches
    up, down, up, down are remote ID 0b1010.
    """

    # The fan motor and the light together
    POWER_ON = 0x81
    POWER_OFF = 0x82
    FAN_OFF = 0x88
    FAN_LOW = 0x89
    FAN_MEDIUM = 0x8A
    FAN_HIGH = 0x8B
    LIGHT_ON = 0x8D
    LIGHT_OFF = 0x8E
    # Changes for as long as the button is held
    LIGHT_BRIGHTNESS = 0x91
    # Moves to the next color temperature
    LIGHT_COLOR = 0x92

    def to_command(
        self, *, remote_id: int, frame_count: int | None = None
    ) -> HamptonBayFanCommand:
        """Build a command for this button and remote."""
        return HamptonBayFanCommand(
            model=TX028C,
            remote_id=remote_id,
            button=self.value,
            frame_count=frame_count,
        )

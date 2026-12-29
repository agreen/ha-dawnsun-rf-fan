"""Encoder for Hampton Bay ceiling fan RF remotes with four DIP switches.

OOK. A press is the same frame sent several times. A frame is a start mark and then
24 bits, most significant first: a 12-bit prefix that is the same for every remote of
a model, 4 bits for the DIP switches and 8 bits for the button. Each bit is a space
followed by a mark: a long space and a short mark, or a short space and a long mark.

Nothing in the signal says which of the two is a one. Each model states it, so that its
codes read naturally. A DIP switch that is on always sends the long mark.

The models differ in frequency, timing, prefix and button codes. Those are kept with
the button codes of each model.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from rf_protocols import ModulationType, RadioFrequencyCommand


@dataclass(frozen=True, slots=True, kw_only=True)
class HamptonBayFanModel:
    """What is the same for every remote of one model."""

    frequency: int
    prefix: int
    start_us: int
    # The mark of a zero and of a one. The space before it has the other length.
    zero_us: int
    one_us: int
    frame_gap_us: int
    frame_count: int


class HamptonBayFanCommand(RadioFrequencyCommand):
    """Encode one press of a button of a Hampton Bay ceiling fan remote."""

    model: HamptonBayFanModel
    remote_id: int
    button: int

    def __init__(
        self,
        *,
        model: HamptonBayFanModel,
        remote_id: int,
        button: int,
        frame_count: int | None = None,
    ) -> None:
        """Initialize the command with a 4-bit remote ID and an 8-bit button code.

        The remote ID is the DIP switches as a person reads them: on is 1, and switch 1
        is the highest bit. The remote repeats the frame for as long as a button is
        held, so a higher frame count is a longer press. The default is a short press.
        """
        if frame_count is None:
            frame_count = model.frame_count
        if not 0 <= remote_id <= 0xF:
            raise ValueError("remote_id must be in range 0..15 (4-bit)")
        if not 0 <= button <= 0xFF:
            raise ValueError("button must be in range 0..255 (8-bit)")
        if frame_count < 1:
            raise ValueError("frame_count must be at least 1")

        super().__init__(
            frequency=model.frequency,
            modulation=ModulationType.OOK,
            # The first frame is not a repeat
            repeat_count=frame_count - 1,
        )
        self.model = model
        self.remote_id = remote_id
        self.button = button

    @property
    def code(self) -> int:
        """The 24 bits of the frame, as this model writes them."""
        # A switch that is on sends the long mark, which is a zero for some models
        long_is_one = self.model.one_us > self.model.zero_us
        switch_bits = self.remote_id if long_is_one else self.remote_id ^ 0xF
        return self.model.prefix << 12 | switch_bits << 8 | self.button

    @override
    def get_raw_timings(self) -> list[int]:
        """Compute one frame, ending with the space before the next frame."""
        zero_us = self.model.zero_us
        one_us = self.model.one_us

        timings: list[int] = [self.model.start_us]
        for shift in reversed(range(24)):
            if self.code >> shift & 1:
                timings += [-zero_us, one_us]
            else:
                timings += [-one_us, zero_us]
        timings.append(-self.model.frame_gap_us)
        return timings

"""The remotes this integration can stand in for, and what each of them can do.

Nothing in this file depends on Home Assistant. The signal itself is in rf_codes.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from rf_protocols import ModulationType

from .rf_codes.hampton_bay_fan import HamptonBayFanCommand, HamptonBayFanModel
from .rf_codes.prefix_000 import TR220A, HamptonBayPrefix000Button
from .rf_codes.tx028c import TX028C, HamptonBayTX028CButton

MODULATION = ModulationType.OOK

type Button = HamptonBayTX028CButton | HamptonBayPrefix000Button


@dataclass(frozen=True, kw_only=True)
class RemoteModel:
    """One remote. What is left empty gets no entity."""

    name: str
    manufacturer: str
    signal: HamptonBayFanModel
    switch_words: tuple[str, str]  # for a switch that sends 1, and one that sends 0
    test: tuple[Button, Button]  # sent during setup, the light ends as it should be

    fan_off: Button
    speeds: tuple[Button, ...]  # slowest first
    light: tuple[Button, Button] | None = None  # on, off
    power: tuple[Button, Button] | None = None  # on, off
    brightness: Button | None = None  # changes for as long as it is held
    # Codes that only get a button: translation key and code
    buttons: Mapping[str, Button] = field(default_factory=dict)


_TX028C = HamptonBayTX028CButton
_PREFIX_000 = HamptonBayPrefix000Button

DEFAULT_MODEL = "tx028c_s"
MODELS = {
    DEFAULT_MODEL: RemoteModel(
        name="TX028C-S",
        manufacturer="DawnSun",
        signal=TX028C,
        switch_words=("up", "down"),
        test=(_TX028C.LIGHT_OFF, _TX028C.LIGHT_ON),
        fan_off=_TX028C.FAN_OFF,
        speeds=(_TX028C.FAN_LOW, _TX028C.FAN_MEDIUM, _TX028C.FAN_HIGH),
        light=(_TX028C.LIGHT_ON, _TX028C.LIGHT_OFF),
        power=(_TX028C.POWER_ON, _TX028C.POWER_OFF),
        brightness=_TX028C.LIGHT_BRIGHTNESS,
        buttons={"change_color": _TX028C.LIGHT_COLOR},
    ),
    "tr220a": RemoteModel(
        name="TR220A",
        manufacturer="Chungear",
        signal=TR220A,
        switch_words=("on", "off"),
        test=(_PREFIX_000.LIGHT_D, _PREFIX_000.LIGHT_D),
        fan_off=_PREFIX_000.FAN_OFF,
        speeds=(_PREFIX_000.FAN_LOW, _PREFIX_000.FAN_MEDIUM, _PREFIX_000.FAN_HIGH),
        buttons={
            # One code for on and off, so the light's state can't be known
            "toggle_light": _PREFIX_000.LIGHT_D,
            # Owners of an HD3 and a TX028-RS, which use the same codes, report that 65 is
            # on and 64 is off. Once that is confirmed on a TR220A's fan, replace these two
            # with power=(_PREFIX_000.POWER_65, _PREFIX_000.POWER_64) above.
            "power_64": _PREFIX_000.POWER_64,
            "power_65": _PREFIX_000.POWER_65,
        },
    ),
}


def switches_to_digit(switches: Sequence[bool]) -> int:
    """Return the remote's own part of the code, 0 to 15 (True = up or on)."""
    if len(switches) != 4:
        raise ValueError("expected 4 DIP switches")
    digit = 0
    for is_on in switches:
        digit = digit << 1 | is_on
    return digit


def digit_to_switches(digit: int) -> list[bool]:
    """Return DIP switches 1 to 4 (True = up or on) for the remote's part of the code."""
    return [bool(digit >> position & 1) for position in (3, 2, 1, 0)]


def describe_remote(model: RemoteModel, digit: int) -> str:
    """Return for example: up, down, up, down = A (039A)."""
    on, off = model.switch_words
    switches = ", ".join(on if is_on else off for is_on in digit_to_switches(digit))
    return f"{switches} = {digit:X} ({model.signal.prefix:03X}{digit:X})"


def build_command(
    button: Button, switches: Sequence[bool], hold_seconds: float = 0
) -> HamptonBayFanCommand:
    """Return a button press, or a longer hold. A hold is never shorter than a press."""
    remote_id = switches_to_digit(switches)
    press = button.to_command(remote_id=remote_id)
    frame_us = sum(abs(timing) for timing in press.get_raw_timings())
    frames = round(hold_seconds * 1_000_000 / frame_us)
    if frames <= press.repeat_count + 1:
        return press
    return button.to_command(remote_id=remote_id, frame_count=frames)

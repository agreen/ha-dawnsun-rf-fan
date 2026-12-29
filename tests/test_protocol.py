"""Codes and timings, compared with what was received from real remotes."""

from itertools import product

import pytest

from custom_components.dawnsun_rf_fan.models import (
    MODELS,
    build_command,
    describe_remote,
    digit_to_switches,
    switches_to_digit,
)
from custom_components.dawnsun_rf_fan.rf_codes.prefix_fff import (
    HamptonBayPrefixFFFButton,
)
from custom_components.dawnsun_rf_fan.rf_codes.tx028c import (
    HamptonBayTX028CButton as Button,
)

UP, DOWN = True, False


@pytest.mark.parametrize(
    ("switches", "button", "code"),
    [
        # Received from a TX028C-S set to up, down, up, down
        ((UP, DOWN, UP, DOWN), Button.FAN_HIGH, 0x039A8B),
        ((UP, DOWN, UP, DOWN), Button.FAN_MEDIUM, 0x039A8A),
        ((UP, DOWN, UP, DOWN), Button.FAN_LOW, 0x039A89),
        ((UP, DOWN, UP, DOWN), Button.FAN_OFF, 0x039A88),
        ((UP, DOWN, UP, DOWN), Button.LIGHT_ON, 0x039A8D),
        ((UP, DOWN, UP, DOWN), Button.LIGHT_OFF, 0x039A8E),
        # The same remote with other switch settings
        ((UP, DOWN, UP, UP), Button.FAN_MEDIUM, 0x039B8A),
        ((UP, UP, UP, UP), Button.FAN_LOW, 0x039F89),
        ((DOWN, DOWN, DOWN, DOWN), Button.FAN_MEDIUM, 0x03908A),
        # A second TX028C-S
        ((DOWN, UP, UP, UP), Button.LIGHT_ON, 0x03978D),
    ],
)
def test_code(switches, button, code) -> None:
    bits = []
    for bit in f"{code:024b}":
        bits += [-400, 800] if bit == "1" else [-800, 400]
    timings = build_command(button, switches).get_raw_timings()
    assert timings == [400, *bits, -13_900]


def test_tr220a_signal() -> None:
    """Speed 1, received from a TR220A set to off, on, on, off. A short pulse is 1."""
    command = build_command(HamptonBayPrefixFFFButton.FAN_LOW, digit_to_switches(6))
    assert command.frequency == 304_250_000
    bits = []
    for bit in f"{0xFFF903:024b}":
        bits += [-766, 380] if bit == "1" else [-380, 766]
    assert command.get_raw_timings() == [380, *bits, -12_650]


def test_switches_and_digit_match_both_ways() -> None:
    assert switches_to_digit((UP, DOWN, UP, DOWN)) == 0xA
    assert digit_to_switches(7) == [DOWN, UP, UP, UP]
    for digit in range(16):
        assert switches_to_digit(digit_to_switches(digit)) == digit


def test_describe_remote() -> None:
    assert (
        describe_remote(MODELS["tx028c_s"], 0xA) == "up, down, up, down = 1010 (039A)"
    )
    assert (
        describe_remote(MODELS["tx028c_s"], 0x0)
        == "down, down, down, down = 0000 (0390)"
    )
    assert describe_remote(MODELS["tr220a"], 0x6) == "off, on, on, off = 0110 (FFF9)"


def test_wrong_number_of_switches() -> None:
    with pytest.raises(ValueError, match="4 DIP"):
        build_command(Button.LIGHT_ON, (UP, DOWN))


# The button bytes up to version 0.4.0, when a short pulse counted as 1
OLD_BUTTONS = {
    Button.LIGHT_COLOR: 0x6D,
    Button.LIGHT_BRIGHTNESS: 0x6E,
    Button.LIGHT_OFF: 0x71,
    Button.LIGHT_ON: 0x72,
    Button.FAN_HIGH: 0x74,
    Button.FAN_MEDIUM: 0x75,
    Button.FAN_LOW: 0x76,
    Button.FAN_OFF: 0x77,
    Button.POWER_OFF: 0x7D,
    Button.POWER_ON: 0x7E,
}


@pytest.mark.parametrize("button", Button)
@pytest.mark.parametrize("switches", list(product((UP, DOWN), repeat=4)))
def test_same_signal_as_with_the_old_codes(switches, button) -> None:
    """Only the way codes are written changed, not what is sent."""
    old_digit = int("".join("0" if up else "1" for up in switches), 2)
    old_code = 0xFC6 << 12 | old_digit << 8 | OLD_BUTTONS[button]
    old_timings = [400]
    for bit in f"{old_code:024b}":
        old_timings += [-800, 400] if bit == "1" else [-400, 800]
    command = build_command(button, switches)
    assert command.get_raw_timings() == [*old_timings, -13_900]
    assert command.repeat_count == 6


def test_signal() -> None:
    """Fan high, as measured from the remote and rounded."""
    command = build_command(Button.FAN_HIGH, (UP, DOWN, UP, DOWN))
    assert command.frequency == 304_000_000
    assert command.repeat_count == 6
    # fmt: off
    assert command.get_raw_timings() == [
        400, -800, 400, -800, 400, -800, 400, -800, 400, -800, 400, -800, 400, -400,
        800, -400, 800, -400, 800, -800, 400, -800, 400, -400, 800, -400, 800, -800,
        400, -400, 800, -800, 400, -400, 800, -800, 400, -800, 400, -800, 400, -400,
        800, -800, 400, -400, 800, -400, 800, -13900,
    ]
    # fmt: on

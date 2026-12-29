"""Codes and timings, compared with what was received from real remotes."""

import pytest

from custom_components.dawnsun_rf_fan.protocol import (
    Button,
    FanCommand,
    build_code,
    describe_remote,
    digit_to_switches,
    switches_to_digit,
)

UP, DOWN = True, False


@pytest.mark.parametrize(
    ("switches", "button", "code"),
    [
        # Received from a TX028C-S set to up, down, up, down
        ((UP, DOWN, UP, DOWN), Button.FAN_HIGH, 0xFC6574),
        ((UP, DOWN, UP, DOWN), Button.FAN_MEDIUM, 0xFC6575),
        ((UP, DOWN, UP, DOWN), Button.FAN_LOW, 0xFC6576),
        ((UP, DOWN, UP, DOWN), Button.FAN_OFF, 0xFC6577),
        ((UP, DOWN, UP, DOWN), Button.LIGHT_ON, 0xFC6572),
        ((UP, DOWN, UP, DOWN), Button.LIGHT_OFF, 0xFC6571),
        # The same remote with other switch settings
        ((UP, DOWN, UP, UP), Button.FAN_MEDIUM, 0xFC6475),
        ((UP, UP, UP, UP), Button.FAN_LOW, 0xFC6076),
        ((DOWN, DOWN, DOWN, DOWN), Button.FAN_MEDIUM, 0xFC6F75),
        # A second TX028C-S
        ((DOWN, UP, UP, UP), Button.LIGHT_ON, 0xFC6872),
    ],
)
def test_code(switches, button, code) -> None:
    assert build_code(switches, button) == code


def test_switches_and_digit_match_both_ways() -> None:
    assert switches_to_digit((UP, DOWN, UP, DOWN)) == 5
    assert digit_to_switches(8) == [DOWN, UP, UP, UP]
    for digit in range(16):
        assert switches_to_digit(digit_to_switches(digit)) == digit


def test_describe_remote() -> None:
    assert describe_remote(0x5) == "up, down, up, down = 5 (FC65)"
    assert describe_remote(0xF) == "down, down, down, down = F (FC6F)"


def test_wrong_number_of_switches() -> None:
    with pytest.raises(ValueError, match="4 DIP"):
        build_code((UP, DOWN), Button.LIGHT_ON)


def test_signal() -> None:
    """Fan high, as measured from the remote and rounded."""
    command = FanCommand((UP, DOWN, UP, DOWN), Button.FAN_HIGH)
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

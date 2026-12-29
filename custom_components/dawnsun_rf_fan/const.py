"""Constants for the DawnSun RF Ceiling Fan integration."""

from typing import Final

DOMAIN: Final = "dawnsun_rf_fan"
NAME: Final = "DawnSun RF Ceiling Fan"

CONF_TRANSMITTER: Final = "transmitter"
# One boolean per DIP switch, True = up (on), in the order printed on the remote.
CONF_SWITCHES: Final = ("switch_1", "switch_2", "switch_3", "switch_4")

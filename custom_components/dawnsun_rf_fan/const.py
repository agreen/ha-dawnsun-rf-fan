"""Constants for the RF Ceiling Fan integration."""

from typing import Final

# The first name of this integration. Changing it would disconnect fans already set up.
DOMAIN: Final = "dawnsun_rf_fan"
NAME: Final = "RF Ceiling Fan"

CONF_MODEL: Final = "model"  # a key of MODELS
CONF_TRANSMITTER: Final = "transmitter"
# One boolean per DIP switch, True = on (up), in the order printed on the remote.
CONF_SWITCHES: Final = ("switch_1", "switch_2", "switch_3", "switch_4")

# An ESPHome transmitter can be busy for the whole send, and an ESP32 restarts itself after
# 5 seconds without a sign of life. So one hold stays below that.
MIN_HOLD_SECONDS = 0.3
MAX_HOLD_SECONDS = 4.0
DEFAULT_HOLD_SECONDS = 1.0

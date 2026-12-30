"""Run the tests on a newer Home Assistant than the test plugin was made for."""

import sys

import pytest
from homeassistant.components import logger

# The plugin imports this, but it is gone from Home Assistant 2026.12
if not hasattr(logger, "_clear_logger_overwrites"):
    logger._clear_logger_overwrites = lambda hass: None

sys.exit(pytest.main(sys.argv[1:]))

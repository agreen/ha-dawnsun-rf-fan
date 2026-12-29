"""Config flow: pick the remote, its switches or code and a transmitter, test the light."""

import asyncio
from typing import Any, override

import probatio
from homeassistant.components.radio_frequency import (
    async_get_transmitters,
    async_send_command,
)
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
)
from homeassistant.const import CONF_NAME
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import selector

from .const import CONF_MODEL, CONF_SWITCHES, CONF_TRANSMITTER, DOMAIN, NAME
from .models import (
    DEFAULT_MODEL,
    MODELS,
    MODULATION,
    RemoteModel,
    build_command,
    describe_remote,
    digit_to_switches,
    switches_to_digit,
)

_TEST_PAUSE = 1.5

# Form field only. The entry stores the four switches.
_CONF_REMOTE = "remote"
_MODEL_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=list(MODELS),
        translation_key="model",
        mode=selector.SelectSelectorMode.LIST,
    )
)


def _remote_selector(model: RemoteModel) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                selector.SelectOptionDict(
                    value=f"{digit:X}", label=describe_remote(model, digit)
                )
                for digit in range(16)
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


class DawnSunConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1
    MINOR_VERSION = 2

    def __init__(self) -> None:
        """Initialize the flow."""
        self._name = NAME
        self._model_key = DEFAULT_MODEL
        self._data: dict[str, Any] = {}

    @property
    def _digit(self) -> int:
        return switches_to_digit([self._data[key] for key in CONF_SWITCHES])

    @property
    def _model(self) -> RemoteModel:
        return MODELS[self._model_key]

    @property
    def _description(self) -> str:
        return f"{self._model.name}: {describe_remote(self._model, self._digit)}"

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add a fan: first its name and remote."""
        if user_input is not None:
            self._name = user_input[CONF_NAME]
            if user_input[CONF_MODEL] != self._model_key:
                self._model_key = user_input[CONF_MODEL]
                self._data = {}  # the same switches could mean something else
            return await self.async_step_remote()
        schema = {
            probatio.Required(CONF_NAME, default=self._name): str,
            probatio.Required(CONF_MODEL, default=self._model_key): _MODEL_SELECTOR,
        }
        return self.async_show_form(step_id="user", data_schema=probatio.Schema(schema))

    async def async_step_remote(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the transmitter and DIP switches."""
        return await self._async_form("remote", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the transmitter or DIP switches of a fan."""
        if not self._data:
            self._data = dict(self._get_reconfigure_entry().data)
            self._model_key = self._data[CONF_MODEL]
        return await self._async_form("reconfigure", user_input)

    async def _async_form(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        try:
            transmitters = async_get_transmitters(
                self.hass, self._model.signal.frequency, MODULATION
            )
        except HomeAssistantError:
            return self.async_abort(reason="no_transmitters")
        if not transmitters:
            return self.async_abort(
                reason="no_compatible_transmitters",
                description_placeholders={
                    "frequency": f"{self._model.signal.frequency / 1_000_000:g}"
                },
            )

        if user_input is not None:
            switches = digit_to_switches(int(user_input[_CONF_REMOTE], 16))
            self._data = {
                CONF_MODEL: self._model_key,
                CONF_TRANSMITTER: user_input[CONF_TRANSMITTER],
                **dict(zip(CONF_SWITCHES, switches, strict=True)),
            }
            same_fan = self._async_current_entries()
            if self.source == SOURCE_RECONFIGURE:
                same_fan.remove(self._get_reconfigure_entry())
            if any(entry.data == self._data for entry in same_fan):
                return self.async_abort(reason="already_configured")
            return await self.async_step_ready()

        schema: dict[Any, Any] = {}
        schema[
            probatio.Required(
                CONF_TRANSMITTER,
                default=self._data.get(CONF_TRANSMITTER, transmitters[0]),
            )
        ] = selector.EntitySelector(
            selector.EntitySelectorConfig(include_entities=transmitters)
        )
        # No default for a new fan, so a wrong setting is never picked by accident.
        remote = f"{self._digit:X}" if self._data else probatio.UNDEFINED
        schema[probatio.Required(_CONF_REMOTE, default=remote)] = _remote_selector(
            self._model
        )
        return self.async_show_form(
            step_id=step_id,
            data_schema=probatio.Schema(schema),
            description_placeholders={
                "model": self._model.name,
                "example": describe_remote(self._model, 0b1010),
                "frequency": f"{self._model.signal.frequency / 1_000_000:g}",
            },
        )

    async def async_step_ready(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer the test. Nothing is sent until the user asks for it."""
        return self.async_show_menu(
            step_id="ready",
            menu_options=["test", "finish"],
            description_placeholders={"remote": self._description},
        )

    async def async_step_test(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Turn the light off and on, or switch it twice."""
        switches = [self._data[key] for key in CONF_SWITCHES]
        transmitter = self._data[CONF_TRANSMITTER]
        try:
            first, second = self._model.test
            await async_send_command(
                self.hass, transmitter, build_command(first, switches)
            )
            await asyncio.sleep(_TEST_PAUSE)
            await async_send_command(
                self.hass, transmitter, build_command(second, switches)
            )
        except HomeAssistantError:
            return await self.async_step_test_failed()
        return await self.async_step_tested()

    async def async_step_tested(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask whether the light reacted."""
        return self.async_show_menu(
            step_id="tested",
            menu_options=["finish", "test", "change"],
            description_placeholders={"remote": self._description},
        )

    async def async_step_test_failed(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say that the transmitter could not send."""
        return self.async_show_menu(
            step_id="test_failed", menu_options=["test", "change"]
        )

    async def async_step_change(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Go back to the form, keeping what was entered."""
        if self.source == SOURCE_RECONFIGURE:
            return await self.async_step_reconfigure()
        return await self.async_step_user()

    async def async_step_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Save the fan."""
        if self.source == SOURCE_RECONFIGURE:
            return self.async_update_reload_and_abort(
                self._get_reconfigure_entry(), data=self._data
            )
        return self.async_create_entry(title=self._name, data=self._data)

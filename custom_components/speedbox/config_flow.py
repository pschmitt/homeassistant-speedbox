"""Config flow for Speedbox."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .client import SpeedboxAuthError, SpeedboxClient, SpeedboxError
from .const import CONF_HOST_DEFAULT, DOMAIN

_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST, default=CONF_HOST_DEFAULT): TextSelector(),
        vol.Required(CONF_PASSWORD): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
    }
)


class SpeedboxConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Speedbox."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial setup step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            client = SpeedboxClient(
                async_get_clientsession(self.hass), host, user_input[CONF_PASSWORD]
            )
            try:
                await client.login()
            except SpeedboxAuthError:
                errors["base"] = "invalid_auth"
            except SpeedboxError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=host,
                    data={CONF_HOST: host, CONF_PASSWORD: user_input[CONF_PASSWORD]},
                )

        return self.async_show_form(
            step_id="user", data_schema=_DATA_SCHEMA, errors=errors
        )

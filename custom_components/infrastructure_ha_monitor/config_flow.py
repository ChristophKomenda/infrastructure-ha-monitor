"""Config flow for Infrastructure HA Monitor."""

import re

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_MAX_AGE,
    CONF_NODE_ID,
    DEFAULT_MAX_AGE,
    DOMAIN,
    MAX_MAX_AGE,
    MIN_MAX_AGE,
)


class InfrastructureConfigFlow(
    config_entries.ConfigFlow,
    domain=DOMAIN,
):
    """Configure an existing monitoring agent."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Handle configuration through the UI."""

        errors = {}

        if user_input is not None:
            node_id = user_input[CONF_NODE_ID].strip()

            if not re.fullmatch(
                r"[A-Za-z0-9_-]{1,128}", node_id
            ):
                errors[CONF_NODE_ID] = "invalid_node_id"

            if not errors:
                await self.async_set_unique_id(node_id)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=f"Infrastructure — {node_id}",
                    data={
                        CONF_NODE_ID: node_id,
                        CONF_MAX_AGE: user_input[
                            CONF_MAX_AGE
                        ],
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(
                    CONF_NODE_ID,
                    default=(user_input or {}).get(
                        CONF_NODE_ID, ""
                    ),
                ): cv.string,
                vol.Required(
                    CONF_MAX_AGE,
                    default=(user_input or {}).get(
                        CONF_MAX_AGE, DEFAULT_MAX_AGE
                    ),
                ): vol.All(
                    vol.Coerce(int),
                    vol.Range(
                        min=MIN_MAX_AGE,
                        max=MAX_MAX_AGE,
                    ),
                ),
            }),
            errors=errors,
        )

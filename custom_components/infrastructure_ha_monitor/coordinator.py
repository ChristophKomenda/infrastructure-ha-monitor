"""Monitor the existing MQTT snapshot entity."""

import logging
import time
from datetime import timedelta

from homeassistant.const import (
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
)

from .const import (
    CONF_MAX_AGE,
    CONF_NODE_ID,
    DEFAULT_MAX_AGE,
    DOMAIN,
    UPDATE_INTERVAL,
)
from .snapshot import evaluate_snapshot

_LOGGER = logging.getLogger(__name__)


class InfrastructureCoordinator(DataUpdateCoordinator):
    """Observe agent freshness without duplicating MQTT data."""

    def __init__(self, hass, entry):
        """Initialize the coordinator."""

        self.node_id = entry.data[CONF_NODE_ID]
        self.max_age = entry.data.get(
            CONF_MAX_AGE, DEFAULT_MAX_AGE
        )

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.node_id}",
            config_entry=entry,
            update_interval=timedelta(
                seconds=UPDATE_INTERVAL
            ),
        )

    async def _async_update_data(self):
        """Read the existing MQTT snapshot."""

        registry = er.async_get(self.hass)

        entity_id = registry.async_get_entity_id(
            "sensor",
            "mqtt",
            f"infra_{self.node_id}_infrastructure_snapshot",
        )

        state = (
            self.hass.states.get(entity_id)
            if entity_id
            else None
        )

        attributes = (
            dict(state.attributes) if state else {}
        )

        available = (
            state is not None
            and state.state not in (
                STATE_UNKNOWN,
                STATE_UNAVAILABLE,
            )
        )

        healthy, reason = evaluate_snapshot(
            attributes,
            self.node_id,
            time.time(),
            self.max_age,
            available=available,
        )

        return {
            "online": healthy,
            "reason": reason,
            "snapshot_entity": entity_id,
            "max_age": self.max_age,
        }

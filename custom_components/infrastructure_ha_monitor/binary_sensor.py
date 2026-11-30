"""Agent watchdog binary sensor."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
)


async def async_setup_entry(
    hass, entry, async_add_entities
):
    """Set up the watchdog entity."""

    async_add_entities([
        AgentWatchdog(entry.runtime_data, entry)
    ])


class AgentWatchdog(
    CoordinatorEntity, BinarySensorEntity
):
    """Report whether agent snapshots are fresh."""

    _attr_device_class = (
        BinarySensorDeviceClass.CONNECTIVITY
    )

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_translation_key = "agent_watchdog"

    def __init__(self, coordinator, entry):
        """Initialize the entity."""

        super().__init__(coordinator)

        self._attr_unique_id = (
            f"{entry.entry_id}_agent_watchdog"
        )

        self._attr_name = (
            f"{coordinator.node_id} Agent watchdog"
        )

    @property
    def is_on(self):
        """Return agent connectivity."""

        return self.coordinator.data["online"]

    @property
    def extra_state_attributes(self):
        """Expose safe diagnostic metadata."""

        data = self.coordinator.data

        return {
            "reason": data["reason"],
            "snapshot_entity": data["snapshot_entity"],
            "max_age": data["max_age"],
        }

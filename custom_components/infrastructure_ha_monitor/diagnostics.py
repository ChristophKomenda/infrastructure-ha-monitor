"""Safe diagnostics for the companion integration."""


async def async_get_config_entry_diagnostics(
    hass, entry
):
    """Return selected diagnostic information."""

    coordinator = entry.runtime_data
    data = coordinator.data or {}

    return {
        "agent_online": data.get("online"),
        "reason": data.get("reason"),
        "max_age": data.get("max_age"),
        "snapshot_found": bool(
            data.get("snapshot_entity")
        ),
    }

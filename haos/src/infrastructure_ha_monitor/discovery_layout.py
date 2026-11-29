"""MQTT device grouping and sensor presentation."""

import re

LEVELS = {"basic": 0, "standard": 1, "advanced": 2}


def slug(value):
    return re.sub(
        r"[^a-z0-9]+", "_", value.lower()
    ).strip("_")


def validate_level(level):
    if level not in LEVELS:
        raise ValueError(
            "sensor_detail_level must be basic, "
            "standard or advanced"
        )
    return level


def device_group(device):
    if device.startswith("Docker "):
        return device.removeprefix("Docker ")

    if device.startswith("SSL "):
        return device.removeprefix("SSL ")

    if device.startswith("ICMP ") or device == "DNS":
        return "Network"

    if device == "Network Resilience History":
        return "Network Resilience"

    if device == "Dynamic Cloudflare Edges":
        return "Cloudflare Edge"

    if device == "Host Diagnostics":
        return "System Diagnostics"

    return device


def sensor_level(device, key, component="sensor"):
    if device == "Cloudflare Edge" and (
        key.endswith("_online")
        or key.endswith("_latency")
    ):
        return "advanced"

    if device == "Hardware Health":
        return "basic" if key in {"collection_ok", "hardware_warning"} else "advanced"

    if key.startswith(("raw_", "historical_")):
        return "advanced"

    if key in {
        "boot_id", "conntrack_count",
        "conntrack_max", "discovered_endpoints",
        "expires_at", "started_at",
    }:
        return "advanced"

    if component == "binary_sensor":
        return "basic"

    if key in {
        "status", "incident", "online",
        "health", "running", "mounted",
        "valid", "active_wan", "connections",
        "reachable",
    }:
        return "basic"

    if device == "Network Resilience History":
        return "advanced"

    return "standard"


def apply_layout(payload, node, node_name,
                 device, key, component, level):
    validate_level(level)

    group = device_group(device)
    metadata = payload["device"]

    metadata["identifiers"] = [
        f"{node}_{slug(group)}"
    ]

    metadata["name"] = (
        f"{node_name} {group}"
        if node_name else group
    )

    if group != "Infrastructure":
        metadata["via_device"] = (
            f"{node}_infrastructure"
        )

    # Keep names distinct after merging devices.
    prefixes = {
        "DNS": "DNS",
        "Host Diagnostics": "Host",
        "Network Resilience History": "History",
        "Dynamic Cloudflare Edges": "Dynamic",
    }

    prefix = prefixes.get(device)

    if device.startswith("ICMP "):
        prefix = device

    elif device.startswith("Docker "):
        prefix = "Docker"

    elif device.startswith("SSL "):
        prefix = "SSL"

    if prefix:
        payload["name"] = (
            f"{prefix} {payload['name']}"
        )

    required = sensor_level(
        device, key, component
    )

    payload["enabled_by_default"] = (
        LEVELS[required] <= LEVELS[level]
    )

    if required == "advanced" or device in {
        "System Diagnostics",
        "Host Diagnostics",
        "Hardware Health",
        "Network Resilience History",
    }:
        payload["entity_category"] = "diagnostic"

    return payload

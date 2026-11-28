"""Read-only Linux Dual WAN Failover monitoring."""

import json
import math
import time
from pathlib import Path


DEFAULT_STATE_DIR = Path(
    "/run/linux-dual-wan-failover/wan-state"
)

FIELDS = {
    "status": None,
    "active_interface": None,
    "wan_role": None,
    "primary_interface": None,
    "backup_interface": None,
    "primary_score": "%",
    "backup_score": "%",
    "primary_failures": None,
    "backup_failures": None,
    "primary_recoveries": None,
    "backup_recoveries": None,
    "metrics_age": "s",
    "last_failover_id": None,
}


def read_text(path):
    try:
        with path.open(encoding="utf-8") as file:
            value = file.read(4097)

        if len(value) > 4096:
            return None

        return value.strip() or None

    except (OSError, UnicodeError):
        return None


def number(value, maximum=None):
    if type(value) not in (int, float):
        return None

    try:
        if not math.isfinite(value) or value < 0:
            return None
    except OverflowError:
        return None

    if maximum is not None and value > maximum:
        return None

    return value


def counter(value):
    if type(value) is int and value >= 0:
        return value

    return None


def collect_network_resilience(
    state_dir=DEFAULT_STATE_DIR,
    max_age=120,
):
    """Read failover state without modifying upstream files."""

    root = Path(state_dir)

    result = dict.fromkeys(FIELDS)
    result["status"] = "unavailable"

    try:
        with (root / "connection_metrics").open(
            encoding="utf-8"
        ) as file:
            payload = file.read(65537)

        if len(payload) > 65536:
            result["status"] = "invalid"
            return result

        metrics = json.loads(payload)

    except FileNotFoundError:
        return result

    except PermissionError:
        result["status"] = "permission_denied"
        return result

    except (OSError, UnicodeError, ValueError):
        result["status"] = "invalid"
        return result

    if not isinstance(metrics, dict):
        result["status"] = "invalid"
        return result

    timestamp = number(metrics.get("timestamp"))

    if timestamp is None:
        result["status"] = "invalid"
        return result

    age = time.time() - timestamp

    if age < -5:
        result["status"] = "invalid_timestamp"
        return result

    result["metrics_age"] = round(max(0, age), 1)

    if age > max_age:
        result["status"] = "stale"
        return result

    primary = metrics.get("primary_interface")
    backup = metrics.get("backup_interface")

    if (
        not isinstance(primary, str)
        or not isinstance(backup, str)
        or not primary
        or not backup
        or primary == backup
    ):
        result["status"] = "invalid"
        return result

    active = read_text(root / "active_wan")

    if active not in (primary, backup):
        result["status"] = "unknown_wan"
        return result

    result.update({
        "status": "online",
        "active_interface": active,
        "wan_role": (
            "primary" if active == primary else "backup"
        ),
        "primary_interface": primary,
        "backup_interface": backup,
        "primary_score": number(
            metrics.get("primary_score"), 100
        ),
        "backup_score": number(
            metrics.get("backup_score"), 100
        ),
        "last_failover_id": read_text(
            root / "last_failover_id"
        ),
    })

    counters = metrics.get("counters", {})

    if not isinstance(counters, dict):
        counters = {}

    for role in ("primary", "backup"):
        values = counters.get(role, {})

        if not isinstance(values, dict):
            continue

        for key in ("failures", "recoveries"):
            result[f"{role}_{key}"] = counter(
                values.get(key)
            )

    return result

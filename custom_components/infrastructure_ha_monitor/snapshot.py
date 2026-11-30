"""Validate monitoring snapshots without Home Assistant dependencies."""

import math


def evaluate_snapshot(
    attributes,
    node_id,
    now,
    max_age,
    available=True,
):
    """Return watchdog state and reason."""

    if not available:
        return False, "snapshot_unavailable"

    if not attributes:
        return False, "snapshot_missing"

    if attributes.get("schema_version") != 1:
        return False, "unsupported_schema"

    if attributes.get("node_id") != node_id:
        return False, "node_mismatch"

    timestamp = attributes.get("timestamp")

    if (
        isinstance(timestamp, bool)
        or not isinstance(timestamp, (int, float))
        or not math.isfinite(timestamp)
    ):
        return False, "invalid_timestamp"

    age = now - timestamp

    if age < -30:
        return False, "clock_skew"

    if age > max_age:
        return False, "snapshot_stale"

    return True, "snapshot_fresh"

"""Bounded validation for infrastructure MQTT snapshots."""

import json
import math


MAX_PAYLOAD_BYTES = 1024 * 1024


def finite_number(value):
    """Reject booleans, non-numeric and non-finite values."""

    if type(value) not in (int, float):
        return None

    try:
        result = float(value)
    except (OverflowError, ValueError):
        return None

    return result if math.isfinite(result) else None


def unique_object(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")

        result[key] = value

    return result


def reject_constant(value):
    raise ValueError("Non-standard JSON constant")


def finite_float(value):
    result = float(value)

    if not math.isfinite(result):
        raise ValueError("Non-finite JSON number")

    return result


def validate_snapshot(data, node):
    """Validate the snapshot envelope and essential types."""

    if not isinstance(data, dict):
        return False

    version = data.get("schema_version")

    if type(version) is not int or version != 1:
        return False

    if data.get("node_id") != node:
        return False

    if finite_number(data.get("timestamp")) is None:
        return False

    if not isinstance(data.get("data"), dict):
        return False

    status = data.get("status", "unknown")

    if not isinstance(status, str) or len(status) > 64:
        return False

    infrastructure = data["data"].get("infrastructure", {})

    if not isinstance(infrastructure, dict):
        return False

    return True


def decode_snapshot(payload, node, now):
    """Decode a bounded and fresh MQTT snapshot."""

    if not isinstance(payload, bytes):
        return None

    if not 0 < len(payload) <= MAX_PAYLOAD_BYTES:
        return None

    try:
        data = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
            parse_float=finite_float,
        )
    except (ValueError, UnicodeError, RecursionError,
            OverflowError):
        return None

    if not validate_snapshot(data, node):
        return None

    timestamp = finite_number(data["timestamp"])
    current = finite_number(now)

    if current is None:
        return None

    if not -5 <= current - timestamp <= 35:
        return None

    return data


def is_newer(candidate, previous):
    """Do not replace an accepted observation with older data."""

    if not isinstance(candidate, dict):
        return False

    timestamp = finite_number(candidate.get("timestamp"))

    if timestamp is None:
        return False

    if previous is None:
        return True

    if not isinstance(previous, dict):
        return False

    previous_timestamp = finite_number(
        previous.get("timestamp")
    )

    return (
        previous_timestamp is not None
        and timestamp > previous_timestamp
    )

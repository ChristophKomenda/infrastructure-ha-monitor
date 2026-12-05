"""Backward-compatible correlation runtime configuration."""

import hashlib
import json
import re
from pathlib import Path

from correlation import (
    NODES as DEFAULT_NODES,
    correlate,
)
from multi_host import (
    correlate_many,
    validate_nodes,
)
from snapshot_validation import finite_number


def runtime_config(config):
    if not isinstance(config, dict):
        raise ValueError("Invalid configuration")

    mode = config.get("correlation_mode", "legacy")
    nodes = config.get("correlation_nodes", DEFAULT_NODES)

    if mode not in ("legacy", "multi_host"):
        raise ValueError("Invalid correlation mode")

    if not isinstance(nodes, (list, tuple)):
        raise ValueError("Invalid correlation_nodes")

    if mode == "legacy":
        if not (
            len(nodes) == 2
            and all(
                isinstance(node, str)
                and re.fullmatch(r"[a-zA-Z0-9_-]+", node)
                for node in nodes
            )
            and len(set(nodes)) == 2
        ):
            raise ValueError("Configure two distinct node IDs")

    else:
        if not validate_nodes(nodes):
            raise ValueError(
                "Configure two to 128 distinct node IDs"
            )

    if "correlation" in nodes:
        raise ValueError("Reserved correlation node ID")

    return mode, tuple(nodes)


def history_path(directory, mode, nodes):
    directory = Path(directory)

    if mode == "legacy":
        return directory / "infrastructure.sqlite3"

    identity = json.dumps(
        list(nodes),
        separators=(",", ":"),
        ensure_ascii=True,
    )

    digest = hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()[:24]

    return directory / f"infrastructure-multi-{digest}.sqlite3"


def evaluate(mode, snapshots, availability, nodes, now):
    if mode == "legacy":
        return correlate(
            snapshots,
            availability,
            now=now,
            nodes=nodes,
        )

    report = correlate_many(
        snapshots,
        availability,
        nodes,
        now=now,
    )

    if len(nodes) == 2:
        result = correlate(
            snapshots,
            availability,
            now=now,
            nodes=nodes,
        )

    else:
        result = {
            "status": report["status"],
            "diagnosis": report["diagnosis"],
            "detail": (
                f'{report["known_hosts"]}/'
                f'{report["configured_hosts"]} '
                "configured hosts observed"
            ),
        }

    result["multi_host"] = report

    return result


def confirmation_timestamps(result, snapshots, nodes):
    if result.get("status") == "unknown":
        return ()

    values = []

    for node in nodes:
        snapshot = snapshots.get(node)

        if not isinstance(snapshot, dict):
            return ()

        timestamp = finite_number(
            snapshot.get("timestamp")
        )

        if timestamp is None:
            return ()

        values.append(timestamp)

    return tuple(values)


def snapshot_skew(timestamps):
    if len(timestamps) < 2:
        return None

    values = [
        finite_number(value)
        for value in timestamps
    ]

    if any(value is None for value in values):
        return None

    result = finite_number(
        max(values) - min(values)
    )

    return round(result, 2) if result is not None else None

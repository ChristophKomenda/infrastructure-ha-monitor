"""Optional logical topology runtime for monitoring hosts."""

import json

from dependency_graph import (
    DependencyGraph,
    analyze_impact,
)

from multi_host import inspect_host
from snapshot_validation import finite_number


TOPIC = "infrastructure_monitor/correlation/topology/v1"

MAX_REPORT_BYTES = 1024 * 1024


def load_graph(config, configured_hosts):
    """Load an explicitly enabled logical dependency graph."""

    if not isinstance(config, dict):
        raise ValueError("Invalid configuration")

    settings = config.get("dependency_graph", {})

    if not isinstance(settings, dict):
        raise ValueError("Invalid dependency graph settings")

    enabled = settings.get("enabled", False)

    if type(enabled) is not bool:
        raise ValueError("Graph enabled must be boolean")

    if not enabled:
        return None

    graph = DependencyGraph.from_config(settings)

    bindings = settings.get("host_bindings", {})

    if not isinstance(bindings, dict):
        raise ValueError("Invalid host bindings")

    for graph_node, host in bindings.items():

        if graph_node not in graph.nodes:
            raise ValueError("Unknown bound graph node")

        if not isinstance(host, str):
            raise ValueError("Invalid bound host")

        if host not in configured_hosts:
            raise ValueError("Unconfigured bound host")

    if len(set(bindings.values())) != len(bindings):
        raise ValueError("Duplicate host bindings")

    return graph, dict(bindings)


def build_topology(runtime, snapshots, availability, now):
    """Build topology from independently inspected observations."""

    if runtime is None:
        return None

    generated_at = finite_number(now)

    if generated_at is None:
        raise ValueError("Invalid report timestamp")

    graph, bindings = runtime

    observations = {}
    timestamps = {}
    reasons = {}

    for graph_node, host in bindings.items():

        inspected = inspect_host(
            host,
            snapshots.get(host),
            availability.get(host),
            generated_at,
        )

        observations[graph_node] = {
            "status": inspected["status"],
            "fresh": inspected["fresh"],
        }

        timestamps[graph_node] = (
            inspected["observed_at"]
        )

        reasons[graph_node] = inspected["reason"]

    impact = analyze_impact(
        graph, observations
    )

    for node in impact["nodes"]:

        node_id = node["node_id"]

        node["source_id"] = bindings.get(node_id)

        node["observed_at"] = timestamps.get(node_id)

        node["fresh"] = (
            observations.get(
                node_id, {}
            ).get("fresh") is True
        )

        node["observation_reason"] = reasons.get(
            node_id, "unbound_source"
        )

    fresh_timestamps = [
        timestamp
        for node, timestamp in timestamps.items()
        if (
            timestamp is not None
            and observations[node]["fresh"]
            and observations[node]["status"]
            in ("healthy", "degraded", "critical")
        )
    ]

    return {
        "schema_version": 1,
        "provider": "infrastructure-ha-monitor",
        "source_id": "correlation",
        "generated_at": generated_at,
        "observed_at": (
            min(fresh_timestamps)
            if fresh_timestamps else None
        ),
        "topology": graph.export(),
        "impact": impact,
        "root_cause_confirmed": False,
    }


def encode_topology(report):
    """Serialize strict JSON within a bounded message size."""

    payload = json.dumps(
        report,
        allow_nan=False,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")

    if len(payload) > MAX_REPORT_BYTES:
        raise ValueError("Topology report exceeds size limit")

    return payload


def publish_topology(client, runtime, snapshots,
                     availability, now):
    """Publish non-retained topology without changing discovery."""

    if runtime is None:
        return False

    report = build_topology(
        runtime, snapshots, availability, now
    )

    payload = encode_topology(report)

    client.publish(
        TOPIC,
        payload,
        qos=1,
        retain=False,
    )

    return True

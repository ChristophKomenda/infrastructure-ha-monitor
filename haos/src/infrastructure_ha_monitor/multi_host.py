"""Conservative correlation across configured monitoring hosts."""

import re
import time

from correlation import correlate
from extended_evidence import collect_evidence
from snapshot_validation import (
    finite_number,
    validate_snapshot,
)


MAX_NODES = 128
MAX_AGE = 35
MAX_SKEW = 15


def validate_nodes(nodes):
    if not isinstance(nodes, (list, tuple)):
        return False

    if not 2 <= len(nodes) <= MAX_NODES:
        return False

    if not all(
        isinstance(node, str)
        and re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", node)
        for node in nodes
    ):
        return False

    return len(nodes) == len(set(nodes))


def inspect_host(node, snapshot, availability, now):
    """Describe observed host symptoms without inferring causes."""

    report = {
        "node_id": node,
        "fresh": False,
        "observed_at": None,
        "status": "unknown",
        "reason": "snapshot_missing",
        "symptoms": [],
        "extended_evidence": [],
    }

    if availability != "online":
        report["reason"] = "agent_unavailable"
        return report

    if not validate_snapshot(snapshot, node):
        report["reason"] = "invalid_snapshot"
        return report

    timestamp = finite_number(snapshot["timestamp"])
    report["observed_at"] = timestamp

    if not -5 <= now - timestamp <= MAX_AGE:
        report["reason"] = "stale_snapshot"
        return report

    report["fresh"] = True

    data = snapshot["data"]

    report["extended_evidence"] = collect_evidence(data)

    network = data.get("network")
    edges = data.get("cloudflare_edge")

    if not isinstance(network, dict):
        report["reason"] = "network_data_missing"
        return report

    if not all(
        type(network.get(key)) is bool
        for key in ("gateway", "google", "cloudflare")
    ):
        report["reason"] = "network_data_missing"
        return report

    if not isinstance(edges, dict):
        report["reason"] = "edge_data_missing"
        return report

    total = edges.get("total")
    reachable = edges.get("reachable")

    if not (
        type(total) is int
        and type(reachable) is int
        and 0 < total <= 100000
        and 0 <= reachable <= total
    ):
        report["reason"] = "edge_data_missing"
        return report

    symptoms = []

    if not network["gateway"]:
        symptoms.append("gateway_probe_failed")

    if not network["google"] and not network["cloudflare"]:
        symptoms.append("external_icmp_failed")

    elif not network["google"] or not network["cloudflare"]:
        symptoms.append("external_icmp_partial")

    if reachable == 0:
        symptoms.append("edge_tcp_failed")

    elif reachable < total:
        symptoms.append("edge_tcp_partial")

    infrastructure = data.get("infrastructure", {})

    reported_status = infrastructure.get(
        "raw_status", snapshot.get("status", "unknown")
    )

    if symptoms:
        status = "degraded"

    elif reported_status == "critical":
        status = "critical"

    elif reported_status == "degraded":
        status = "degraded"

    elif reported_status == "healthy":
        status = "healthy"

    else:
        status = "unknown"

    report.update({
        "status": status,
        "reason": "observed",
        "symptoms": symptoms,
    })

    return report


def correlate_many(snapshots, availability, nodes, now=None):
    """Return bounded, deterministic multi-host correlation."""

    now = finite_number(
        time.time() if now is None else now
    )

    if (
        now is None
        or not validate_nodes(nodes)
        or not isinstance(snapshots, dict)
        or not isinstance(availability, dict)
    ):
        return {
            "schema_version": 1,
            "status": "unknown",
            "diagnosis": "invalid_configuration",
            "root_cause_confirmed": False,
            "hosts": [],
            "symptom_groups": [],
            "coverage_percent": 0.0,
        }

    hosts = [
        inspect_host(
            node,
            snapshots.get(node),
            availability.get(node),
            now,
        )
        for node in nodes
    ]

    known = [
        host for host in hosts
        if host["fresh"]
        and host["status"] != "unknown"
    ]

    fresh = [
        host for host in hosts
        if host["fresh"]
    ]

    timestamps = [
        host["observed_at"]
        for host in fresh
    ]

    skew = (
        max(timestamps) - min(timestamps)
        if len(timestamps) >= 2 else None
    )

    aligned = (
        len(fresh) == len(nodes)
        and skew is not None
        and skew <= MAX_SKEW
    )

    complete = len(known) == len(nodes) and aligned

    groups = []

    # Shared symptoms require time-aligned observations.
    # Partial coverage must never imply complete system health.
    if aligned:
        symptoms = sorted({
            symptom
            for host in known
            for symptom in host["symptoms"]
        })

        for symptom in symptoms:
            affected = [
                host["node_id"]
                for host in known
                if symptom in host["symptoms"]
            ]

            if len(affected) >= 2:
                groups.append({
                    "symptom": symptom,
                    "affected_nodes": affected,
                    "affected_count": len(affected),
                    "root_cause_confirmed": False,
                })

    affected = [
        host["node_id"]
        for host in known
        if host["status"] in ("critical", "degraded")
    ]

    if not complete:
        status = "unknown"
        diagnosis = "insufficient_aligned_evidence"

    elif any(host["status"] == "critical" for host in known):
        status = "critical"
        diagnosis = "host_reported_critical_condition"

    elif groups:
        status = "degraded"
        diagnosis = "shared_observed_symptoms"

    elif affected:
        status = "degraded"
        diagnosis = "host_specific_symptoms"

    else:
        status = "healthy"
        diagnosis = "none"

    # Preserve the established two-host classification rules.
    if len(nodes) == 2:
        legacy = correlate(
            snapshots,
            availability,
            now=now,
            nodes=tuple(nodes),
        )

        status = legacy["status"]
        diagnosis = legacy["diagnosis"]

    return {
        "schema_version": 1,
        "status": status,
        "diagnosis": diagnosis,
        "observed_at": min(timestamps) if timestamps else None,
        "generated_at": now,
        "root_cause_confirmed": False,
        "configured_hosts": len(nodes),
        "fresh_hosts": len(fresh),
        "known_hosts": len(known),
        "affected_hosts": affected,
        "coverage_percent": round(
            len(known) / len(nodes) * 100, 2
        ),
        "snapshots_aligned": aligned,
        "snapshot_skew_seconds": skew,
        "hosts": hosts,
        "symptom_groups": groups,
        "limitations": [
            "Shared symptoms do not establish a shared root cause.",
            "Only configured hosts are evaluated.",
            "Coverage is current host coverage, not historical uptime.",
            "Extended measurements may be cached and are advisory only.",
        ],
    }

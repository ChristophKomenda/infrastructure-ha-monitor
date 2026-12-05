"""Structured, read-only evidence for infrastructure diagnoses."""

from snapshot_validation import (
    finite_number,
    validate_snapshot,
)


SCHEMA_VERSION = 1

RECOMMENDATIONS = {
    "none": [
        "Continue monitoring normal infrastructure behavior.",
    ],
    "possible_shared_gateway_issue": [
        "Check gateway availability from both hosts.",
        "Review shared network dependencies.",
    ],
    "possible_shared_wan_issue": [
        "Check WAN connectivity.",
        "Compare gateway, external ICMP and TCP measurements.",
    ],
    "possible_shared_edge_issue": [
        "Compare Cloudflare TCP reachability from both hosts.",
        "Check alternative external connectivity measurements.",
    ],
    "shared_icmp_probe_failure": [
        "Check whether ICMP is filtered or rate limited.",
        "Compare TCP and application-level connectivity.",
    ],
    "possible_primary_host_issue": [
        "Inspect the primary host network connection.",
        "Compare local interface and gateway measurements.",
    ],
    "possible_secondary_host_issue": [
        "Inspect the secondary host network connection.",
        "Compare local interface and gateway measurements.",
    ],
    "tunnel_specific_issue": [
        "Review tunnel process status and connection logs.",
    ],
    "tunnel_redundancy_reduced": [
        "Review tunnel connection redundancy.",
    ],
    "website_specific_issue": [
        "Check HTTP status and application service logs.",
    ],
    "possible_host_resource_issue": [
        "Review host resource pressure and hardware diagnostics.",
    ],
    "confirmation_pending": [
        "Wait for additional independent observations.",
    ],
    "agent_unavailable": [
        "Check agent connectivity and MQTT availability.",
    ],
    "stale_snapshot": [
        "Check agent publication and measurement freshness.",
    ],
    "snapshots_not_aligned": [
        "Check host clock synchronization and polling intervals.",
    ],
}


def boolean(value):
    """Preserve unknown rather than coercing invalid values."""
    return value if type(value) is bool else None


def source_evidence(node, snapshot, available, now,
                    max_age=35):
    """Return bounded evidence for one configured source."""

    online = available == "online"
    current = finite_number(now)

    valid = validate_snapshot(snapshot, node)

    timestamp = (
        finite_number(snapshot.get("timestamp"))
        if valid else None
    )

    age = (
        current - timestamp
        if current is not None and timestamp is not None
        else None
    )

    fresh = (
        age is not None
        and -5 <= age <= max_age
        and online
    )

    report = {
        "node_id": node,
        "online": online,
        "snapshot_valid": valid,
        "timestamp": timestamp,
        "age_seconds": round(age, 3) if age is not None else None,
        "fresh": fresh,
        "status": "unknown",
        "measurements": {},
    }

    if not fresh:
        return report

    status = snapshot.get("status", "unknown")

    if status in (
        "healthy", "degraded", "critical",
        "unknown", "pending"
    ):
        report["status"] = status

    data = snapshot["data"]

    network = data.get("network", {})

    if not isinstance(network, dict):
        network = {}

    edge = data.get("cloudflare_edge", {})

    if not isinstance(edge, dict):
        edge = {}

    total = edge.get("total")
    reachable = edge.get("reachable")

    valid_edges = (
        type(total) is int
        and type(reachable) is int
        and 0 < total <= 100000
        and 0 <= reachable <= total
    )

    report["measurements"] = {
        "gateway_reachable": boolean(network.get("gateway")),
        "google_icmp_reachable": boolean(network.get("google")),
        "cloudflare_icmp_reachable": boolean(
            network.get("cloudflare")
        ),
        "cloudflare_tcp_total": total if valid_edges else None,
        "cloudflare_tcp_reachable": (
            reachable if valid_edges else None
        ),
    }

    return report


def build_evidence(result, snapshots, availability,
                   nodes, now, max_age=35, max_skew=15):
    """Describe existing classifications without reclassifying."""

    sources = [
        source_evidence(
            node,
            snapshots.get(node),
            availability.get(node),
            now,
            max_age=max_age,
        )
        for node in nodes
    ]

    timestamps = [
        source["timestamp"]
        for source in sources
        if source["fresh"]
    ]

    all_fresh = bool(sources) and all(
        source["fresh"] for source in sources
    )

    skew = (
        max(timestamps) - min(timestamps)
        if len(timestamps) > 1 else None
    )

    aligned = (
        all_fresh
        and skew is not None
        and skew <= max_skew
    )

    status = result.get("status", "unknown")
    diagnosis = result.get("diagnosis", "unknown")

    raw_status = result.get("raw_status", status)
    raw_diagnosis = result.get("raw_diagnosis", diagnosis)

    if not aligned or raw_status == "unknown":
        confirmation = "unknown"
    elif diagnosis == "confirmation_pending":
        confirmation = "pending"
    elif (
        status == raw_status
        and diagnosis == raw_diagnosis
        and status in ("healthy", "degraded", "critical")
    ):
        confirmation = "confirmed_classification"
    else:
        confirmation = "transition"

    return {
        "schema_version": SCHEMA_VERSION,
        "source": "infrastructure-ha-monitor",
        "observed_at": finite_number(now),
        "status": status,
        "diagnosis": diagnosis,
        "raw_status": raw_status,
        "raw_diagnosis": raw_diagnosis,
        "confirmation": confirmation,
        "root_cause_confirmed": False,
        "all_sources_fresh": all_fresh,
        "snapshots_aligned": aligned,
        "snapshot_skew_seconds": skew,
        "sources": sources,
        "recommendations": list(
            RECOMMENDATIONS.get(
                diagnosis,
                ["Review source availability and diagnostic evidence."],
            )
        ),
        "limitations": [
            "Classification does not prove a physical root cause.",
            "Only configured monitoring sources are evaluated.",
            "Missing measurements are not evidence of failure.",
        ],
    }

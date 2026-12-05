"""Versioned infrastructure diagnostic reports."""

import math

from snapshot_validation import finite_number


SCHEMA_VERSION = 1

PROVIDER = "infrastructure-ha-monitor"

TOPIC = "infrastructure_monitor/correlation/diagnostics/v1"

MAX_SOURCE_AGE = 35

STATUSES = {
    "healthy",
    "degraded",
    "critical",
    "unknown",
    "pending",
}

CONFIRMATIONS = {
    "confirmed_classification",
    "pending",
    "transition",
    "unknown",
}


def safe_text(value, default="unknown", limit=255):
    if not isinstance(value, str) or not value:
        return default

    return value[:limit]


def safe_text_list(values):
    if not isinstance(values, list):
        return []

    return [
        item[:512]
        for item in values[:32]
        if isinstance(item, str) and item
    ]


def normalized_status(value):
    if isinstance(value, str) and value in STATUSES:
        return value

    return "unknown"


def normalized_confirmation(value):
    if isinstance(value, str) and value in CONFIRMATIONS:
        return value

    return "unknown"


def normalize_measurements(value):
    if not isinstance(value, dict):
        return {}

    output = {}

    for key in (
        "gateway_reachable",
        "google_icmp_reachable",
        "cloudflare_icmp_reachable",
    ):
        measurement = value.get(key)

        output[key] = (
            measurement
            if type(measurement) is bool
            else None
        )

    total = value.get("cloudflare_tcp_total")
    reachable = value.get("cloudflare_tcp_reachable")

    valid = (
        type(total) is int
        and type(reachable) is int
        and 0 < total <= 100000
        and 0 <= reachable <= total
    )

    output["cloudflare_tcp_total"] = (
        total if valid else None
    )

    output["cloudflare_tcp_reachable"] = (
        reachable if valid else None
    )

    return output


def normalize_source(source, now):
    if not isinstance(source, dict):
        return None

    node = source.get("node_id")

    if not isinstance(node, str) or not node:
        return None

    timestamp = finite_number(
        source.get("timestamp")
    )

    age = (
        now - timestamp
        if timestamp is not None
        else None
    )

    if age is not None and not math.isfinite(age):
        age = None

    fresh = (
        source.get("fresh") is True
        and source.get("online") is True
        and source.get("snapshot_valid") is True
        and age is not None
        and -5 <= age <= MAX_SOURCE_AGE
    )

    return {
        "source_id": node,
        "observed_at": timestamp,
        "age_seconds": age,
        "fresh": fresh,
        "status": (
            normalized_status(source.get("status"))
            if fresh else "unknown"
        ),
        "measurements": (
            normalize_measurements(
                source.get("measurements")
            )
            if fresh else {}
        ),
    }


def build_report(evidence, now):
    """Normalize evidence without changing classification rules."""

    generated_at = finite_number(now)

    if generated_at is None:
        raise ValueError("Invalid report timestamp")

    if not isinstance(evidence, dict):
        evidence = {}

    valid_schema = (
        type(evidence.get("schema_version")) is int
        and evidence["schema_version"] == 1
        and evidence.get("source") == PROVIDER
    )

    sources = evidence.get("sources", [])

    if not valid_schema or not isinstance(sources, list):
        sources = []

    normalized = []

    for source in sources[:128]:
        result = normalize_source(source, generated_at)

        if result is not None:
            normalized.append(result)

    identifiers = [
        item["source_id"] for item in normalized
    ]

    distinct = (
        len(identifiers) == len(set(identifiers))
    )

    timestamps = [
        source["observed_at"]
        for source in normalized
        if source["fresh"]
    ]

    observed_at = (
        min(timestamps) if timestamps else None
    )

    aligned = (
        len(timestamps) >= 2
        and max(timestamps) - min(timestamps) <= 15
    )

    fresh = (
        valid_schema
        and len(normalized) >= 2
        and len(normalized) == len(sources)
        and distinct
        and all(item["fresh"] for item in normalized)
        and aligned
        and evidence.get("all_sources_fresh") is True
        and evidence.get("snapshots_aligned") is True
    )

    status = normalized_status(
        evidence.get("status")
    )

    confirmation = normalized_confirmation(
        evidence.get("confirmation")
    )

    diagnosis = safe_text(
        evidence.get("diagnosis")
    )

    recommendations = safe_text_list(
        evidence.get("recommendations")
    )

    if not fresh:
        status = "unknown"
        confirmation = "unknown"
        diagnosis = "insufficient_fresh_evidence"

        recommendations = [
            "Review source availability and freshness.",
        ]

    elif confirmation != "confirmed_classification":
        # Never present a pending or transitioning
        # classification as a confirmed healthy system.
        status = (
            "pending"
            if confirmation in ("pending", "transition")
            else "unknown"
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "provider": PROVIDER,
        "source_id": "correlation",
        "domain": "infrastructure",
        "observed_at": observed_at,
        "generated_at": generated_at,
        "status": status,
        "diagnosis": diagnosis,
        "confirmation": confirmation,
        "fresh": fresh,
        "evidence": normalized,
        "recommendations": recommendations,
        "root_cause_confirmed": False,
        "limitations": [
            "Classification does not prove root cause.",
            "Only configured sources are evaluated.",
            "Missing evidence is not proof of failure.",
        ],
    }

"""Read-only collector for documented WAN Prometheus metrics."""

import math
import re
import time

from pathlib import Path

from official_wan import collect_official_wan


DEFAULT_DIRECTORY = "/var/lib/node_exporter/textfile_collector"

WAN_METRICS = {
    "wan_latency_milliseconds": ("latency", "ms"),
    "wan_packet_loss_percent": ("packet_loss", "%"),
    "wan_jitter_milliseconds": ("jitter", "ms"),
    "wan_gateway_latency_milliseconds": ("gateway_latency", "ms"),
    "wan_gateway_reachable": ("gateway_reachable", None),
    "wan_dns_time_milliseconds": ("dns_time", "ms"),
    "wan_http_time_milliseconds": ("http_time", "ms"),
    "wan_quality_score": ("quality_score", "%"),
}

DNS_METRICS = {
    "dns_success_rate_percent": ("dns_success", "%"),
    "dns_quality_score": ("dns_score", "%"),
}

FIELDS = {
    "status": None,
    "wan_metrics_age": "s",
    "dns_metrics_age": "s",
}

for role in ("primary", "backup"):
    for key, unit in list(WAN_METRICS.values()) + list(DNS_METRICS.values()):
        FIELDS[f"{role}_{key}"] = unit

SAMPLE = re.compile(
    r'^([a-zA-Z_:][a-zA-Z0-9_:]*)'
    r'\{(.*)\}\s+(\S+)(?:\s+\d+)?$'
)

LABEL = re.compile(
    r'([a-zA-Z_][a-zA-Z0-9_]*)="((?:\\.|[^"\\])*)"'
)


def parse_metrics(text, allowed):
    result = {}
    duplicates = set()

    for line in text.splitlines():
        match = SAMPLE.fullmatch(line.strip())

        if not match:
            continue

        metric, raw_labels, raw_value = match.groups()

        if metric not in allowed:
            continue

        pairs = LABEL.findall(raw_labels)
        labels = dict(pairs)

        if len(pairs) != len(labels):
            continue

        interface = labels.get("interface")

        if not interface:
            continue

        try:
            value = float(raw_value)
        except ValueError:
            continue

        if not math.isfinite(value) or value < 0:
            continue

        key, unit = allowed[metric]

        if unit == "%" and value > 100:
            continue

        if key == "gateway_reachable":
            if value not in (0, 1):
                continue
            value = "yes" if value == 1 else "no"

        if key in ("dns_time", "http_time") and value == 999:
            continue

        if key in (
            "latency", "jitter", "gateway_latency"
        ) and value == 999.99:
            continue

        pair = (interface, key)

        if pair in result:
            duplicates.add(pair)
        else:
            result[pair] = value

    for pair in duplicates:
        result.pop(pair, None)

    return result


def read_metrics(path, allowed, max_age):
    try:
        before = path.stat()

        with path.open(encoding="utf-8") as file:
            content = file.read(262145)

        after = path.stat()

        if (
            before.st_ino != after.st_ino
            or before.st_mtime_ns != after.st_mtime_ns
            or before.st_size != after.st_size
        ):
            return {}, None, "unstable"

        age = time.time() - after.st_mtime

        if len(content) > 262144 or age < -5:
            return {}, None, "invalid"

        age = round(max(0, age), 1)

        if age > max_age:
            return {}, age, "stale"

        metrics = parse_metrics(content, allowed)

        return (
            metrics,
            age,
            "online" if metrics else "empty",
        )

    except (OSError, UnicodeError):
        return {}, None, "unavailable"


def collect_wan_prometheus(
    directory=DEFAULT_DIRECTORY,
    max_age=180,
):
    result = dict.fromkeys(FIELDS)
    result["status"] = "unavailable"

    state = collect_official_wan()

    if state.get("status") != "online":
        result["status"] = "wan_state_unavailable"
        return result

    root = Path(directory)
    statuses = []
    populated = False

    for name, filename, allowed in (
        ("wan", "wan_quality.prom", WAN_METRICS),
        ("dns", "dns_performance.prom", DNS_METRICS),
    ):
        metrics, age, status = read_metrics(
            root / filename, allowed, max_age
        )

        result[name + "_metrics_age"] = age
        matched = False

        for role in ("primary", "backup"):
            interface = state.get(role + "_interface")

            for key, _ in allowed.values():
                value = metrics.get((interface, key))
                result[role + "_" + key] = value

                if value is not None:
                    populated = True
                    matched = True

        statuses.append(
            "empty" if status == "online" and not matched
            else status
        )

    if populated:
        result["status"] = (
            "online" if all(s == "online" for s in statuses)
            else "partial"
        )
    elif all(s == "stale" for s in statuses):
        result["status"] = "stale"

    return result

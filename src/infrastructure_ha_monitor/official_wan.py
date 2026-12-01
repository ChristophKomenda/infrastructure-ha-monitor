"""Read-only local WAN REST API adapter."""

import json
import time
import http.client
import urllib.request

from network_resilience import FIELDS, number, counter


ENDPOINTS = frozenset({
    "/api/state",
    "/health",
    "/api/history?days=30&limit=5000",
})


class NoRedirect(urllib.request.HTTPRedirectHandler):

    def redirect_request(self, *args, **kwargs):
        return None


def get_json(path):
    if path not in ENDPOINTS:
        raise ValueError("Unsupported endpoint")

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        NoRedirect(),
    )

    request = urllib.request.Request(
        "http://127.0.0.1:8091" + path,
        headers={"Accept": "application/json"},
        method="GET",
    )

    with opener.open(request, timeout=3) as response:
        payload = response.read(4194305)

    if len(payload) > 4194304:
        raise ValueError("Oversized response")

    data = json.loads(payload)

    if not isinstance(data, dict):
        raise ValueError("Expected object")

    return data


def collect_official_wan(max_age=120):
    result = dict.fromkeys(FIELDS)
    result["status"] = "unavailable"

    try:
        data = get_json("/api/state")
    except (OSError, ValueError, http.client.HTTPException):
        return result

    age = number(data.get("state_age_seconds"))
    freshness = data.get("freshness")

    timestamp = number(data.get("timestamp"))

    if timestamp is not None:
        clock_age = time.time() - timestamp

        if clock_age < -5:
            result["status"] = "invalid_timestamp"
            return result

        if clock_age > max_age:
            result["status"] = "stale"
            return result


    result["metrics_age"] = age

    if freshness != "fresh" or age is None or age > max_age:
        if freshness == "stale" or (
            age is not None and age > max_age
        ):
            result["status"] = "stale"
        return result

    primary = data.get("primary_interface")
    backup = data.get("backup_interface")
    role = data.get("current_wan")
    interfaces = data.get("interfaces")

    if not (
        isinstance(primary, str)
        and primary
        and isinstance(backup, str)
        and backup
        and primary != backup
        and role in ("primary", "backup")
        and isinstance(interfaces, dict)
    ):
        result["status"] = "invalid"
        return result

    result.update(
        status="online",
        primary_interface=primary,
        backup_interface=backup,
        wan_role=role,
        active_interface=(
            primary if role == "primary" else backup
        ),
    )

    for label, interface in (
        ("primary", primary),
        ("backup", backup),
    ):
        values = interfaces.get(interface)

        if not isinstance(values, dict):
            continue

        result[label + "_score"] = number(
            values.get("score"), 100
        )

        for key in ("failures", "recoveries"):
            result[label + "_" + key] = counter(
                values.get(key)
            )

    return result

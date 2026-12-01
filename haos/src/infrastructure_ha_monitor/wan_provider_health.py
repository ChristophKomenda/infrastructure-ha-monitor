"""Health of the documented local monitoring API."""

import http.client

from official_wan import get_json
from network_resilience import number


FIELDS = {
    "status": None,
    "freshness": None,
    "state_age": "s",
    "prometheus_age": "s",
}


def collect_wan_provider_health():
    result = dict.fromkeys(FIELDS)
    result["status"] = "unavailable"

    try:
        payload = get_json("/health")
    except (OSError, ValueError, http.client.HTTPException):
        return result

    status = payload.get("status")
    freshness = payload.get("freshness")

    if (
        status not in ("ok", "degraded")
        or freshness not in ("fresh", "stale", "missing")
    ):
        result["status"] = "invalid"
        return result

    result.update(
        status=status,
        freshness=freshness,
        state_age=number(payload.get("state_age_seconds")),
        prometheus_age=number(payload.get("prom_age_seconds")),
    )

    return result

"""Documented failover history API and route-change SLA."""

import math
import http.client
from datetime import datetime

from official_wan import get_json
from network_resilience import number


SLA_LIMIT_MS = 5000
EVENT_LIMIT = 5000

FIELDS = {
    "status": None,
    "window_days": "d",
    "event_count": None,
    "window_limit_reached": None,
    "failover_count": None,
    "failback_count": None,
    "measured_switches": None,
    "unknown_durations": None,
    "last_event_id": None,
    "last_event_type": None,
    "last_event_time": None,
    "last_event_reason": None,
    "last_from_interface": None,
    "last_to_interface": None,
    "last_switch_duration": "ms",
    "average_switch_duration": "ms",
    "maximum_switch_duration": "ms",
    "sla_limit": "ms",
    "sla_passed": None,
    "sla_violations": None,
    "sla_compliance": "%",
    "last_event_sla": None,
}


def collect_wan_history_api():
    result = dict.fromkeys(FIELDS)

    result.update(
        status="unavailable",
        window_days=30,
        sla_limit=SLA_LIMIT_MS,
    )

    try:
        payload = get_json(
            "/api/history?days=30&limit=5000"
        )
    except (OSError, ValueError, http.client.HTTPException):
        return result

    try:
        raw = payload.get("events")

        if not isinstance(raw, list):
            raise ValueError("Invalid history")

        if len(raw) > EVENT_LIMIT:
            raise ValueError("Event limit exceeded")

        count = payload.get("count")

        if type(count) is not int or count != len(raw):
            raise ValueError("Invalid count")

        events = []
        seen = set()

        for item in raw:
            if not isinstance(item, dict):
                raise ValueError("Invalid event")

            if item.get("event_type") not in ("failover", "failback"):
                continue

            identity = item.get("id")

            if type(identity) is not int or identity < 0:
                raise ValueError("Invalid identity")

            if identity in seen:
                raise ValueError("Duplicate identity")

            seen.add(identity)

            stamp = datetime.fromisoformat(item["timestamp"])
            events.append((identity, item))

        events.sort(key=lambda event: event[0], reverse=True)
        events = [event[1] for event in events]

    except (ValueError, KeyError, TypeError, OverflowError, OSError):
        result["status"] = "invalid"
        return result

    durations = [
        number(item.get("actual_failover_duration_ms"))
        for item in events
    ]

    known = [value for value in durations if value is not None]

    passed = sum(value <= SLA_LIMIT_MS for value in known)
    violated = sum(value > SLA_LIMIT_MS for value in known)

    result.update(
        status="online",
        event_count=len(events),
        window_limit_reached="yes" if len(raw) == EVENT_LIMIT else "no",
        failover_count=sum(
            item["event_type"] == "failover" for item in events
        ),
        failback_count=sum(
            item["event_type"] == "failback" for item in events
        ),
        measured_switches=len(known),
        unknown_durations=len(events) - len(known),
        sla_passed=passed,
        sla_violations=violated,
    )

    if known:
        average = math.fsum(
            value / len(known) for value in known
        )

        result.update(
            average_switch_duration=round(average, 2),
            maximum_switch_duration=max(known),
            sla_compliance=round(passed / len(known) * 100, 2),
        )

    if events:
        last = events[0]
        duration = durations[0]

        result.update(
            last_event_id=last.get("event_id"),
            last_event_type=last["event_type"],
            last_event_time=last["timestamp"],
            last_event_reason=last.get("reason"),
            last_from_interface=last.get("from_interface"),
            last_to_interface=last.get("to_interface"),
            last_switch_duration=duration,
            last_event_sla=(
                None if duration is None
                else "passed" if duration <= SLA_LIMIT_MS
                else "violated"
            ),
        )

    return result

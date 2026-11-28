"""Read-only historical metrics from Linux Dual WAN Failover."""

import json
import math
import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_DATABASE = (
    "/var/lib/linux-dual-wan-failover/"
    "failover-metrics-collector/failover-events.db"
)

DEFAULT_STATE_DIR = (
    "/run/linux-dual-wan-failover/wan-state"
)

FIELDS = {
    "database_status": None,
    "snapshot_age": "s",
    "summary_samples": None,
    "quality_samples": None,
    "dns_samples": None,
    "recorded_failovers": None,
    "recorded_failbacks": None,
    "last_failover": None,
    "last_failback": None,
    "last_switch_duration": "ms",
}

for role in ("primary", "backup"):
    FIELDS.update({
        f"{role}_latency": "ms",
        f"{role}_packet_loss": "%",
        f"{role}_jitter": "ms",
        f"{role}_gateway_latency": "ms",
        f"{role}_gateway_reachable": None,
        f"{role}_quality_score": "%",
        f"{role}_quality_age": "s",
        f"{role}_dns_success": "%",
        f"{role}_dns_score": "%",
        f"{role}_dns_timeouts": None,
        f"{role}_dns_servfails": None,
        f"{role}_google_dns": "ms",
        f"{role}_cloudflare_dns": "ms",
        f"{role}_isp_dns": "ms",
        f"{role}_dns_age": "s",
    })


def numeric(value, maximum=None, sentinel=None):
    if type(value) not in (int, float):
        return None

    try:
        if not math.isfinite(value) or value < 0:
            return None
    except OverflowError:
        return None

    if maximum is not None and value > maximum:
        return None

    if sentinel is not None and value == sentinel:
        return None

    return value


def age_seconds(value, utc=False):
    try:
        parsed = datetime.fromisoformat(value)

        if parsed.tzinfo is None and utc:
            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        age = (
            datetime.now(timezone.utc).timestamp()
            - parsed.timestamp()
        )

        if age < -5:
            return None

        return round(max(0, age), 1)

    except (TypeError, ValueError, OverflowError, OSError):
        return None


def read_interfaces(state_dir, max_age):
    try:
        path = Path(state_dir) / "connection_metrics"

        with path.open(encoding="utf-8") as file:
            content = file.read(65537)

        if len(content) > 65536:
            return {}

        data = json.loads(content)

        timestamp = numeric(data.get("timestamp"))

        if timestamp is None:
            return {}

        age = (
            datetime.now(timezone.utc).timestamp()
            - timestamp
        )

        if not -5 <= age <= max_age:
            return {}

        result = {}

        for role in ("primary", "backup"):
            interface = data.get(f"{role}_interface")

            if isinstance(interface, str) and interface:
                result[role] = interface

        if (
            result.get("primary")
            == result.get("backup")
        ):
            return {}

        return result

    except (
        OSError, UnicodeError, ValueError,
        AttributeError, TypeError
    ):
        return {}


def collect_network_history(
    database=DEFAULT_DATABASE,
    state_dir=DEFAULT_STATE_DIR,
    max_age=180,
    max_snapshot_age=None,
):
    result = dict.fromkeys(FIELDS)
    result["database_status"] = "unavailable"

    path = Path(database)

    if not path.is_file():
        return result

    if max_snapshot_age is not None:
        try:
            age = (
                datetime.now(timezone.utc).timestamp()
                - path.stat().st_mtime
            )

            if age < -5:
                result["database_status"] = (
                    "invalid_snapshot_timestamp"
                )
                return result

            result["snapshot_age"] = round(
                max(0, age), 1
            )

            if age > max_snapshot_age:
                result["database_status"] = (
                    "stale_snapshot"
                )
                return result

        except OSError:
            return result

    interfaces = read_interfaces(
        state_dir, max_age
    )

    try:
        with closing(sqlite3.connect(
            path.resolve().as_uri() + "?mode=ro",
            uri=True,
            timeout=2,
        )) as conn:

            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA query_only=ON")

            counts = {
                "summary_samples": "metrics_summary",
                "quality_samples": "wan_quality_metrics",
                "dns_samples": "dns_performance_metrics",
            }

            for key, table in counts.items():
                result[key] = conn.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]

            for event in ("failover", "failback"):
                result[f"recorded_{event}s"] = (
                    conn.execute(
                        "SELECT COUNT(*) "
                        "FROM failover_events "
                        "WHERE event_type = ?",
                        (event,),
                    ).fetchone()[0]
                )

                row = conn.execute(
                    "SELECT timestamp "
                    "FROM failover_events "
                    "WHERE event_type = ? "
                    "ORDER BY id DESC LIMIT 1",
                    (event,),
                ).fetchone()

                if row:
                    result[f"last_{event}"] = row[
                        "timestamp"
                    ]

            row = conn.execute(
                "SELECT actual_failover_duration_ms "
                "FROM failover_events "
                "WHERE event_type IN "
                "('failover', 'failback') "
                "ORDER BY id DESC LIMIT 1"
            ).fetchone()

            if row:
                result["last_switch_duration"] = (
                    numeric(row[0])
                )

            for role, interface in interfaces.items():
                quality = conn.execute(
                    "SELECT * FROM wan_quality_metrics "
                    "WHERE interface = ? "
                    "ORDER BY timestamp DESC, id DESC "
                    "LIMIT 1",
                    (interface,),
                ).fetchone()

                if quality:
                    age = age_seconds(
                        quality["timestamp"]
                    )

                    result[f"{role}_quality_age"] = age

                    if age is not None and age <= max_age:
                        mapping = {
                            "latency": (
                                "latency_ms", None, 999.99
                            ),
                            "packet_loss": (
                                "packet_loss_pct", 100, None
                            ),
                            "jitter": (
                                "jitter_ms", None, 999.99
                            ),
                            "gateway_latency": (
                                "gateway_latency_ms",
                                None, 999.99
                            ),
                            "quality_score": (
                                "overall_score", 100, None
                            ),
                        }

                        for key, (
                            column, maximum, sentinel
                        ) in mapping.items():

                            result[f"{role}_{key}"] = (
                                numeric(
                                    quality[column],
                                    maximum,
                                    sentinel,
                                )
                            )

                        reachable = quality[
                            "gateway_reachable"
                        ]

                        if reachable in (0, 1):
                            result[
                                f"{role}_gateway_reachable"
                            ] = (
                                "yes" if reachable else "no"
                            )

                dns = conn.execute(
                    "SELECT * "
                    "FROM dns_performance_metrics "
                    "WHERE interface = ? "
                    "ORDER BY timestamp DESC, id DESC "
                    "LIMIT 1",
                    (interface,),
                ).fetchone()

                if dns:
                    age = age_seconds(
                        dns["timestamp"], utc=True
                    )

                    result[f"{role}_dns_age"] = age

                    if age is not None and age <= max_age:
                        mapping = {
                            "dns_success": (
                                "success_rate_pct",
                                100, None
                            ),
                            "dns_score": (
                                "dns_quality_score",
                                100, None
                            ),
                            "dns_timeouts": (
                                "timeouts", None, None
                            ),
                            "dns_servfails": (
                                "servfails", None, None
                            ),
                            "google_dns": (
                                "google_dns_time_ms",
                                None, 999
                            ),
                            "cloudflare_dns": (
                                "cloudflare_dns_time_ms",
                                None, 999
                            ),
                            "isp_dns": (
                                "isp_dns_time_ms",
                                None, 999
                            ),
                        }

                        for key, (
                            column, maximum, sentinel
                        ) in mapping.items():

                            result[f"{role}_{key}"] = (
                                numeric(
                                    dns[column],
                                    maximum,
                                    sentinel,
                                )
                            )

            result["database_status"] = "online"

    except (sqlite3.Error, OSError, IndexError):
        result = dict.fromkeys(FIELDS)
        result["database_status"] = (
            "database_error"
        )

    return result

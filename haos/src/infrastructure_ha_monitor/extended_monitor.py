"""Cached extended diagnostics for monitoring agents."""

import concurrent.futures
import time

from official_wan import collect_official_wan
from wan_provider_health import (
    FIELDS as WAN_PROVIDER_HEALTH_FIELDS,
    collect_wan_provider_health,
)

from wan_history_api import (
    FIELDS as WAN_HISTORY_API_FIELDS,
    collect_wan_history_api,
)

from wan_prometheus import (
    FIELDS as WAN_PROMETHEUS_FIELDS,
    DEFAULT_DIRECTORY as WAN_PROMETHEUS_DIRECTORY,
    collect_wan_prometheus,
)

from dynamic_edges import DynamicEdges
from hardware_health import FIELDS as HARDWARE_HEALTH_FIELDS, collect_hardware_health

from network_resilience_history import (
    DEFAULT_DATABASE,
    FIELDS as NETWORK_HISTORY_FIELDS,
    collect_network_history,
)


from network_resilience import (
    DEFAULT_STATE_DIR,
    FIELDS as NETWORK_RESILIENCE_FIELDS,
    collect_network_resilience,
)


from extended import (
    host_metrics,
    filesystem_metrics,
    docker_metrics,
    tls_certificate,
    icmp_metrics,
)


class ExtendedMonitor:

    def __init__(self, config):
        self.config = config
        self.cache = {}
        self.dynamic_edges = DynamicEdges(
            limit=config.get("dynamic_edge_limit", 8)
        )


    def tasks(self):
        hardware = self.config.get("hardware_health", {})
        if hardware.get("enabled", False):
            yield (
                "Hardware Health", collect_hardware_health,
                (hardware,), 30, HARDWARE_HEALTH_FIELDS,
            )

        history = self.config.get(
            "network_resilience_history", {}
        )

        if history.get("enabled", False):
            yield (
                "Network Resilience History",
                collect_network_history,
                (
                    history.get(
                        "database", DEFAULT_DATABASE
                    ),
                    history.get(
                        "state_dir", str(DEFAULT_STATE_DIR)
                    ),
                    history.get("max_age", 180),
                    history.get("max_snapshot_age"),
                ),
                30,
                NETWORK_HISTORY_FIELDS,
            )

        resilience = self.config.get(
            "network_resilience", {}
        )

        if (
            resilience.get("enabled", False)
            and resilience.get("provider") == "official"
        ):
            yield (
                "Network Resilience",
                collect_official_wan,
                (resilience.get("max_age", 120),),
                10,
                NETWORK_RESILIENCE_FIELDS,
            )
        elif resilience.get("enabled", False):
            yield (
                "Network Resilience",
                collect_network_resilience,
                (
                    resilience.get(
                        "state_dir", str(DEFAULT_STATE_DIR)
                    ),
                    resilience.get("max_age", 120),
                ),
                10,
                NETWORK_RESILIENCE_FIELDS,
            )

        prometheus = self.config.get("wan_prometheus", {})

        if prometheus.get("enabled", False):
            yield (
                "WAN Quality",
                collect_wan_prometheus,
                (
                    prometheus.get(
                        "directory", WAN_PROMETHEUS_DIRECTORY
                    ),
                    prometheus.get("max_age", 180),
                ),
                30,
                WAN_PROMETHEUS_FIELDS,
            )

        official_history = self.config.get(
            "wan_history_api", {}
        )

        if official_history.get("enabled", False):
            yield (
                "WAN History",
                collect_wan_history_api,
                (),
                60,
                WAN_HISTORY_API_FIELDS,
            )

        official_enabled = (
            (
                resilience.get("enabled", False)
                and resilience.get("provider") == "official"
            )
            or self.config.get(
                "wan_prometheus", {}
            ).get("enabled", False)
            or self.config.get(
                "wan_history_api", {}
            ).get("enabled", False)
        )

        if official_enabled:
            yield (
                "WAN Provider Health",
                collect_wan_provider_health,
                (),
                30,
                WAN_PROVIDER_HEALTH_FIELDS,
            )

        if self.config.get("dynamic_edges", True):
            yield (
                "Dynamic Cloudflare Edges",
                self.dynamic_edges.collect, (), 60,
                {
                    "reachable": None,
                    "total": None,
                },
            )


        yield (
            "Host Diagnostics",
            host_metrics, (), 30,
            {
                "boot_id": None,
                "uptime_seconds": "s",
                "cpu_temperature": "°C",
                "undervoltage": None,
                "frequency_capped": None,
                "throttled": None,
                "temperature_limit": None,
                "historical_undervoltage": None,
                "historical_throttled": None,
            },
        )

        for path in self.config.get("mounts", ["/"]):
            yield (
                f"Filesystem {path}",
                filesystem_metrics, (path,), 60,
                {
                    "mounted": None,
                    "usage": "%",
                    "free_gib": "GiB",
                },
            )

        for container in self.config.get("tunnels", []):
            yield (
                f"Docker {container}",
                docker_metrics, (container,), 30,
                {
                    "running": None,
                    "oom_killed": None,
                    "restart_count": None,
                    "started_at": None,
                },
            )

        for url in self.config.get("websites", []):
            if url.startswith("https://"):
                yield (
                    f"SSL {url[8:].rstrip('/')}",
                    tls_certificate, (url,), 300,
                    {
                        "valid": None,
                        "days_remaining": "d",
                        "expires_at": None,
                    },
                )

        targets = {
            "Gateway": self.config["gateway"],
            "Cloudflare": "1.1.1.1",
            "Google": "8.8.8.8",
        }

        for name, host in targets.items():
            yield (
                f"ICMP {name}",
                icmp_metrics, (host,), 30,
                {
                    "packet_loss": "%",
                    "latency": "ms",
                },
            )

    def register(self, discovery):
        for device, _, _, _, fields in self.tasks():
            for key, unit in fields.items():
                discovery(
                    device,
                    key,
                    key.replace("_", " ").title(),
                    unit=unit,
                )

    def collect(self, state):
        now = time.monotonic()

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=8
        ) as pool:
            jobs = {}

            for device, fn, args, interval, fields in self.tasks():
                previous = self.cache.get(device)

                if (
                    previous is None
                    or now - previous[0] >= interval
                ):
                    jobs[pool.submit(fn, *args)] = (
                        device, fields
                    )

            for future in concurrent.futures.as_completed(jobs):
                device, fields = jobs[future]

                try:
                    values = future.result()
                except Exception:
                    values = {}

                self.cache[device] = (
                    time.monotonic(),
                    {
                        key: values.get(key)
                        for key in fields
                    },
                )

        for device, (_, values) in self.cache.items():
            for key, value in values.items():
                state(device, key, value)

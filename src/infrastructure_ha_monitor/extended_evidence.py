"""Bounded supplemental evidence from existing agent snapshots."""

from snapshot_validation import finite_number


MAX_ITEMS = 128
MAX_NAME_LENGTH = 160


def number(value, minimum=0, maximum=None):
    value = finite_number(value)

    if value is None or value < minimum:
        return None

    if maximum is not None and value > maximum:
        return None

    return value


def boolean(value):
    return value if type(value) is bool else None


def counter(value):
    if type(value) is int and 0 <= value <= 2**63 - 1:
        return value

    return None


def flag_status(value):
    if value is True:
        return "degraded"

    if value is False:
        return "healthy"

    return "unknown"


def item(category, name, status, measurements):
    return {
        "category": category,
        "source_id": name[:MAX_NAME_LENGTH],
        "status": status,
        "measurements": measurements,
        "measurement_freshness": "unverified",
        "advisory_only": True,
        "root_cause_confirmed": False,
    }


def docker_evidence(name, values):
    running = boolean(values.get("running"))
    oom = boolean(values.get("oom_killed"))

    if running is False:
        status = "critical"
    elif oom is True:
        status = "degraded"
    elif running is True and oom is False:
        status = "healthy"
    else:
        status = "unknown"

    return item("docker", name, status, {
        "running": running,
        "oom_killed": oom,
        "restart_count": counter(
            values.get("restart_count")
        ),
    })


def website_evidence(name, values):
    online = boolean(values.get("online"))

    code = values.get("http_code")

    if type(code) is not int or not 100 <= code <= 599:
        code = None

    if online is False:
        status = "critical"
    elif online is True and code is not None:
        status = "healthy" if code < 400 else "degraded"
    else:
        status = "unknown"

    return item("webservice", name, status, {
        "online": online,
        "http_code": code,
    })


def tunnel_evidence(name, values):
    health = values.get("health")

    if not isinstance(health, str):
        health = "unknown"

    status = {
        "healthy": "healthy",
        "degraded": "degraded",
        "offline": "critical",
    }.get(health, "unknown")

    return item("tunnel", name, status, {
        "health": health if health in (
            "healthy", "degraded", "offline",
            "unavailable"
        ) else "unknown",
        "connections": counter(
            values.get("connections")
        ),
    })


def filesystem_evidence(name, values):
    mounted = boolean(values.get("mounted"))
    usage = number(values.get("usage"), maximum=100)

    if mounted is False:
        status = "critical"
    elif usage is not None and usage >= 95:
        status = "critical"
    elif usage is not None and usage >= 85:
        status = "degraded"
    elif mounted is True and usage is not None:
        status = "healthy"
    else:
        status = "unknown"

    return item("filesystem", name, status, {
        "mounted": mounted,
        "usage_percent": usage,
        "free_gib": number(values.get("free_gib")),
    })


def tls_evidence(name, values):
    valid = boolean(values.get("valid"))

    days = finite_number(
        values.get("days_remaining")
    )

    if valid is False or (
        days is not None and days <= 0
    ):
        status = "critical"
    elif valid is True and days is not None:
        status = "degraded" if days <= 14 else "healthy"
    else:
        status = "unknown"

    return item("tls", name, status, {
        "valid": valid,
        "days_remaining": days,
    })


def hardware_evidence(name, values):
    collected = boolean(values.get("collection_ok"))
    warning = boolean(values.get("hardware_warning"))

    measurements = {
        "collection_ok": collected,
        "hardware_warning": warning,
    }

    for key in (
        "cpu_pressure",
        "memory_pressure",
        "io_pressure",
        "swap_usage",
    ):
        measurements[key] = number(
            values.get(key), maximum=100
        )

    pressure = [
        measurements[key]
        for key in (
            "cpu_pressure",
            "memory_pressure",
            "io_pressure",
        )
    ]

    if collected is not True:
        status = "unknown"
        measurements = {"collection_ok": collected}
    elif warning is True or any(
        value is not None and value >= 20
        for value in pressure
    ):
        status = "degraded"
    elif warning is False and all(
        value is not None for value in pressure
    ):
        status = "healthy"
    else:
        status = "unknown"

    return item(
        "hardware", name, status, measurements
    )


def host_evidence(name, values):
    keys = (
        "undervoltage",
        "frequency_capped",
        "throttled",
        "temperature_limit",
    )

    flags = {
        key: boolean(values.get(key))
        for key in keys
    }

    if any(value is True for value in flags.values()):
        status = "degraded"
    elif all(value is False for value in flags.values()):
        status = "healthy"
    else:
        status = "unknown"

    flags["cpu_temperature"] = number(
        values.get("cpu_temperature"),
        minimum=-50,
        maximum=200,
    )

    return item("host", name, status, flags)


def collect_evidence(data):
    """Use allowlisted fields without exporting raw snapshots."""

    if not isinstance(data, dict):
        return []

    reports = []

    for name in sorted(
        key for key in data if isinstance(key, str)
    ):

        if len(reports) >= MAX_ITEMS:
            break

        if not name or len(name) > MAX_NAME_LENGTH:
            continue

        values = data[name]

        if not isinstance(values, dict):
            continue

        if name == "hardware_health":
            report = hardware_evidence(name, values)

        elif name == "host_diagnostics":
            report = host_evidence(name, values)

        elif name.startswith("docker_"):
            report = docker_evidence(name, values)

        elif name.startswith("filesystem_"):
            report = filesystem_evidence(name, values)

        elif name.startswith("ssl_"):
            report = tls_evidence(name, values)

        elif "connections" in values and "health" in values:
            report = tunnel_evidence(name, values)

        elif "http_code" in values and "online" in values:
            report = website_evidence(name, values)

        else:
            continue

        reports.append(report)

    return reports

"""Optional read-only hardware health providers."""
import asyncio
import math
import logging
from pathlib import Path

FIELDS = {
    "provider": None, "collection_ok": None,
    "cpu_pressure": "%", "memory_pressure": "%", "io_pressure": "%",
    "swap_usage": "%", "hardware_warning": None,
}
PRESSURE_KEYS = {
    "cpu_pressure": "psi_cpu_some_avg60",
    "memory_pressure": "psi_memory_full_avg60",
    "io_pressure": "psi_io_full_avg60",
}
FLAGS = ("rpi_undervoltage", "rpi_frequency_capped", "rpi_throttled",
         "rpi_soft_temperature_limit")


def percentage(value):
    if type(value) not in (int, float):
        return None
    return value if 0 <= value <= 100 and math.isfinite(value) else None


def normalize(data):
    result = {key: percentage(data.get(source))
              for key, source in PRESSURE_KEYS.items()}
    result["swap_usage"] = percentage(data.get("swap_percent"))
    flags = [data.get(key) for key in FLAGS]
    flags = [bool(v) if type(v) in (bool, int) and v in (0, 1)
             else None for v in flags]
    result["hardware_warning"] = (True if True in flags else
                                  False if all(v is False for v in flags) else None)
    return result


def read_text(path):
    try:
        return Path(path).read_text()
    except OSError:
        return ""


def linux_data(root="/proc"):
    root = Path(root)
    data = {}
    for resource, kind in (("cpu", "some"), ("memory", "full"), ("io", "full")):
        for line in read_text(root / "pressure" / resource).splitlines():
            parts = line.split()
            if not parts or parts[0] != kind:
                continue
            try:
                fields = dict(p.split("=", 1) for p in parts[1:])
                data[f"psi_{resource}_{kind}_avg60"] = float(fields["avg60"])
            except (ValueError, KeyError):
                pass
    mem = {}
    for line in read_text(root / "meminfo").splitlines():
        try:
            key, value = line.split(":", 1)
            mem[key] = int(value.split()[0])
        except (ValueError, IndexError):
            continue
    total, free = mem.get("SwapTotal"), mem.get("SwapFree")
    if total is not None and free is not None and 0 <= free <= total:
        data["swap_percent"] = 100 * (total-free) / total if total else 0
    return data


async def pironman_data(host, port):
    import aiohttp
    from pironman import PironmanClient
    async with aiohttp.ClientSession() as session:
        client = PironmanClient(host, session, port=port, timeout=5)
        return await asyncio.wait_for(client.async_get_data(), timeout=6)


def collect_hardware_health(config):
    provider = config.get("provider", "linux")
    result = {"provider": provider, "collection_ok": False}
    try:
        if provider == "linux":
            data = linux_data()
        elif provider == "pironman":
            host, port = config["host"], config.get("port", 34001)
            if not isinstance(host, str) or not host or type(port) is not int or not 1 <= port <= 65535:
                return result
            data = asyncio.run(pironman_data(host, port))
        else:
            return result
        if isinstance(data, dict):
            result.update(normalize(data))
            result["collection_ok"] = bool(data)
    except Exception as exc:
        logging.getLogger(__name__).debug("Hardware probe failed: %s", type(exc).__name__)
    return result


def warning(values):
    """Supplemental evidence, not proof of root cause."""
    if not isinstance(values, dict) or values.get("collection_ok") is not True:
        return []
    evidence = []
    if values.get("hardware_warning") is True:
        evidence.append("current firmware warning")
    for key in PRESSURE_KEYS:
        value = percentage(values.get(key))
        if value is not None and value >= 20:
            evidence.append(key)
    return evidence

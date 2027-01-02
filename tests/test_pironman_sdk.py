"""Exercise the optional Pironman provider through the real SDK and HTTP."""
import importlib.util
import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/infrastructure_ha_monitor"))
from hardware_health import collect_hardware_health, warning


@unittest.skipUnless(importlib.util.find_spec("pironman"), "Optional Pironman SDK not installed")
class PironmanSDKCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "status": True,
            "data": {
                "psi_cpu_some_avg60": 25,
                "psi_memory_full_avg60": 0.5,
                "psi_io_full_avg60": 2,
                "swap_percent": 12.5,
                "rpi_undervoltage": False,
                "rpi_frequency_capped": False,
                "rpi_throttled": True,
                "rpi_soft_temperature_limit": False,
            },
        }
        self.status = 200
        self.requests = []
        test = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                test.requests.append(self.path)
                body = json.dumps(test.payload).encode("utf-8")
                self.send_response(test.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 5)
        self.addCleanup(self.server.shutdown)

    def collect(self):
        result = collect_hardware_health({
            "provider": "pironman",
            "host": "127.0.0.1",
            "port": self.server.server_port,
        })
        self.assertEqual(self.requests, ["/api/v1.0/get-data"])
        return result

    def test_measurements_and_warning(self):
        result = self.collect()
        self.assertEqual(result, {
            "provider": "pironman",
            "collection_ok": True,
            "cpu_pressure": 25,
            "memory_pressure": 0.5,
            "io_pressure": 2,
            "swap_usage": 12.5,
            "hardware_warning": True,
        })
        self.assertEqual(warning(result), ["current firmware warning", "cpu_pressure"])

    def test_legacy_firmware_without_diagnostics(self):
        self.payload["data"] = {"cpu_percent": 20}
        result = self.collect()
        self.assertTrue(result["collection_ok"])
        for field in ("cpu_pressure", "memory_pressure", "io_pressure", "swap_usage", "hardware_warning"):
            self.assertIsNone(result[field])
        self.assertEqual(warning(result), [])

    def test_http_failure(self):
        self.status = 503
        result = self.collect()
        self.assertFalse(result["collection_ok"])
        self.assertEqual(warning(result), [])

    def test_invalid_api_status(self):
        self.payload["status"] = False
        result = self.collect()
        self.assertFalse(result["collection_ok"])
        self.assertEqual(warning(result), [])

    def test_invalid_data_shape(self):
        self.payload["data"] = []
        result = self.collect()
        self.assertFalse(result["collection_ok"])
        self.assertEqual(warning(result), [])

    def test_empty_data(self):
        self.payload["data"] = {}
        result = self.collect()
        self.assertFalse(result["collection_ok"])
        self.assertEqual(warning(result), [])

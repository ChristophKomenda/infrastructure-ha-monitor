"""Regression tests for bounded MQTT snapshot validation."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "src"
        / "infrastructure_ha_monitor"
    ),
)

from snapshot_validation import (
    MAX_PAYLOAD_BYTES,
    decode_snapshot,
    finite_number,
    is_newer,
    validate_snapshot,
)
from correlation import correlate, NODES


class SnapshotValidationTests(unittest.TestCase):

    def setUp(self):
        self.node = NODES[0]

        self.data = {
            "schema_version": 1,
            "node_id": self.node,
            "timestamp": 1000,
            "status": "healthy",
            "data": {},
        }

    def decode(self, data=None, now=1005):
        if data is None:
            data = self.data

        return decode_snapshot(
            json.dumps(data).encode(),
            self.node,
            now,
        )

    def test_valid(self):
        self.assertEqual(self.decode(), self.data)

    def test_wrong_node(self):
        self.data["node_id"] = "other"
        self.assertIsNone(self.decode())

    def test_wrong_schema(self):
        self.data["schema_version"] = 2
        self.assertIsNone(self.decode())

    def test_boolean_schema(self):
        self.data["schema_version"] = True
        self.assertIsNone(self.decode())

    def test_float_schema(self):
        self.data["schema_version"] = 1.0
        self.assertIsNone(self.decode())

    def test_boolean_timestamp(self):
        self.data["timestamp"] = True
        self.assertIsNone(self.decode())

    def test_string_timestamp(self):
        self.data["timestamp"] = "1000"
        self.assertIsNone(self.decode())

    def test_nan_timestamp(self):
        self.data["timestamp"] = float("nan")
        self.assertIsNone(self.decode())

    def test_infinite_timestamp(self):
        self.data["timestamp"] = float("inf")
        self.assertIsNone(self.decode())

    def test_huge_integer(self):
        self.data["timestamp"] = 10 ** 400
        self.assertIsNone(self.decode())

    def test_invalid_data(self):
        self.data["data"] = []
        self.assertIsNone(self.decode())

    def test_invalid_infrastructure(self):
        self.data["data"]["infrastructure"] = []
        self.assertIsNone(self.decode())

    def test_invalid_status(self):
        self.data["status"] = {}
        self.assertIsNone(self.decode())

    def test_stale(self):
        self.assertIsNone(self.decode(now=1100))

    def test_future(self):
        self.assertIsNone(self.decode(now=900))

    def test_invalid_utf8(self):
        self.assertIsNone(
            decode_snapshot(b"\xff", self.node, 1005)
        )

    def test_invalid_json(self):
        self.assertIsNone(
            decode_snapshot(b"{", self.node, 1005)
        )

    def test_duplicate_keys(self):
        self.assertIsNone(
            decode_snapshot(
                b'{"a":1,"a":2}',
                self.node,
                1005,
            )
        )

    def test_oversized_payload(self):
        self.assertIsNone(
            decode_snapshot(
                b"x" * (MAX_PAYLOAD_BYTES + 1),
                self.node,
                1005,
            )
        )

    def test_deeply_nested_json(self):
        payload = b"[" * 2000 + b"]" * 2000

        self.assertIsNone(
            decode_snapshot(payload, self.node, 1005)
        )

    def test_newer_snapshot(self):
        newer = dict(self.data, timestamp=1001)
        self.assertTrue(is_newer(newer, self.data))

    def test_older_snapshot(self):
        older = dict(self.data, timestamp=999)
        self.assertFalse(is_newer(older, self.data))

    def test_duplicate_snapshot(self):
        self.assertFalse(
            is_newer(self.data, self.data)
        )

    def test_first_snapshot(self):
        self.assertTrue(is_newer(self.data, None))

    def test_finite_number(self):
        self.assertEqual(finite_number(42), 42.0)
        self.assertIsNone(finite_number(True))
        self.assertIsNone(finite_number(10 ** 400))

    def test_missing_envelope(self):
        self.assertFalse(
            validate_snapshot({}, self.node)
        )

    def test_nested_duplicate_keys(self):
        payload = json.dumps(self.data).replace(
            '"data": {}',
            '"data": {"a": 1, "a": 2}',
        ).encode()

        self.assertIsNone(
            decode_snapshot(payload, self.node, 1005)
        )

    def test_nested_nan(self):
        self.data["data"]["metric"] = float("nan")
        self.assertIsNone(self.decode())

    def test_float_overflow_json(self):
        payload = json.dumps(self.data).replace(
            '"data": {}',
            '"data": {"metric": 1e999}',
        ).encode()

        self.assertIsNone(
            decode_snapshot(payload, self.node, 1005)
        )

    def test_direct_correlation_overflow(self):
        snapshots = {
            node: dict(
                self.data,
                node_id=node,
                timestamp=10 ** 400,
            )
            for node in NODES
        }

        availability = {
            node: "online" for node in NODES
        }

        result = correlate(
            snapshots, availability, now=1005
        )

        self.assertEqual(
            result["diagnosis"], "invalid_timestamp"
        )

    def test_direct_correlation_invalid_structure(self):
        snapshots = {
            node: dict(
                self.data,
                node_id=node,
                data={"infrastructure": []},
            )
            for node in NODES
        }

        availability = {
            node: "online" for node in NODES
        }

        result = correlate(
            snapshots, availability, now=1005
        )

        self.assertEqual(
            result["diagnosis"], "invalid_snapshot_data"
        )


if __name__ == "__main__":
    unittest.main()

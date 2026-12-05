"""Logical dependency runtime and MQTT publication tests."""

import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "src"
        / "infrastructure_ha_monitor"
    ),
)

from dependency_runtime import (
    TOPIC,
    load_graph,
    build_topology,
    encode_topology,
    publish_topology,
)


class DependencyRuntimeTests(unittest.TestCase):

    def setUp(self):

        self.hosts = ("host-a", "host-b")

        self.config = {
            "dependency_graph": {
                "enabled": True,
                "nodes": [
                    "gateway",
                    "server-a",
                    "server-b",
                    "website",
                ],
                "edges": [
                    ["gateway", "server-a"],
                    ["server-a", "website"],
                ],
                "host_bindings": {
                    "server-a": "host-a",
                    "server-b": "host-b",
                },
            },
        }

        self.snapshots = {
            host: {
                "schema_version": 1,
                "node_id": host,
                "timestamp": 1000,
                "status": "healthy",
                "data": {
                    "network": {
                        "gateway": True,
                        "google": True,
                        "cloudflare": True,
                    },
                    "cloudflare_edge": {
                        "total": 4,
                        "reachable": 4,
                    },
                },
            }
            for host in self.hosts
        }

        self.available = {
            host: "online"
            for host in self.hosts
        }

    def runtime(self):
        return load_graph(self.config, self.hosts)

    def report(self, now=1005):
        return build_topology(
            self.runtime(),
            self.snapshots,
            self.available,
            now,
        )

    def node(self, name):
        return next(
            item
            for item in self.report()["impact"]["nodes"]
            if item["node_id"] == name
        )

    def test_disabled_default(self):
        self.assertIsNone(
            load_graph({}, self.hosts)
        )

    def test_disabled_explicit(self):
        self.config["dependency_graph"]["enabled"] = False
        self.assertIsNone(self.runtime())

    def test_invalid_configuration(self):
        with self.assertRaises(ValueError):
            load_graph(None, self.hosts)

    def test_invalid_settings(self):
        self.config["dependency_graph"] = []
        with self.assertRaises(ValueError):
            self.runtime()

    def test_invalid_enabled(self):
        self.config["dependency_graph"]["enabled"] = 1
        with self.assertRaises(ValueError):
            self.runtime()

    def test_enabled(self):
        self.assertIsNotNone(self.runtime())

    def test_invalid_binding_container(self):
        self.config["dependency_graph"]["host_bindings"] = []
        with self.assertRaises(ValueError):
            self.runtime()

    def test_unknown_graph_node(self):
        self.config["dependency_graph"]["host_bindings"][
            "other"
        ] = "host-a"

        with self.assertRaises(ValueError):
            self.runtime()

    def test_unknown_host(self):
        self.config["dependency_graph"]["host_bindings"][
            "server-a"
        ] = "other"

        with self.assertRaises(ValueError):
            self.runtime()

    def test_duplicate_host(self):
        self.config["dependency_graph"]["host_bindings"][
            "server-b"
        ] = "host-a"

        with self.assertRaises(ValueError):
            self.runtime()

    def test_invalid_bound_host(self):
        self.config["dependency_graph"]["host_bindings"][
            "server-a"
        ] = []

        with self.assertRaises(ValueError):
            self.runtime()

    def test_schema_version(self):
        self.assertEqual(self.report()["schema_version"], 1)

    def test_topic_version(self):
        self.assertTrue(TOPIC.endswith("/topology/v1"))

    def test_healthy_host(self):
        self.assertEqual(
            self.node("server-a")["observed_status"],
            "healthy",
        )

    def test_unbound_unknown(self):
        self.assertEqual(
            self.node("gateway")["observed_status"],
            "unknown",
        )

    def test_unbound_reason(self):
        self.assertEqual(
            self.node("website")["observation_reason"],
            "unbound_source",
        )

    def test_coverage(self):
        self.assertEqual(
            self.report()["impact"]["coverage_percent"],
            50,
        )

    def test_host_identity(self):
        self.assertEqual(
            self.node("server-a")["source_id"],
            "host-a",
        )

    def test_stale_host(self):
        self.snapshots["host-a"]["timestamp"] = 900
        self.assertFalse(self.node("server-a")["fresh"])
        self.assertEqual(
            self.node("server-a")["observed_status"],
            "unknown",
        )

    def test_offline_host(self):
        self.available["host-a"] = "offline"
        self.assertFalse(self.node("server-a")["fresh"])

    def test_missing_host(self):
        del self.snapshots["host-a"]
        self.assertEqual(
            self.node("server-a")["observed_status"],
            "unknown",
        )

    def test_future_host(self):
        self.snapshots["host-a"]["timestamp"] = 1100
        self.assertFalse(self.node("server-a")["fresh"])

    def test_problem_impact(self):
        self.snapshots["host-a"]["data"]["network"][
            "gateway"
        ] = False

        self.assertTrue(
            self.node("website")[
                "possible_dependency_impact"
            ]
        )

    def test_impact_not_observed_failure(self):
        self.snapshots["host-a"]["status"] = "critical"

        website = self.node("website")

        self.assertTrue(
            website["possible_dependency_impact"]
        )

        self.assertFalse(website["observed_problem"])

        self.assertEqual(
            website["observed_status"], "unknown"
        )

    def test_unrelated_host(self):
        self.snapshots["host-a"]["status"] = "critical"

        self.assertFalse(
            self.node("server-b")[
                "possible_dependency_impact"
            ]
        )

    def test_stale_problem_no_impact(self):
        self.snapshots["host-a"]["status"] = "critical"
        self.snapshots["host-a"]["timestamp"] = 900

        self.assertFalse(
            self.node("website")[
                "possible_dependency_impact"
            ]
        )

    def test_root_cause_not_confirmed(self):
        self.assertIs(
            self.report()["root_cause_confirmed"], False
        )

    def test_physical_topology_not_verified(self):
        self.assertIs(
            self.report()["topology"][
                "physical_topology_verified"
            ],
            False,
        )

    def test_observed_at(self):
        self.assertEqual(
            self.report()["observed_at"], 1000
        )

    def test_generated_at(self):
        self.assertEqual(
            self.report()["generated_at"], 1005
        )

    def test_invalid_timestamp(self):
        with self.assertRaises(ValueError):
            self.report(now=float("nan"))

    def test_disabled_report(self):
        self.assertIsNone(
            build_topology(None, {}, {}, 1005)
        )

    def test_strict_json(self):
        payload = encode_topology(self.report())
        self.assertEqual(
            json.loads(payload), self.report()
        )

    def test_payload_limit(self):
        with patch(
            "dependency_runtime.MAX_REPORT_BYTES", 10
        ):
            with self.assertRaises(ValueError):
                encode_topology(self.report())

    def test_nonfinite_json_rejected(self):
        with self.assertRaises(ValueError):
            encode_topology({"value": float("inf")})

    def test_input_not_modified(self):
        before = copy.deepcopy(self.snapshots)
        self.report()
        self.assertEqual(self.snapshots, before)

    def test_deterministic(self):
        self.assertEqual(self.report(), self.report())

    def test_disabled_does_not_publish(self):
        client = Mock()

        result = publish_topology(
            client, None, {}, {}, 1005
        )

        self.assertFalse(result)
        client.publish.assert_not_called()

    def test_mqtt_publication(self):
        client = Mock()

        result = publish_topology(
            client,
            self.runtime(),
            self.snapshots,
            self.available,
            1005,
        )

        self.assertTrue(result)

        client.publish.assert_called_once()

        args = client.publish.call_args.args
        kwargs = client.publish.call_args.kwargs

        self.assertEqual(args[0], TOPIC)
        self.assertEqual(kwargs["qos"], 1)
        self.assertIs(kwargs["retain"], False)

        payload = json.loads(args[1])

        self.assertEqual(payload, self.report())

    def test_private_data_not_exported(self):
        self.snapshots["host-a"]["data"]["password"] = (
            "private-test-value"
        )

        self.assertNotIn(
            "private-test-value",
            json.dumps(self.report()),
        )


if __name__ == "__main__":
    unittest.main()

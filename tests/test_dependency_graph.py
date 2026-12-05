"""Logical dependency graph regression tests."""

import copy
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

from dependency_graph import (
    MAX_NODES,
    MAX_EDGES,
    DependencyGraph,
    analyze_impact,
    observed_status,
)


class DependencyGraphTests(unittest.TestCase):

    def setUp(self):

        self.nodes = [
            "wan",
            "gateway",
            "server",
            "website",
            "backup",
        ]

        self.edges = [
            ["wan", "gateway"],
            ["gateway", "server"],
            ["server", "website"],
        ]

        self.graph = DependencyGraph(
            self.nodes, self.edges
        )

        self.observations = {
            node: {
                "status": "healthy",
                "fresh": True,
            }
            for node in self.nodes
        }

    def report(self):
        return analyze_impact(
            self.graph, self.observations
        )

    def node_report(self, node):
        return next(
            item for item in self.report()["nodes"]
            if item["node_id"] == node
        )

    def test_graph_creation(self):
        self.assertEqual(len(self.graph.nodes), 5)

    def test_from_config(self):
        graph = DependencyGraph.from_config({
            "nodes": self.nodes,
            "edges": self.edges,
        })
        self.assertEqual(graph.export(), self.graph.export())

    def test_invalid_config(self):
        with self.assertRaises(ValueError):
            DependencyGraph.from_config([])

    def test_empty_graph(self):
        with self.assertRaises(ValueError):
            DependencyGraph([], [])

    def test_invalid_nodes_container(self):
        with self.assertRaises(ValueError):
            DependencyGraph("abc", [])

    def test_duplicate_nodes(self):
        with self.assertRaises(ValueError):
            DependencyGraph(["a", "a"], [])

    def test_invalid_node_id(self):
        with self.assertRaises(ValueError):
            DependencyGraph(["a/b"], [])

    def test_invalid_node_type(self):
        with self.assertRaises(ValueError):
            DependencyGraph([{}], [])

    def test_node_limit(self):
        with self.assertRaises(ValueError):
            DependencyGraph([
                str(i) for i in range(MAX_NODES + 1)
            ], [])

    def test_maximum_nodes(self):
        graph = DependencyGraph([
            str(i) for i in range(MAX_NODES)
        ], [])
        self.assertEqual(len(graph.nodes), MAX_NODES)

    def test_invalid_edges_container(self):
        with self.assertRaises(ValueError):
            DependencyGraph(["a", "b"], {})

    def test_invalid_edge(self):
        with self.assertRaises(ValueError):
            DependencyGraph(["a", "b"], [["a"]])

    def test_invalid_edge_type(self):
        with self.assertRaises(ValueError):
            DependencyGraph(["a", "b"], [[{}, "b"]])

    def test_unknown_dependency(self):
        with self.assertRaises(ValueError):
            DependencyGraph(["a"], [["a", "b"]])

    def test_self_dependency(self):
        with self.assertRaises(ValueError):
            DependencyGraph(["a"], [["a", "a"]])

    def test_duplicate_edge(self):
        with self.assertRaises(ValueError):
            DependencyGraph(
                ["a", "b"],
                [["a", "b"], ["a", "b"]],
            )

    def test_edge_limit(self):
        with self.assertRaises(ValueError):
            DependencyGraph(
                ["a", "b"],
                [["a", "b"]] * (MAX_EDGES + 1),
            )

    def test_direct_cycle(self):
        with self.assertRaises(ValueError):
            DependencyGraph(
                ["a", "b"],
                [["a", "b"], ["b", "a"]],
            )

    def test_transitive_cycle(self):
        with self.assertRaises(ValueError):
            DependencyGraph(
                ["a", "b", "c"],
                [["a", "b"], ["b", "c"], ["c", "a"]],
            )

    def test_downstream(self):
        self.assertEqual(
            self.graph.downstream("gateway"),
            ["server", "website"],
        )

    def test_upstream(self):
        self.assertEqual(
            self.graph.upstream("website"),
            ["gateway", "server", "wan"],
        )

    def test_isolated_node(self):
        self.assertEqual(
            self.graph.downstream("backup"), []
        )

    def test_unknown_node(self):
        with self.assertRaises(ValueError):
            self.graph.upstream("unknown")

    def test_dependency_path(self):
        self.assertEqual(
            self.graph.path("wan", "website"),
            ["wan", "gateway", "server", "website"],
        )

    def test_no_dependency_path(self):
        self.assertEqual(
            self.graph.path("wan", "backup"), []
        )

    def test_shortest_path(self):
        graph = DependencyGraph(
            ["a", "b", "c"],
            [["a", "b"], ["b", "c"], ["a", "c"]],
        )
        self.assertEqual(graph.path("a", "c"), ["a", "c"])

    def test_export(self):
        self.assertEqual(
            self.graph.export()["topology_type"],
            "configured_logical",
        )
        self.assertIs(
            self.graph.export()["physical_topology_verified"],
            False,
        )

    def test_healthy(self):
        self.assertEqual(
            self.report()["observed_problem_nodes"], []
        )

    def test_full_coverage(self):
        self.assertEqual(
            self.report()["coverage_percent"], 100
        )

    def test_transitive_impact(self):
        self.observations["wan"]["status"] = "critical"
        self.assertEqual(
            self.report()["potentially_impacted_nodes"],
            ["gateway", "server", "website"],
        )

    def test_impact_not_observed_failure(self):
        self.observations["wan"]["status"] = "critical"
        report = self.node_report("website")
        self.assertTrue(report["possible_dependency_impact"])
        self.assertFalse(report["observed_problem"])
        self.assertEqual(report["observed_status"], "healthy")

    def test_multiple_dependencies(self):
        self.observations["wan"]["status"] = "critical"
        self.observations["gateway"]["status"] = "degraded"
        self.assertEqual(
            self.node_report("website")["affected_dependencies"],
            ["gateway", "wan"],
        )

    def test_no_reverse_impact(self):
        self.observations["website"]["status"] = "critical"
        self.assertFalse(
            self.node_report("wan")["possible_dependency_impact"]
        )

    def test_no_unrelated_impact(self):
        self.observations["wan"]["status"] = "critical"
        self.assertFalse(
            self.node_report("backup")["possible_dependency_impact"]
        )

    def test_stale_problem_ignored(self):
        self.observations["wan"] = {
            "status": "critical",
            "fresh": False,
        }
        self.assertEqual(
            self.report()["observed_problem_nodes"], []
        )

    def test_missing_observation(self):
        del self.observations["wan"]
        self.assertEqual(
            self.node_report("wan")["observed_status"], "unknown"
        )
        self.assertEqual(
            self.report()["coverage_percent"], 80
        )

    def test_pending_not_known(self):
        self.observations["wan"]["status"] = "pending"
        self.assertEqual(self.report()["known_nodes"], 4)

    def test_invalid_status(self):
        self.assertEqual(observed_status({
            "status": [],
            "fresh": True,
        }), "unknown")

    def test_invalid_freshness(self):
        self.assertEqual(observed_status({
            "status": "healthy",
            "fresh": 1,
        }), "unknown")

    def test_unknown_sources_ignored(self):
        self.observations["other"] = {
            "status": "critical",
            "fresh": True,
        }
        self.assertEqual(
            self.report()["observed_problem_nodes"], []
        )

    def test_no_root_cause_claim(self):
        self.observations["wan"]["status"] = "critical"
        self.assertIs(
            self.report()["root_cause_confirmed"], False
        )
        self.assertIs(
            self.node_report("website")["root_cause_confirmed"],
            False,
        )

    def test_strict_json(self):
        json.dumps(self.report(), allow_nan=False)
        json.dumps(self.graph.export(), allow_nan=False)

    def test_deterministic(self):
        self.assertEqual(self.report(), self.report())

    def test_input_not_modified(self):
        before = copy.deepcopy(self.observations)
        self.report()
        self.assertEqual(before, self.observations)

    def test_invalid_observations(self):
        with self.assertRaises(ValueError):
            analyze_impact(self.graph, None)


if __name__ == "__main__":
    unittest.main()

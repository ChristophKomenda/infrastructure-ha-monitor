"""Bounded logical dependency graph and advisory impact analysis."""

import re
from collections import defaultdict, deque


MAX_NODES = 512
MAX_EDGES = 4096

STATUSES = {
    "healthy",
    "degraded",
    "critical",
    "pending",
    "unknown",
}

AFFECTED = {"degraded", "critical"}


def valid_id(value):
    return (
        isinstance(value, str)
        and re.fullmatch(
            r"[a-zA-Z0-9_.:-]{1,128}", value
        ) is not None
    )


class DependencyGraph:
    """Edges point from a prerequisite to its dependent."""

    def __init__(self, nodes, edges):

        if not isinstance(nodes, (list, tuple)):
            raise ValueError("Invalid nodes")

        if not 1 <= len(nodes) <= MAX_NODES:
            raise ValueError("Invalid node count")

        if not all(valid_id(node) for node in nodes):
            raise ValueError("Invalid node identity")

        if len(set(nodes)) != len(nodes):
            raise ValueError("Duplicate nodes")

        if not isinstance(edges, (list, tuple)):
            raise ValueError("Invalid edges")

        if len(edges) > MAX_EDGES:
            raise ValueError("Too many edges")

        self.nodes = tuple(sorted(nodes))

        self._children = defaultdict(set)
        self._parents = defaultdict(set)

        known = set(self.nodes)
        unique_edges = set()

        for edge in edges:

            if (
                not isinstance(edge, (list, tuple))
                or len(edge) != 2
            ):
                raise ValueError("Invalid edge")

            parent, child = edge

            if not valid_id(parent) or not valid_id(child):
                raise ValueError("Invalid edge identity")

            if parent not in known or child not in known:
                raise ValueError("Unknown dependency node")

            if parent == child:
                raise ValueError("Self dependency")

            if (parent, child) in unique_edges:
                raise ValueError("Duplicate dependency")

            unique_edges.add((parent, child))

            self._children[parent].add(child)
            self._parents[child].add(parent)

        self.edges = tuple(sorted(unique_edges))

        self._validate_acyclic()

    @classmethod
    def from_config(cls, config):

        if not isinstance(config, dict):
            raise ValueError("Invalid graph configuration")

        return cls(
            config.get("nodes"),
            config.get("edges"),
        )

    def _validate_acyclic(self):

        indegree = {
            node: len(self._parents[node])
            for node in self.nodes
        }

        queue = deque(
            node for node in self.nodes
            if indegree[node] == 0
        )

        visited = 0

        while queue:

            node = queue.popleft()
            visited += 1

            for child in sorted(self._children[node]):

                indegree[child] -= 1

                if indegree[child] == 0:
                    queue.append(child)

        if visited != len(self.nodes):
            raise ValueError("Cyclic dependencies")

    def _walk(self, node, adjacency):

        if not valid_id(node) or node not in self.nodes:
            raise ValueError("Unknown graph node")

        seen = set()
        queue = deque(sorted(adjacency[node]))

        while queue:

            current = queue.popleft()

            if current in seen:
                continue

            seen.add(current)

            queue.extend(
                child
                for child in sorted(adjacency[current])
                if child not in seen
            )

        return sorted(seen)

    def downstream(self, node):
        return self._walk(node, self._children)

    def upstream(self, node):
        return self._walk(node, self._parents)

    def path(self, start, target):
        """Return one deterministic shortest dependency path."""

        for node in (start, target):
            if not valid_id(node) or node not in self.nodes:
                raise ValueError("Unknown graph node")

        queue = deque([start])
        previous = {start: None}

        while queue:

            current = queue.popleft()

            if current == target:

                result = []

                while current is not None:
                    result.append(current)
                    current = previous[current]

                return list(reversed(result))

            for child in sorted(self._children[current]):

                if child not in previous:
                    previous[child] = current
                    queue.append(child)

        return []

    def export(self):

        return {
            "schema_version": 1,
            "nodes": list(self.nodes),
            "edges": [
                {
                    "prerequisite": parent,
                    "dependent": child,
                }
                for parent, child in self.edges
            ],
            "topology_type": "configured_logical",
            "physical_topology_verified": False,
        }


def observed_status(observation):
    """Only explicitly fresh observations contribute status."""

    if not isinstance(observation, dict):
        return "unknown"

    if observation.get("fresh") is not True:
        return "unknown"

    status = observation.get("status")

    if isinstance(status, str) and status in STATUSES:
        return status

    return "unknown"


def analyze_impact(graph, observations):
    """Report possible dependency impact without changing status."""

    if not isinstance(graph, DependencyGraph):
        raise ValueError("Invalid dependency graph")

    if not isinstance(observations, dict):
        raise ValueError("Invalid observations")

    statuses = {
        node: observed_status(observations.get(node))
        for node in graph.nodes
    }

    affected = sorted(
        node for node, status in statuses.items()
        if status in AFFECTED
    )

    impacts = defaultdict(set)

    for node in affected:

        for dependent in graph.downstream(node):
            impacts[dependent].add(node)

    reports = []

    for node in graph.nodes:

        status = statuses[node]
        upstream = sorted(impacts[node])

        reports.append({
            "node_id": node,
            "observed_status": status,
            "observed_problem": status in AFFECTED,
            "possible_dependency_impact": bool(upstream),
            "affected_dependencies": upstream,
            "root_cause_confirmed": False,
        })

    known_count = sum(
        status in ("healthy", "degraded", "critical")
        for status in statuses.values()
    )

    return {
        "schema_version": 1,
        "topology_type": "configured_logical",
        "configured_nodes": len(graph.nodes),
        "known_nodes": known_count,
        "coverage_percent": round(
            known_count / len(graph.nodes) * 100, 2
        ),
        "observed_problem_nodes": affected,
        "potentially_impacted_nodes": sorted(
            node for node in impacts if impacts[node]
        ),
        "nodes": reports,
        "root_cause_confirmed": False,
        "limitations": [
            "Dependencies are explicitly configured.",
            "Possible impact is not an observed failure.",
            "Shared dependencies do not prove root cause.",
            "Observation freshness must be validated upstream.",
        ],
    }

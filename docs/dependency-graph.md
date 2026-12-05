# Configurable Dependency Graph

Experimental internal logical topology and advisory
dependency impact analysis.

## Configuration example

    {
      "nodes": ["wan", "gateway", "server", "website"],
      "edges": [
        ["wan", "gateway"],
        ["gateway", "server"],
        ["server", "website"]
      ]
    }

Edges point from prerequisites to dependents.

## Validation

- Unique, bounded node identities.
- Known dependency endpoints.
- No duplicate edges.
- No self dependencies.
- No dependency cycles.
- Maximum 512 nodes and 4096 edges.

## Diagnostic semantics

Observed status remains independent of potential impact.

A healthy dependent can have a degraded upstream
dependency without being classified as failed.

Only explicitly fresh observations contribute to
observed problem classification. The future runtime
adapter must independently validate timestamps and
provider availability before calling this engine.

Graph coverage represents known current observations,
not historical uptime.

## Compatibility

This is an isolated graph foundation.

No runtime configuration or MQTT publication yet.
Existing correlation rules and entity IDs are unchanged.

The graph does not discover physical network topology,
implement redundant dependency groups or perform
automatic remediation.

No shared SDK or additional runtime dependency.

## Optional runtime integration

Linux correlation deployments can explicitly enable
the dependency graph through config.json.

Example dependency_graph settings:

    {
      "enabled": true,
      "nodes": ["gateway", "server", "website"],
      "edges": [
        ["gateway", "server"],
        ["server", "website"]
      ],
      "host_bindings": {
        "server": "primary"
      }
    }

Bindings reference explicitly configured monitoring hosts.

Each host can bind to one logical graph node.
Unbound graph nodes remain unknown.

The graph is disabled by default.

Invalid enabled configuration fails at startup.

## MQTT topology contract

    infrastructure_monitor/correlation/topology/v1

Schema version 1, QoS 1, non-retained.

Reports include logical topology, observed states,
source timestamps, current observation coverage
and advisory downstream impact.

Consumers must independently check report timestamps
and correlation service availability.

The report size is limited to 1 MiB.

Potential dependency impact does not change observed
host status or existing incident statistics.

The initial runtime supports host snapshots only.
External providers and service-specific bindings
remain future work.

No physical topology discovery, automatic remediation
or new Home Assistant discovery entities.

Native HAOS configuration remains unchanged.

Live broker validation remains pending.

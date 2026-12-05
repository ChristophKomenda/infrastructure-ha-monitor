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

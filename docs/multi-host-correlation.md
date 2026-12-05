# Multi-Host Correlation Foundation

Experimental internal correlation engine for two to
128 explicitly configured monitoring hosts.

## Design

- Preserve existing two-host classification rules.
- Evaluate individual host observations.
- Group time-aligned shared symptoms.
- Report current host measurement coverage.
- Preserve unknown and missing measurements.
- Never claim confirmed physical root causes.

## Observation requirements

Each source requires:

- Valid snapshot schema and node identity.
- Online agent availability.
- Fresh observation timestamp.
- Valid network and TCP probe measurements.

Multi-host healthy classifications require complete,
time-aligned known host observations.

Coverage describes current usable host observations,
not historical availability or uptime.

## Compatibility

This foundation is not yet connected to the running
MQTT correlation service.

Production correlation still requires exactly two hosts.

Existing MQTT discovery identifiers, configuration,
incident history and database schemas remain unchanged.

## Next steps

- Multi-host runtime configuration.
- Dynamic source subscription handling.
- Compatible incident confirmation semantics.
- Diagnostics contract integration.
- Isolated MQTT broker validation.
- Configurable logical dependency graph.

No automatic remediation or topology discovery.

## Experimental runtime integration

Linux correlation deployments can explicitly select
the multi-host engine.

Example config.json fields:

    "correlation_mode": "multi_host",
    "correlation_nodes": [
      "primary",
      "secondary",
      "third-host"
    ]

The default correlation_mode remains legacy.

Multi-host mode maintains a separate SQLite history
for each ordered configured host group.

Existing two-host history is not migrated or deleted.

The first two nodes retain their primary and secondary
roles for existing compatibility sensors.

Existing correlation MQTT topics and entity IDs
remain unchanged. Do not run multiple engines using
the same broker namespace.

The retained correlation snapshot contains an
additional multi_host object in multi-host mode.

Changing the configured group changes the history
file. Existing dashboard entities retain their IDs,
but their statistical scope changes.

Native HAOS configuration remains two-host only.
Service-level MQTT runtime testing is still pending.

The multi-host foundation does not yet reproduce
all detailed two-host application diagnostics.

No automatic remediation is performed.

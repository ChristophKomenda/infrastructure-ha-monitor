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

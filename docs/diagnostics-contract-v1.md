# Diagnostics Contract v1

An additive, versioned JSON diagnostic report intended
for independent infrastructure diagnostics consumers.

## Transport

MQTT topic:

    infrastructure_monitor/correlation/diagnostics/v1

QoS 1, non-retained observations.

Existing correlation snapshots and MQTT discovery
identifiers remain unchanged.

Service availability:

    infrastructure_monitor/correlation/availability

Consumers must independently validate timestamps
and service availability.

## Required fields

- schema_version: integer, currently 1.
- provider: stable application identifier.
- source_id: provider-scoped diagnostic source.
- domain: diagnostic domain.
- observed_at: oldest contributing fresh observation.
- generated_at: report creation timestamp.
- status: healthy, degraded, critical, pending or unknown.
- diagnosis: machine-readable classification.
- confirmation: classification confirmation state.
- fresh: whether required observations are current.
- evidence: allowlisted source observations.
- recommendations: advisory next steps.
- root_cause_confirmed: false.
- limitations: interpretation boundaries.

Timestamps are Unix seconds in UTC.
Missing observation timestamps are represented as null.

## Freshness and confirmation

Required source observations must be fresh, valid,
available, distinct and temporally aligned.

Pending classifications are not healthy confirmations.

Unknown measurements must not be interpreted as
successful or failed probes.

Consumers must not treat a delayed message as current
merely because its original fresh field was true.

## Compatibility

This is the initial producer implementation of a
proposed cross-project contract.

Powerline2MQTT and Infrastructure NOC do not yet
implement this common format.

Provider-specific evidence structures remain
independent.

No shared SDK or additional runtime dependency
is required.

## Security

Use authenticated MQTT connections and restrictive ACLs.

This contract does not authenticate the publisher.

Node identifiers and measurement evidence may reveal
infrastructure details.

No network control or automatic remediation is performed.

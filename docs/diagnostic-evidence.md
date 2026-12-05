# Structured Diagnostic Evidence

The existing correlation MQTT snapshot now includes
an additive diagnostic_evidence object.

MQTT topic:

    infrastructure_monitor/correlation/snapshot

Existing snapshot fields and Home Assistant entity
identifiers remain unchanged.

## Evidence schema version 1

- Source identity.
- Existing status and diagnosis.
- Raw classification.
- Confirmation state.
- Per-source timestamps and freshness.
- Snapshot alignment.
- Selected network measurements.
- Advisory recommendations.
- Explicit root-cause uncertainty.

## Measurement semantics

Boolean measurements preserve unknown values as null.

Stale, offline or invalid sources do not contribute
current measurement evidence.

Measurements represent configured probes and do not
establish physical network topology.

## Confirmation

A confirmed classification means the existing
classification and its raw observation agree.

It does not prove the physical root cause.

Pending and transitioning classifications remain
explicitly distinguishable.

## Privacy and security

Only allowlisted measurement fields are exported.

Node identifiers and observation timestamps are
included. Use restrictive MQTT permissions.

The evidence is part of the existing retained
correlation snapshot. Consumers must independently
check its timestamp and service availability.

No automatic remediation is performed.

This internal schema is a foundation for a future
cross-project diagnostic contract.

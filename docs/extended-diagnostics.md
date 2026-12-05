# Extended Multi-Host Diagnostic Evidence

Supplemental evidence derived from existing monitoring
agent snapshots.

Supported categories:

- Docker container observations.
- HTTP webservices.
- Cloudflare tunnels.
- Filesystem capacity and mount state.
- TLS certificate observations.
- Hardware health and resource pressure.
- Current host firmware warnings.

## Freshness

A fresh host snapshot does not establish freshness
of every cached extended measurement.

Supplemental reports explicitly use unverified
measurement freshness and advisory-only semantics.

They do not change the existing incident classification,
confirmation state or historical availability statistics.

## Initial advisory thresholds

- Filesystem usage: warning at 85%, critical at 95%.
- TLS remaining validity: warning at 14 days or fewer.
- Hardware pressure: warning at 20% or higher.

These are initial heuristic thresholds, not universal
hardware or service limits.

Restart counts are observations, not proof of an
active restart loop.

Historical hardware flags do not indicate a current
firmware warning.

## Compatibility

Evidence is added to host entries within the existing
multi_host report.

Legacy correlation classification remains unchanged.

The normalized diagnostics contract is not extended
with these provider-specific fields yet.

Only selected measurement fields are exported.
Source names can reveal infrastructure information.

No additional dependencies, active probes,
automatic remediation or physical topology discovery.

Live MQTT validation remains pending.

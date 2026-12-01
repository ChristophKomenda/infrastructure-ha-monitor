# Network Resilience

Optional read-only monitoring for
linux-dual-wan-failover.

Independently hardware-validated upstream versions:

| Version | Validation |
| --- | --- |
| v0.15.0 | Physical failover, failback and reboot |
| v0.15.1 | Physical failover and failback |
| v0.15.2 | Prometheus export and live monitoring |
| v0.15.3 | Simulated outage, failback and HA duration reporting |

Infrastructure HA Monitor v1.1.0 requires no source
code changes for the tested v0.15.3 deployment.

These results describe the tested environment,
not a guarantee of compatibility with every
configuration or future release.

Upstream:
https://github.com/fidpa/linux-dual-wan-failover

## Architecture

Linux Dual WAN Failover remains responsible for
routing decisions and network recovery.

Infrastructure HA Monitor reads shared WAN state
and publishes diagnostics using MQTT Discovery.

No routing commands are executed.
No upstream state files are modified.

### Upstream compatibility contract

The upstream WAN state files and collector SQLite
schema are internal coordination interfaces.

They may change without notice. This project
maintains its own compatibility checks and does
not require upstream to preserve these interfaces.

There is no claim of official upstream integration
support or endorsement.

## Configuration

Add the following section to config.json:

    "network_resilience": {
        "enabled": true,
        "state_dir": "/run/linux-dual-wan-failover/wan-state",
        "max_age": 120
    }

The monitoring agent requires read access to the
shared WAN state directory and its files.

The module is disabled by default.

## Data sources

- connection_metrics
- active_wan
- last_failover_id

Default directory:

    /run/linux-dual-wan-failover/wan-state

## Diagnostics

| Sensor | Description |
| --- | --- |
| Status | Snapshot validity |
| Active Interface | Active WAN interface |
| WAN Role | Primary or backup |
| Primary Interface | Primary WAN |
| Backup Interface | Backup WAN |
| Primary Score | Connection score |
| Backup Score | Connection score |
| Primary Failures | Failure counter |
| Backup Failures | Failure counter |
| Primary Recoveries | Recovery counter |
| Backup Recoveries | Recovery counter |
| Metrics Age | Snapshot age in seconds |
| Last Failover ID | Event correlation ID |

## Status values

- online
- unavailable
- stale
- invalid
- invalid_timestamp
- permission_denied
- unknown_wan

Connection scores are not measured availability.

Failure counters are not lifetime failover counts.

The online status describes snapshot validity,
not confirmed internet connectivity.

A missing or stale snapshot is reported explicitly.

## Platform support

Linux host agents with access to the shared state
directory are the initial target.

For HAOS, use an external Linux monitoring agent
publishing to the existing MQTT broker.

## Security

The module operates in read-only mode.

It does not:

- Modify routing tables.
- Change NetworkManager profiles.
- Restart system services.
- Modify upstream state files.
- Require root privileges for collection.

File access permissions must be configured
appropriately by the administrator.

## Planned extensions

- Additional compatibility regression tests
- Optional gateway-level WAN monitoring
- Multi-layer network resilience correlation
- Additional deployment and recovery validation
- Native HAOS runtime validation

Gateway monitoring and multi-layer correlation
are future ideas, not implemented features.

## Credits

Linux Dual WAN Failover is maintained by fidpa.

This integration builds on the upstream project's
shared WAN state architecture.

## Historical Network Analytics

Enable optional SQLite monitoring in config.json:

    "network_resilience_history": {
        "enabled": true,
        "max_age": 180
    }

Historical monitoring opens the collector database
in SQLite read-only mode.

It provides:

- Recorded failover and failback counts
- Last recorded event timestamps
- Reported switching duration
- WAN latency and packet loss
- Jitter and gateway reachability
- WAN quality scores
- DNS resolver performance
- DNS failure and timeout metrics
- Measurement freshness

Missing and stale measurements are not interpreted
as zero.

Known upstream timeout sentinel values are excluded
from latency readings.

DNS timestamps are interpreted as UTC. WAN quality
timestamps use the collector host's local timezone.
Run the reader in the same timezone as the collector.

Recorded event counts describe the available database
history, not guaranteed lifetime event totals.

An empty WAN-quality table does not mean zero latency.
Database accessibility depends on local filesystem
and SQLite permissions.

## Secure SQLite Snapshot Exporter

For installations where the monitoring user cannot
open the upstream WAL database, use the optional
snapshot exporter.

Components:

- scripts/export_failover_snapshot.py
- systemd/infrastructure-ha-network-export.service
- systemd/infrastructure-ha-network-export.timer

The exporter runs under the existing failover
collector account, creates a consistent SQLite
backup and atomically replaces the monitoring copy.

Snapshot location:

    /var/lib/infrastructure-ha-network/failover-events.db

Recommended configuration:

    "network_resilience_history": {
        "enabled": true,
        "database": "/var/lib/infrastructure-ha-network/failover-events.db",
        "max_age": 180,
        "max_snapshot_age": 120
    }

The timer refreshes the snapshot periodically.

If the snapshot becomes stale, historical metrics
are cleared and the database status indicates
stale_snapshot.

The monitoring agent requires no write permission
to the original database or exported snapshot.

The supplied exporter is intended for trusted local
Linux installations. Its snapshots are locally
readable; review permissions for multi-user hosts.


<!-- hardware-validation-20261128 -->

## Real-world hardware validation

Validated on November 28, 2026.

### Environment

- Raspberry Pi 5
- Debian 13 ARM64
- Home Assistant Container
- MQTT discovery
- linux-dual-wan-failover v0.15.0
- Ethernet via powerline as primary WAN
- iPhone hotspot as backup WAN

### Results

- 53 Network Resilience entities registered
- 112 automated tests passed
- Python 3.11, 3.12 and 3.13 CI passed
- Two physical failover events
- Two automatic failback events
- Complete uninterrupted failover/failback cycle
- Successful full Raspberry Pi reboot
- Persistent SQLite event history
- Automatic MQTT reconnection
- Automatic SQLite snapshot exports
- Zero failed systemd units

The final uninterrupted cycle confirmed the
180-second anti-flapping policy, with automatic
failback after 184 seconds on the backup WAN.

### Upstream fixes and remaining limitations

The original v0.15.0 validation identified several
upstream limitations. Subsequent reports and
maintainer fixes improved these behaviors.

| Issue | Upstream fix | Validation |
| --- | --- | --- |
| [#5: Prometheus export](https://github.com/fidpa/linux-dual-wan-failover/issues/5) | v0.15.2 | Export and E2E scoring confirmed |
| [#6: Incorrect DHCP routes](https://github.com/fidpa/linux-dual-wan-failover/issues/6) | v0.15.3 | Not reproduced in simulated regression |
| [#7: Switch duration](https://github.com/fidpa/linux-dual-wan-failover/issues/7) | v0.15.3 | Both switch directions confirmed |

Remaining considerations:

- Transient same-metric duplicate routes were
  observed during switching and removed by
  route-guardian.
- An explicit DHCP lease renewal was not forced
  during the v0.15.3 regression test.
- Historical events recorded before v0.15.3 may
  still contain missing durations and generic reasons.
- Events outside the upstream state freshness window
  may still have missing duration measurements.
- The transient event identifier resets on reboot.
- Critical packet loss stability-window edge cases
  require separate targeted validation.
- Native HAOS runtime validation remains pending.

Unavailable measurements are exposed as unknown
rather than fabricated values.

The monitoring extension is read-only and does
not modify routing or control failover decisions.

Hardware validation covers the external Linux
agent with Home Assistant Container. Native HAOS
runtime validation remains separate.

<!-- hardware-validation-v0153-20261128 -->

## v0.15.3 regression and end-to-end validation

Validated on November 28, 2026.

### Environment

- Raspberry Pi 5
- Debian 13 ARM64
- Infrastructure HA Monitor v1.1.0
- linux-dual-wan-failover v0.15.3
- Upstream release commit bb5344a
- NetworkManager
- Primary interface eth0
- Backup interface wlan0 via iPhone hotspot
- Home Assistant Container
- MQTT Discovery
- SQLite snapshot exporter

### Test method

A temporary nftables ruleset blocked external
traffic over the primary interface for 120 seconds.

The physical Ethernet link, local IPv4 subnet
access and DHCP traffic remained available.

An independent systemd safety timer was configured
to remove the temporary ruleset.

The test did not require a reboot or restart
of the failover services.

The temporary firewall was removed successfully.

### Observed timeline

All times are CET on November 28, 2026.

| Event | Time |
| --- | --- |
| Simulated primary outage | 22:22:42 |
| Primary degradation detected | 22:22:56 |
| Automatic failover | 22:23:26 |
| Same-metric duplicate cleanup | 22:23:58 |
| Primary connectivity restored | 22:24:42 |
| Primary stability window started | 22:24:46 |
| Automatic failback | 22:27:01 |
| Final duplicate cleanup | 22:27:35 |

The system remained on the backup WAN for
215 seconds. Primary stability was confirmed
for 135 seconds before automatic failback.

### Routing regression

During backup operation:

- WLAN retained metric 200.
- Ethernet DHCP route used metric 500.
- No incorrect metric-50 route reappeared.
- Temporary same-metric duplicates were cleaned up.

After failback:

- Ethernet returned to metric 50.
- WLAN retained metric 200.
- Stored NetworkManager metric was 50.
- Effective traffic returned to eth0.

The v0.15.1 physical test observed four incorrect
route occurrences with a combined route lifetime
of approximately 15.26 seconds.

The v0.15.3 simulated test observed none.

The two test methods differ. This is positive
regression evidence, not proof that every physical
failure or DHCP renewal scenario is resolved.

### Recorded switch events

| Event | Database ID | Duration | Reason |
| --- | ---: | ---: | --- |
| Failover | 9 | 226 ms | critical_packet_loss |
| Failback | 10 | 214 ms | failback |

Both events occurred in the same uninterrupted
orchestrator process, with zero automatic restarts.

Execution durations measure the upstream routing
operation, not the entire connectivity outage.

### Prometheus and scoring validation

Both WAN quality and DNS performance textfiles
continued to be exported.

The orchestrator logged an E2E penalty of 25
points for the degraded primary WAN, confirming
that wan_quality.prom was consumed by its scoring.

The failback duration was exported as:

    failover_actual_duration_milliseconds{event_type="failback",from="wlan0",to="eth0"} 214

### Home Assistant end-to-end validation

The existing Infrastructure HA Monitor v1.1.0
successfully read the updated SQLite data without
requiring code changes.

| Measurement | Observed value |
| --- | --- |
| Active interface | eth0 |
| WAN role | primary |
| Database status | online |
| Last switch duration | 214 ms |
| Recorded failovers | 5 |
| Recorded failbacks | 5 |
| Registered entities | 53 |
| Populated states | 51 |
| Unknown states | 2 |
| Unavailable states | 0 |
| Snapshot age | 17.9 s |
| Live metrics age | 7.5 s |
| Summary rows | 337 |
| WAN quality rows | 509 |
| DNS rows | 439 |

The two unknown states were ISP-specific DNS
resolver measurements.

The last switch duration was exposed through:

    sensor.ha_pi_network_resilience_history_last_switch_duration

### Validated data flow

    linux-dual-wan-failover
             |
       SQLite collector
             |
     Atomic SQLite snapshot
             |
    Infrastructure HA Monitor
             |
        MQTT broker
             |
       Home Assistant

All four upstream services and both downstream
monitoring components remained active.

No failed systemd units were reported.

### Upstream references

- [v0.15.2 release](https://github.com/fidpa/linux-dual-wan-failover/releases/tag/v0.15.2)
- [v0.15.3 release](https://github.com/fidpa/linux-dual-wan-failover/releases/tag/v0.15.3)
- [Prometheus regression report](https://github.com/fidpa/linux-dual-wan-failover/issues/5)
- [DHCP routing regression report](https://github.com/fidpa/linux-dual-wan-failover/issues/6)
- [Switch duration regression report](https://github.com/fidpa/linux-dual-wan-failover/issues/7)

Thanks to fidpa for investigating the upstream
reports and implementing the corrections.

## Official WAN REST API

External Linux agents can opt into the documented local API:

    {
      "network_resilience": {
        "enabled": true,
        "provider": "official",
        "max_age": 120
      }
    }

The Web-UI must run on the same host at 127.0.0.1:8091.
The collector uses GET requests only. Proxies and redirects
are disabled. Existing sensor field names are preserved.
The legacy provider remains the default.

Unknown scores and counters remain unknown.
There is no automatic fallback to private runtime files.

## Documented Prometheus WAN metrics

Optional configuration:

    {
      "wan_prometheus": {
        "enabled": true,
        "max_age": 180
      }
    }

Reads wan_quality.prom and dns_performance.prom.
Interface roles come from the local REST API.
Quality scores are distinct from orchestrator scores.

Missing, duplicate, stale and invalid samples remain
unknown. Missing backup measurements do not prove an
outage. Intended for external Linux agents.

Upstream reference:

https://github.com/fidpa/linux-dual-wan-failover/blob/main/docs/reference/metrics.md

## Official history API and SLA

Optional configuration:

    {
      "wan_history_api": {
        "enabled": true
      }
    }

Statistics cover the returned 30-day history, limited to
5000 events. The window limit indicator identifies
potential truncation.

The route-change SLA is 5000 milliseconds.
Exactly 5000 passes; 5001 violates the SLA.
Unknown durations are excluded from compliance calculations.

Route-change execution time is not total outage duration.

## Provider reliability

The official provider health device reports API status,
freshness and source ages separately from WAN connectivity.

Old or future API timestamps are rejected when supplied.
Incomplete HTTP responses degrade to unavailable.

Legacy provider defaults and live sensor fields are retained.
An API outage does not prove an internet outage.

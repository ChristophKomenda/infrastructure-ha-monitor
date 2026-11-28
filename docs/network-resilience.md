# Network Resilience

Optional read-only monitoring for
linux-dual-wan-failover v0.15.0.

Upstream:
https://github.com/fidpa/linux-dual-wan-failover

## Architecture

Linux Dual WAN Failover remains responsible for
routing decisions and network recovery.

Infrastructure HA Monitor reads shared WAN state
and publishes diagnostics using MQTT Discovery.

No routing commands are executed.
No upstream state files are modified.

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

- Read-only SQLite historical metrics
- WAN latency and packet loss
- Failover event history
- Home Assistant dashboard examples
- Physical failover and failback validation
- HAOS packaging validation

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

### Known upstream limitations

- Intermittent duplicate DHCP default routes may
  temporarily affect effective routing.
- SQLite event reasons may be generic.
- Actual switch duration may be unavailable.
- The transient event identifier resets on reboot.
- Optional Prometheus exports may report errors.
- Stability window handling during critical packet
  loss requires further upstream investigation.

Unavailable measurements are exposed as unknown
rather than fabricated values.

The monitoring extension is read-only and does
not modify routing or control failover decisions.

Hardware validation covers the external Linux
agent with Home Assistant Container. Native HAOS
runtime validation remains separate.

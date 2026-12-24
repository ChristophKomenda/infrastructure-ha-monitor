# Infrastructure HA Monitor Companion

Stable native Home Assistant integration (v1.5.1) for existing
Infrastructure HA Monitor agents. Local brand icons and logos are
included in the integration's `brand/` directory.

## Architecture

Linux agents and the correlation engine remain independent.
Existing MQTT Discovery entities remain unchanged.

The companion reads registered MQTT snapshot entities
and exposes one additional connectivity watchdog per agent.
It does not run an agent or require separate MQTT credentials.

## Installation and setup

1. Install and configure an [Infrastructure HA Monitor agent](../README.md#installation).
2. Enable the MQTT integration in Home Assistant and confirm the agent's
   version-1 MQTT snapshot entity is available.
3. Open HACS (Marketplace in Home Assistant 2026.11 and newer).
4. Search for **Infrastructure HA Monitor**. If it is not listed, open the
   three-dot menu, choose **Custom repositories**, add
   `https://github.com/ChristophKomenda/infrastructure-ha-monitor`
   with category **Integration**, and search again.
5. Select **Download**, confirm the latest stable release, and restart
   Home Assistant.
6. Go to **Settings → Devices & services → Add integration** and select
   **Infrastructure HA Monitor**.
7. Enter the **Agent node ID** from the existing agent configuration
   (for example, `primary`) and **Maximum snapshot age (seconds)**.
   The default is 120 seconds; the supported range is 30–3600 seconds.
   Select an age that accommodates the agent's publishing interval.
8. Submit the configuration. Repeat for additional agents with distinct node IDs.

## Watchdog

The diagnostic **Agent watchdog** connectivity binary sensor checks the
existing MQTT snapshot every 10 seconds.

It validates the node ID, schema version, timestamp and
maximum allowed snapshot age.

Connected means fresh monitoring data is available. Disconnected means the
snapshot is missing, unavailable, stale or invalid; inspect the
`reason`, `snapshot_entity` and `max_age` attributes for details.

A connected watchdog does not mean that every monitored service is healthy.
Accurate host clocks are required.

## Privacy and security

No external cloud service, additional MQTT credentials
or privileged container access is required.

Diagnostics expose only selected watchdog metadata.

## Validation scope

The published v1.5.1 maintenance release builds on isolated Home Assistant
Container validation of installation, configuration, MQTT snapshot
monitoring, timeout/recovery and upgrade behavior using synthetic fixtures.

See the [v1.5.0 validation evidence](releases/v1.5.0.md) and
[v1.5.1 maintenance release](releases/v1.5.1.md).
This evidence does not establish exhaustive physical-agent or production
runtime compatibility. The separately versioned HAOS app remains experimental.

## Roadmap

- Agent discovery
- Version and capability diagnostics
- Optional NOC dashboard generator
- Native incident events and automation support
- Additional external HAOS and Container validation

# Infrastructure HA Monitor Companion

Experimental native Home Assistant integration for
existing Infrastructure HA Monitor agents.

## Architecture

Linux agents and the correlation engine remain independent.
Existing MQTT Discovery entities remain unchanged.

The companion reads registered MQTT snapshot entities
and exposes one additional connectivity watchdog per agent.

It does not require separate MQTT credentials.

## Installation

1. Install and configure an Infrastructure HA Monitor agent.
2. Enable MQTT in Home Assistant.
3. Add this repository to HACS as a custom Integration.
4. Install the integration and restart Home Assistant.
5. Add Infrastructure HA Monitor under Devices & Services.
6. Enter the existing agent node ID.
7. Repeat for additional agents.

The agent must provide the version 1 snapshot schema.
The initial companion targets Infrastructure HA Monitor v1.3.0.

## Watchdog

The connectivity watchdog checks the existing MQTT snapshot
every 10 seconds.

It validates the node ID, schema version, timestamp and
maximum allowed snapshot age.

An online watchdog means fresh monitoring data is available.
It does not mean that every monitored service is healthy.

The default maximum age is 120 seconds.
Adjust it to suit the agent's polling interval.

Accurate host clocks are required.

## Privacy and security

No external cloud service, additional MQTT credentials
or privileged container access is required.

Diagnostics expose only selected watchdog metadata.

## Validation status

Experimental companion integration.

Snapshot validation is covered by unit tests.
Home Assistant runtime, HACS installation and lifecycle
validation are required before a stable release.

Brand assets and default HACS repository submission are
not part of this initial implementation.

## Roadmap

- Agent discovery
- Version and capability diagnostics
- Optional NOC dashboard generator
- Native incident events and automation support
- External HAOS and Container validation

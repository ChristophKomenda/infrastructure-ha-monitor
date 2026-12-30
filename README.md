# Infrastructure HA Monitor — Distributed Intelligence for Home Assistant


**Stable Home Assistant integration (v1.5.3):** [Latest published release](https://github.com/ChristophKomenda/infrastructure-ha-monitor/releases/latest). Historical milestone and validation notes are linked below.

The HAOS application is versioned independently from the native Home Assistant integration.



**Observe. Correlate. Understand.**

Understand your infrastructure beyond individual measurements.

Connect independent monitoring agents, identify shared symptoms
and explore potential dependencies within Home Assistant.

A lightweight, local-first Python monitoring system for Linux,
Raspberry Pi, Docker, Cloudflare Tunnel and self-hosted
infrastructure using native MQTT Discovery.

[![Open in HACS / Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ChristophKomenda&repository=infrastructure-ha-monitor&category=integration)

**Infrastructure HA Monitor** is included in the [HACS default catalog](https://github.com/hacs/default/pull/15899). HACS installs the native companion for existing monitoring agents. A running external agent and Home Assistant MQTT are required.

[Native companion setup](#home-assistant-integration) · [Install a Linux agent](#installation) · [HAOS app (experimental)](#home-assistant-os-app)

[![CI](https://github.com/ChristophKomenda/infrastructure-ha-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/ChristophKomenda/infrastructure-ha-monitor/actions/workflows/ci.yml)
[![HACS & Hassfest](https://github.com/ChristophKomenda/infrastructure-ha-monitor/actions/workflows/hacs.yml/badge.svg?branch=main)](https://github.com/ChristophKomenda/infrastructure-ha-monitor/actions/workflows/hacs.yml)
[![Releases](https://img.shields.io/github/v/release/ChristophKomenda/infrastructure-ha-monitor?include_prereleases)](https://github.com/ChristophKomenda/infrastructure-ha-monitor/releases)

- **Observe:** Monitor hosts, Docker containers, webservices
  and network connectivity.
- **Correlate:** Compare independent observations and identify
  shared infrastructure symptoms.
- **Understand:** Explore structured evidence, potential
  dependency impact and actionable recommendations.

**Local by design. Evidence before conclusions.**

Historical development and validation evidence: [v1.5.0-rc.1](docs/releases/v1.5.0-rc.1.md) and [v1.5.0](docs/releases/v1.5.0.md). The independently versioned HAOS app remains experimental.

<!-- ux-guided-entry -->
## Choose your monitoring path

**See whether your server, Docker containers or network are having problems — from Home Assistant.**

- **Home Assistant integration:** [Install and configure the native companion](#home-assistant-integration).
- **Home Assistant OS:** [App instructions](#home-assistant-os-app).
- **Linux or Raspberry Pi:** [Requirements](#requirements) and [installation](#installation).
- **Multiple hosts:** Review [architecture](#architecture).
- **Already collecting metrics:** Explore [Infrastructure NOC](https://github.com/ChristophKomenda/infrastructure-noc).

**First success:** Verify fresh MQTT discovery entities. Review [limitations](#limitations) before interpreting incident classifications.

## Home Assistant integration

The stable native **Infrastructure HA Monitor** companion is installed
in Home Assistant for existing Linux monitoring agents. Enable the
Home Assistant MQTT integration and configure at least one external
agent first (see [Linux installation](#installation)). MQTT Discovery
continues to register all existing measurement entities automatically;
the native integration adds one agent connectivity watchdog per configured agent.

### Install and set up

1. Open HACS (Marketplace in Home Assistant 2026.11 and newer).
2. Search for **Infrastructure HA Monitor** and open the integration.
   If it is not listed, open the three-dot menu in HACS, choose **Custom
   repositories**, add `https://github.com/ChristophKomenda/infrastructure-ha-monitor`
   with category **Integration**, and search again.
3. Select **Download**, confirm the latest stable release, and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration** and select
   **Infrastructure HA Monitor**.
5. Enter the **Agent node ID** from the agent's configuration (for example,
   `primary`) and **Maximum snapshot age (seconds)**. The default is
   120 seconds (allowed range: 30–3600); choose a value that accommodates
   the agent's publishing interval.
6. Submit the form and repeat for each additional agent using its own node ID.

### Verify the agent watchdog

The diagnostic **Agent watchdog** connectivity binary sensor checks the
existing MQTT snapshot every 10 seconds. Connected means a fresh,
available version-1 snapshot with the configured node ID and a valid
timestamp was found. Disconnected means the snapshot is missing,
unavailable, stale or invalid; inspect the `reason`, `snapshot_entity`
and `max_age` attributes to troubleshoot. Keep host clocks synchronized.

A connected watchdog does **not** mean every monitored service is healthy.
The companion does not duplicate MQTT Discovery measurements, run the
Linux agents or require separate MQTT credentials.

Stable v1.5.2 includes local branding and the companion. Installation,
configuration, MQTT runtime and upgrade behavior were validated in an
isolated Home Assistant Container environment using synthetic snapshots.
This is not a claim of exhaustive physical-agent, production or HAOS app
validation. See the [companion guide](docs/HACS-COMPANION.md) and
[historical validation evidence](docs/releases/v1.5.0.md).

## Features

- Distributed monitoring agents
- Configurable two-host incident correlation
- Experimental multi-host correlation for 2–128 configured hosts
- Structured diagnostic evidence and advisory recommendations
- Versioned MQTT diagnostics contract
- Configurable logical dependency graphs
- Advisory downstream impact analysis
- Extended Docker, service and hardware evidence
- HTTP availability and response times
- Verified public HTTPS certificate monitoring
- Cloudflare Tunnel connections and redundancy
- Static and dynamic Cloudflare TCP endpoint probes
- DNS resolution monitoring
- ICMP latency and packet loss
- Linux network and conntrack diagnostics
- Optional dual-WAN resilience monitoring
- Historical WAN quality and DNS measurements
- Recorded failover and failback execution durations
- Raspberry Pi power and temperature diagnostics
- Host uptime and boot identification
- Persistent observed reboot counters
- Filesystem capacity and mount availability
- Docker restart and OOM diagnostics
- Persistent SQLite incident history
- MTTR, MTBF, uptime and measurement coverage
- MQTT authentication and optional verified TLS
- Home Assistant MQTT Discovery
- systemd installation and service management

## Architecture

    Primary monitoring agent ------+
                                    |
                                    v
                               MQTT Broker
                                    |
    Secondary monitoring agent ----+
                                    |
                                    v
                            Correlation Engine
                                    |
                           SQLite Incident History
                                    |
                                    v
                              Home Assistant

Agents collect measurements independently.

The default correlation engine compares fresh snapshots
from two configured hosts.

Experimental multi-host mode evaluates observations
from two to 128 explicitly configured monitoring hosts.

The engine classifies observed symptoms without claiming
a proven physical root cause.

Logical dependency graphs optionally describe potential
downstream impact without changing observed component status.

See [multi-host correlation](docs/multi-host-correlation.md),
[dependency graphs](docs/dependency-graph.md) and
[structured evidence](docs/diagnostic-evidence.md).

## Home Assistant OS app

[![Add repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FChristophKomenda%2Fhome-assistant-apps)

Install **Infrastructure HA Monitor** from the [Community Apps repository](https://github.com/ChristophKomenda/home-assistant-apps). The experimental app runs the correlation engine only; two external Linux agents remain required. Do not run two correlation engines against the same broker namespace. See [app setup](haos/DOCS.md). HAOS runtime validation is pending.

## Requirements

- Linux with systemd
- Python 3.11 or newer
- Python venv and pip
- curl, ping and getent
- MQTT broker
- Home Assistant with MQTT integration
- Docker access for optional container monitoring
- vcgencmd for optional Raspberry Pi diagnostics

## Installation

Clone the repository:

    git clone https://github.com/ChristophKomenda/infrastructure-ha-monitor.git
    cd infrastructure-ha-monitor

Create the local configuration:

    cp config.example.json config.json
    chmod 600 config.json
    nano config.json

Install a monitoring agent:

    bash scripts/manage.sh install agent

Install the correlation service on one host:

    bash scripts/manage.sh install correlation

To install both services on one host:

    bash scripts/manage.sh install both

Configure distinct node IDs on the two monitored hosts.
Set correlation_nodes to those same two IDs in the
correlation host configuration.

### Optional distributed intelligence

Existing deployments require no configuration changes.

For experimental multi-host correlation on Linux, configure
the following fields in config.json:

    "correlation_mode": "multi_host",
    "correlation_nodes": [
      "primary",
      "secondary",
      "third-host"
    ]

The default correlation_mode remains legacy.

Multi-host mode maintains separate history for each configured
host group. The first two hosts retain their compatibility roles.

To enable logical dependency analysis, follow the
[dependency graph configuration guide](docs/dependency-graph.md).

### First successful diagnostic report

1. Confirm that configured monitoring agents are online.
2. Verify fresh observations from the configured sources.
3. Review the correlation status and confirmation state.
4. Interpret recommendations together with the underlying evidence.

Unknown or stale observations must not be interpreted
as a confirmed healthy system.

### Diagnostics consumers

Versioned MQTT reports are published through:

    infrastructure_monitor/correlation/diagnostics/v1

Optional topology reports are published through:

    infrastructure_monitor/correlation/topology/v1

Both transports use non-retained observations.
Consumers must independently verify data freshness
and service availability.

See the [diagnostics contract](docs/diagnostics-contract-v1.md)
and [extended diagnostic evidence](docs/extended-diagnostics.md).

For infrastructure visualization, explore
[Infrastructure NOC](https://github.com/ChristophKomenda/infrastructure-noc).

## Security

Use a dedicated MQTT account and restrictive broker ACLs.
Do not expose an unauthenticated MQTT broker to the internet.

For TLS, configure mqtt.tls, the broker hostname and
the appropriate port. Optionally configure mqtt.tls_ca_file,
mqtt.tls_cert_file and mqtt.tls_key_file.

Certificate validation must remain enabled.

Docker access is highly privileged. Only grant it to a
trusted monitoring account when container checks are needed.

Never commit config.json, credentials or runtime databases.

## Updates

Back up configuration and runtime data first.

Fetch a trusted release and check out its version.
Then run:

    bash scripts/manage.sh update agent

Use correlation or both where appropriate.
The update command installs the checked-out source;
it does not automatically fetch new releases.

## Uninstallation

    bash scripts/manage.sh uninstall both

Configuration and SQLite history are preserved.
Retained MQTT Discovery entries must be removed separately
if the associated Home Assistant entities are no longer needed.

## Observability

Uptime measures the percentage of observed time
classified as healthy or degraded.

Coverage indicates how much of the requested time window
was actually observed.

MTTR is calculated from confirmed, recovered incidents.
MTBF is estimated from observed intervals between incidents.

Missing measurements are not proof of downtime.

Reboot counts track observed boot-ID changes after installation.
They do not reconstruct historical or unobserved reboots.

Dynamic Cloudflare endpoint checks and extended hardware
measurements provide supplemental diagnostic evidence.

## Limitations

- Legacy mode and native HAOS configuration support exactly two hosts.
- Experimental Linux multi-host mode accepts 2–128 hosts.
- Live synthetic MQTT validation covered two and three hosts.
- Maximum-scale performance has not yet been validated.
- Extended measurements may be cached and remain advisory.
- Logical topology is configured, not physically discovered.
- Potential dependency impact is not an observed component failure.
- Native HAOS installation and production upgrade validation remain pending.
- Only one correlation engine per MQTT namespace is supported.
- Public HTTPS checks inspect the served certificate,
  not a private origin certificate behind Cloudflare.
- Diagnosis is rule-based and does not prove root cause.
- Hardware checks depend on operating system support
  and available permissions.

## Tests

    python -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python -m unittest discover -s tests -v

## License

MIT

<!-- github-seo:begin -->

## Related projects

- [Pironman 5 Home Assistant Integration](https://github.com/ChristophKomenda/pironman5-homeassistant-container)
- [Powerline2MQTT — dLAN monitoring](https://github.com/ChristophKomenda/powerline2mqtt)
- [Bitcoin Pi Node — Raspberry Pi deployment](https://github.com/ChristophKomenda/bitcoin-pi-node)

## Frequently asked questions — quick answers

### How can I monitor Cloudflare Tunnel and Docker in Home Assistant?

This project collects infrastructure measurements on Linux hosts and publishes them using MQTT discovery. Consult the configuration and installation instructions for supported checks.

### What is cross-host incident correlation?

Monitoring agents collect independent measurements. The correlation engine compares fresh snapshots from configured hosts to help classify symptoms. It does not guarantee identification of the root cause.

<!-- github-seo:end -->


## Network Resilience

**Hardware-validated with linux-dual-wan-failover
v0.15.0, v0.15.1, v0.15.2 and v0.15.3.**

The external Linux monitoring agent integrates WAN
diagnostics and historical network measurements into
Home Assistant without controlling routing decisions.

Optional read-only monitoring for
[linux-dual-wan-failover](https://github.com/fidpa/linux-dual-wan-failover).

Expose active WAN, connection scores, failure counters,
snapshot freshness and failover correlation IDs through
the existing Home Assistant MQTT discovery architecture.

Features:

- Primary and backup WAN monitoring
- Dynamic active interface detection
- Connection quality scores
- Failure and recovery counters
- Snapshot freshness validation
- Failover event correlation
- Read-only operation
- Optional configuration
- No additional MQTT infrastructure
- Read-only SQLite event history
- Atomic SQLite snapshot export
- WAN latency, packet loss and jitter
- DNS performance monitoring
- Actual routing execution duration when available

### Latest hardware validation

Validated on November 28, 2026 using
Infrastructure HA Monitor v1.1.0 and
linux-dual-wan-failover v0.15.3.

| Measurement | Observed result |
| --- | ---: |
| Failover execution | 226 ms |
| Failback execution | 214 ms |
| Registered Home Assistant entities | 53 |
| Populated entity states | 51 |
| Unavailable entities | 0 |
| Recorded failovers | 5 |
| Recorded failbacks | 5 |
| Historical status, quality and DNS rows | 1,285 |

The execution duration does not include outage
detection time or the failback stability period.

The original incorrect DHCP route behavior was
not observed during the simulated v0.15.3
regression cycle.

The upstream state files and SQLite schema are
internal implementation details, not a stable
public API. Compatibility is independently
validated by this project and is not guaranteed
for future upstream versions.

See [Network Resilience documentation](docs/network-resilience.md).

### MQTT device hierarchy and sensor detail levels

Related infrastructure entities are grouped by their
monitoring target and linked to the node's Infrastructure
device. Monitoring agents support basic, standard and
advanced sensor detail levels.

See [MQTT device hierarchy](docs/mqtt-device-hierarchy.md)
for configuration and migration notes.

## Optional hardware health providers

Generic Linux and optional Pironman diagnostics supply normalized resource-pressure
and hardware evidence to incident correlation. See [setup and limitations](docs/hardware-health.md).

<!-- github-sponsors:begin -->

## Support open-source development

[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-GitHub-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/ChristophKomenda)

If you find this project useful, consider supporting its continued development, testing, documentation and maintenance.

[Become a GitHub Sponsor](https://github.com/sponsors/ChristophKomenda)

Sponsorship is voluntary and helps support sustainable,
local-first open-source development.

<!-- github-sponsors:end -->

# Home Assistant Marketplace Readiness

- Repository: ChristophKomenda/infrastructure-ha-monitor
- Integration domain: infrastructure_ha_monitor
- Companion version: 1.5.2
- Previous published maintenance release: [v1.5.1](releases/v1.5.1.md)
- HACS default catalog submission: [hacs/default#15899](https://github.com/hacs/default/pull/15899)

## Distribution and validation

The native companion is stable, with HACS metadata, a manifest and local brand assets. Refer to the [installation and setup guide](HACS-COMPANION.md) for Marketplace/HACS and custom repository installation.

Repository CI includes regression tests, HACS and Hassfest validation. Publication of a new release requires successful checks on its release commit.

Historical isolated installation, upgrade and MQTT failure/recovery evidence is recorded in [v1.5.0](releases/v1.5.0.md); the fixtures were synthetic and do not establish exhaustive production or HAOS runtime compatibility.

Default catalog inclusion is a separate maintainer review. External Linux agents remain required, and the independently versioned HAOS application is experimental. No new production deployment is part of this maintenance release.

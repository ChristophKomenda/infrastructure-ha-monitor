# Changelog

## [1.5.3] - 2026-12-27

### Fixed

- Report the actual installed software version in MQTT discovery instead of hard-coding `1.3.0` ([#18](https://github.com/ChristophKomenda/infrastructure-ha-monitor/issues/18), thanks to [@fidpa](https://github.com/fidpa); [#35](https://github.com/ChristophKomenda/infrastructure-ha-monitor/pull/35)).
- Derive the independent HAOS runtime version from the app configuration during the image build.
- Cover all discovery version fields and HAOS version generation with regression tests.
- Synchronize repository and native companion version metadata; preserve the independent experimental HAOS app version, MQTT identities and dependencies.

See the [v1.5.3 release notes](docs/releases/v1.5.3.md).

## [1.5.2] - 2026-12-24

### Documentation and maintenance

- Address HACS review feedback ([hacs/default#15899](https://github.com/hacs/default/pull/15899)).
- Describe the stable native integration, HACS/Marketplace installation, custom repository fallback and configuration flow.
- Explain agent node ID, maximum snapshot age and the connectivity watchdog's diagnostic meaning.
- Clarify bundled branding and the independent experimental HAOS app.
- Synchronize repository and native integration version metadata.
- Preserve historical validation evidence and existing runtime behavior, dependencies and HAOS app version.

See the [v1.5.2 release notes](docs/releases/v1.5.2.md).
Earlier stable maintenance notes: [v1.5.1](docs/releases/v1.5.1.md) and [v1.5.0](docs/releases/v1.5.0.md).

## [1.5.0-rc.1] - 2026-12-05

### Added

- Experimental multi-host correlation and runtime.
- Configurable logical dependency graphs.
- Advisory downstream dependency impact analysis.
- Structured per-source diagnostic evidence.
- Versioned MQTT diagnostics and topology reports.
- Supplemental Docker, webservice, tunnel, filesystem,
  TLS and hardware evidence.
- Explicit diagnostic confirmation and freshness semantics.

### Reliability and security

- Bounded MQTT snapshot payload validation.
- Duplicate JSON key and non-finite number rejection.
- Stale and future observation rejection.
- Older and duplicate snapshot protection.
- SQLite test connection lifecycle corrections.
- Independent test module execution.
- Separate multi-host group history databases.

### Compatibility

- Legacy two-host mode remains the default.
- Dependency graph functionality is disabled by default.
- Existing correlation MQTT discovery identifiers preserved.
- No new mandatory runtime dependencies.
- No migration of existing legacy incident history.
- Native HAOS configuration remains two-host only.
- Independent HAOS app version remains unchanged.

### Validation

- 459 regression tests passed.
- 275 additional tests compared with the development baseline.
- Isolated real MQTT broker validation passed.
- Two-host legacy and three-host multi-host scenarios passed.
- Duplicate snapshot confirmation protection passed.
- Diagnostic degradation and recovery passed.
- Offline source handling passed.
- All 27 correlation discovery identities preserved.
- Graceful service shutdown passed.
- Separate SQLite databases and integrity checks passed.
- Local HAOS container build and module smoke test passed.

### Release candidate limitations

- Production MQTT and Home Assistant registry validation pending.
- Long-term operation and broker reconnection validation pending.
- Native HAOS installation and upgrade validation pending.
- Maximum-host-count load testing pending.
- Cross-project diagnostics compatibility remains experimental.
- Supplemental measurements have unverified individual freshness.
- No automatic remediation or physical root-cause confirmation.


## [1.4.0-beta.2] - 2026-12-01

### Added

- Optional official local WAN REST API provider.
- WAN and DNS Prometheus quality metrics.
- Primary and backup interface mapping.
- Bounded 30-day failover history.
- Millisecond-accurate route-change SLA statistics.
- Independent provider health and freshness monitoring.
- 44 new WAN regression test methods.

### Compatibility

- Legacy live provider remains the default.
- Existing live sensor fields are retained.
- New quality and history collectors are opt-in.
- Unknown measurements remain unknown.
- Official providers target external Linux agents.
- HAOS application version remains unchanged.

### Beta limitations

- Production MQTT validation remains pending.
- Live Home Assistant entity validation remains pending.
- Route-change duration is not total outage duration.

## [1.3.0] - 2026-11-29

### Added

- Optional vendor-independent hardware health providers.
- Generic Linux provider using procfs.
- Optional Pironman provider using python-pironman 0.2.0.
- CPU, memory and I/O pressure monitoring.
- Normalized swap utilization.
- Current firmware warning diagnostics.
- Hardware health MQTT device grouping.
- Supplemental cross-host resource incident correlation.
- Eleven additional regression tests.

### Compatibility

- New providers disabled by default.
- No new mandatory dependencies.
- Existing node and entity identifiers preserved.
- Compatible with original and extended Pironman APIs.
- Unsupported measurements remain unknown.
- Existing network and application diagnoses retain precedence.
- HAOS source package synchronized.

### Validation

- 132 automated regression tests passed.
- Generic Linux live collection passed.
- Two physical Pironman devices validated.
- 14 MQTT discovery payloads validated.
- 14 MQTT state messages validated.
- Simulated resource and firmware incidents passed.
- Incident confirmation and recovery passed.

### Known limitations

- Hardware health providers remain experimental.
- Production Home Assistant entity validation is pending.
- Long-term production correlation validation is pending.
- PSI thresholds are initial diagnostic heuristics.
- Persistent vendor device identity is pending upstream agreement.
- The separate HAOS app version remains unchanged.


## [1.2.0] - 2026-11-29

### Added

- Hierarchical MQTT device grouping.
- Node-specific Infrastructure parent devices.
- Basic, Standard and Advanced sensor detail levels.
- MQTT diagnostic entity classification.
- Regression tests for device layout and entity identity.
- Device migration and configuration documentation.

### Improved

- Combined website and TLS monitoring.
- Combined Cloudflare tunnel and Docker diagnostics.
- Consolidated DNS and ICMP monitoring.
- Consolidated static and dynamic Cloudflare edges.
- Grouped network resilience and historical WAN metrics.
- Improved infrastructure device organization.

### Compatibility

- Existing entity unique IDs and MQTT topics preserved.
- Advanced detail level remains the default.
- Existing entity enablement remains user-controlled.
- HAOS agent source synchronized.
- Experimental HAOS correlation service unchanged.

### Validation

- 121 automated tests passed on both Raspberry Pi agents.
- Six GitHub CI checks passed.
- All three discovery detail levels simulated.
- Both production monitoring agents updated successfully.
- Secondary-agent device hierarchy verified in Home Assistant.

### Known limitations

- Diagnostic category presentation requires further validation.
- Existing entity enablement is not automatically changed.
- Final primary-agent registry layout requires verification.

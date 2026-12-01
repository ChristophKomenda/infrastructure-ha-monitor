# Changelog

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

# Changelog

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



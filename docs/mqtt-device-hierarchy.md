# MQTT Device Hierarchy

The monitor groups related MQTT entities into logical
Home Assistant devices while preserving existing unique
IDs, discovery topics and state topics.

## Device groups

- Infrastructure (parent device per node)
- Network: connectivity, DNS and ICMP
- Network Resilience: WAN status and history
- Cloudflare Edge: static and dynamic endpoints
- Individual tunnels with Docker diagnostics
- Individual websites with TLS diagnostics
- System Diagnostics: host and system metrics
- Individual filesystems

## Sensor detail levels

Set `sensor_detail_level` in the monitoring agent's
`config.json`:

```json
{
  "sensor_detail_level": "standard"
}
```

Merge this setting into the existing configuration.

Available values:

- `basic`: essential connectivity and health information
- `standard`: essential sensors and performance metrics
- `advanced`: all available entities (default)

All telemetry continues to be collected and published.

The selected level controls MQTT Discovery's
`enabled_by_default` property. It does not override
existing user-managed entity registry settings.

## Migration

Existing unique IDs and MQTT topics are preserved.
Home Assistant device associations may change.

Back up Home Assistant before upgrading. Existing device
automations and user-assigned areas should be checked
after migration.

No automatic deletion of legacy devices or retained MQTT
messages is performed.

## HAOS

The bundled agent source remains synchronized.
The experimental HAOS correlation service has a separate
configuration and is not changed by this feature.

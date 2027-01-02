# Optional hardware health providers

Disabled by default. Existing configurations and dependencies are unchanged.

For a Linux agent, add this section to the existing config.json object:

    "hardware_health": {"enabled": true, "provider": "linux"}

For a Pironman endpoint representing the same monitored host:

    "hardware_health": {"enabled": true, "provider": "pironman", "host": "192.0.2.10", "port": 34001}

The optional Pironman SDK requires Python 3.12 or newer; the core Linux
agent remains compatible with Python 3.11.
Install the optional SDK into the agent virtual environment with
`.venv/bin/python -m pip install -r requirements-pironman.txt`.
The SDK uses local HTTP; use trusted networks only. No control requests are made.
Keep node_id unchanged; provider selection does not change MQTT identity.
Do not configure a remote endpoint belonging to a different correlation node.

Both providers normalize CPU some, memory full and I/O full PSI avg60
(percent), swap usage (percent), and current firmware warning (where available).
Generic Linux reads procfs; it does not duplicate the existing vcgencmd checks.
Old APIs and unsupported readings leave values unknown, not zero.
Collection status indicates that some source data was obtained, not that every
metric is supported. Provider failure does not mark the host offline.
The agent polls every 30 seconds; existing snapshot freshness rules apply.
A current firmware warning or PSI >= 20% supplies supplemental degraded
 diagnostic evidence after existing network and application checks.
Swap usage alone does not trigger an incident. Historical flags do not trigger
incidents. These are heuristic symptoms, not proven root causes.

The seven MQTT fields use a Hardware Health device group and existing
 detail levels. Optional SDK installation is manual; HAOS correlation-only
package requires no SDK. To disable, set enabled false and restart the agent.
Remove retained MQTT discovery/state topics for this group if desired;
existing project cleanup limitations apply.

Persistent vendor device_uid is deliberately deferred until the upstream API
contract is stable. Live hardware and MQTT validation are pending.

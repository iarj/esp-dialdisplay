# Compatibility matrix

This matrix lists only combinations that have been validated. A version that is not listed is not supported, even if it might work.

| Integration | Home Assistant | Protocol | Schema | Templates | Display firmware |
|---|---|---|---|---|---|
| 0.2.0 | 2026.11.2 | 1.0 | 1.0 | Lights 1.1, Climate 2.0, Dehumidifier 2.0, Scene Launcher 1.0 | 2026-11-14_f3-mixed |

## How to read it

- **Integration** is the `version` in the integration manifest. Each release is tagged `v<version>`.
- **Protocol** and **Schema** are the message and manifest versions the display reports. They are independent of the integration version.
- **Templates** are the page template versions validated with this combination. The integration rejects a display that reports a template version it does not support.
- **Display firmware** is the firmware version the display reports to Home Assistant.

The Marketplace does not offer a release on a Home Assistant version older than the minimum declared in `hacs.json`.
ESP DialDisplay starts at version 0.2.0. Versions 0.1.0 to 0.1.2 are MaTouch Controller releases, listed in the matrix of `iarj/matouch-controller-HomeAssistant`; they do not apply to this integration.
A release with changed code does not inherit the rows of earlier versions. New rows are added when another combination is validated.

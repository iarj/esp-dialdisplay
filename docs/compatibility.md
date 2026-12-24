# Compatibility matrix

This matrix lists only combinations that have been validated: the integration was tested with a display running the listed firmware, on the listed Home Assistant version.
See [Validated and supported](#validated-and-supported) for Home Assistant versions that are not in the matrix.

| Integration | Home Assistant | Protocol | Schema | Templates | Display firmware |
|---|---|---|---|---|---|
| 0.5.0 | 2026.12.2 | 1.0 | 1.0 | Lights 2.1, Climate 2.1, Dehumidifier 2.1, Scene Launcher 1.0 | 2026-12-24_lc2-install |
| 0.4.0 | 2026.12.2 | 1.0 | 1.0 | Lights 2.0, Climate 2.1, Dehumidifier 2.1, Scene Launcher 1.0 | 2026-12-17_ot2b-mixed, 2026-12-17_ot2b-install |
| 0.3.0 | 2026.11.2 | 1.0 | 1.0 | Lights 1.1, Climate 2.1, Dehumidifier 2.1, Scene Launcher 1.0 | 2026-11-23_oc2-mixed, 2026-11-23_oc2-install |
| 0.2.0 | 2026.11.2 | 1.0 | 1.0 | Lights 1.1, Climate 2.0, Dehumidifier 2.0, Scene Launcher 1.0 | 2026-11-14_f3-mixed, 2026-11-14_f3-install |

## How to read it

- **Integration** is the `version` in the integration manifest. Each release is tagged `v<version>`.
- **Protocol** and **Schema** are the message and manifest versions the display reports. They are independent of the integration version.
- **Templates** are the page template versions validated with this combination. The integration rejects a display that reports a template version it does not support.
- **Display firmware** is the firmware version the display reports to Home Assistant. A row can list several firmware versions; each one was validated with the other values of the row.

ESP DialDisplay starts at version 0.2.0. Versions 0.1.0 to 0.1.2 are MaTouch Controller releases, listed in the matrix of `iarj/matouch-controller-HomeAssistant`; they do not apply to this integration.
A release with changed code does not inherit the rows of earlier versions. New rows are added when another combination is validated.

## Validated and supported

- **Validated:** a combination listed in the matrix above.
- **Supported, not validated on a device:** Home Assistant from the minimum version declared in `hacs.json` (2026.11.0) up to the Home Assistant versions in the matrix row of your integration version. No display was tested with these versions.
- Home Assistant versions newer than the newest version in the matrix are neither validated nor declared supported.

2026.11.0 is the first Home Assistant version with the Marketplace, the installation path described in the README. The Marketplace does not offer a release on a Home Assistant version older than the minimum declared in `hacs.json`.

## Security

Home Assistant versions before 2026.12.2 have security vulnerabilities that 2026.12.2 fixes. Use Home Assistant 2026.12.2 or a later release, even though the minimum for installing the integration is 2026.11.0.

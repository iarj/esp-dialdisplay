# ESP DialDisplay

Display & Rotary Encoder Controller for Home Assistant.

`esp_dialdisplay` is a Home Assistant custom integration for the ESP DialDisplay: a round 2.1-inch touch display with a rotary knob, based on ESP32-S3.
The display ships with its pages already built in. This integration connects each page control to a Home Assistant entity and keeps the display in sync with Home Assistant.

The display connects to Home Assistant through ESPHome. The integration does not create copies of your entities. The mapped entities stay the source of truth.

## Requirements

- Home Assistant with the **Marketplace**. Home Assistant 2026.11.0 is the minimum version for installing the integration. It is not a statement that every later version works: the combinations in the [compatibility matrix](docs/compatibility.md) are validated, and Home Assistant from 2026.11.0 up to the versions in the matrix is supported, but not validated on a device; see [Validated and supported](docs/compatibility.md#validated-and-supported).
- For security, use Home Assistant 2026.12.2 or a later release: Home Assistant versions before 2026.12.2 have security vulnerabilities that 2026.12.2 fixes. A later release is not validated until it appears in the matrix.
- A GitHub account: the Marketplace asks you to connect GitHub before it adds a repository from a link.
- An ESP DialDisplay with firmware from the compatibility matrix.

## Installation

Do the steps in this order. The integration can only find a display that ESPHome has already added.

### 1. Add the display to ESPHome

1. Connect the display to your Wi-Fi network (2.4 GHz only) from its **Configurare Wi-Fi** page. Home Assistant discovers it in **Settings → Devices & services**.
2. Add the discovered ESPHome device. ESPHome asks for the encryption key: on the display, open the **Conectare HA** page and select **Arată cheia API**. The display shows the key as text and as a QR code that helps you copy it. The display texts are in Romanian.
3. Open the options of the new ESPHome entry and turn on **Allow the device to perform Home Assistant actions**.

### 2. Install the integration

1. Go to **Settings → Marketplace** and select **Add from link**.
2. In **Add from a GitHub link**, enter `https://github.com/iarj/esp-dialdisplay` and select **Add**. If Home Assistant is not connected to GitHub yet, the Marketplace asks you to connect it first.
3. Install **ESP DialDisplay**. If the Marketplace asks for a restart, restart Home Assistant.

Updates appear in the Marketplace.

### 3. Add the display to the integration

Go to **Settings → Devices & services → Add integration** and select **ESP DialDisplay**. The [usage guide](docs/usage.md) describes the next steps: choosing the display, naming it and mapping its pages to your entities.

If the integration reports **No compatible ESPHome ESP DialDisplay runtime manifest action is available**, ESPHome has not added the display yet, or the option from step 1.3 is off. Complete step 1, then add the integration again.

## Coming from MaTouch Controller

ESP DialDisplay is the new name of MaTouch Controller (`matouch_controller`, repository `iarj/matouch-controller-HomeAssistant`). The two are separate integrations with different domains: the Marketplace does not update one into the other.

- MaTouch Controller stays at version 0.1.2 and gets no new releases. It remains the integration for displays that run the earlier MaTouch firmware; ESP DialDisplay does not support that firmware.
- A display updated to ESP DialDisplay firmware can keep its configuration: when you add it to ESP DialDisplay, the integration offers to import the existing MaTouch Controller entry. See [Import from MaTouch Controller](docs/usage.md#import-from-matouch-controller).

## Documentation

- [Usage guide](docs/usage.md): adding a display, importing an existing configuration, configuring pages (including up to four lights, with white and colors, on a Lights 2.1 page), the knob, active pages and page order, the screen at rest, saved versus synchronized, the diagnostics file.
- [Compatibility matrix](docs/compatibility.md): validated versions.
- [Known limitations](docs/limitations.md).

The integration interface is available in English and Romanian.

## Support

Report problems in the [issue tracker](https://github.com/iarj/esp-dialdisplay/issues). Include the Home Assistant version, the integration version and the display firmware version. If the problem concerns one entity, the [diagnostics file](docs/usage.md#download-diagnostics) helps; read what it contains before you attach it.

## License

The integration code and this documentation are released under the [MIT No Attribution (MIT-0)](LICENSE) license.

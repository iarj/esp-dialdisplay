# Known limitations

- **Validated combinations only.** Support is limited to the [compatibility matrix](compatibility.md).
- **One display validated.** The integration supports one config entry per display, but the current release has been validated with one display only.
- **Firmware is not distributed here.** The display ships with its firmware installed. This repository contains only the Home Assistant integration.
- **Earlier MaTouch firmware is not supported.** Displays that still run the MaTouch firmware stay with MaTouch Controller 0.1.2 (`iarj/matouch-controller-HomeAssistant`) until their firmware is updated.
- **Import only from the same display.** The import from MaTouch Controller takes the entry with the same unit identifier. It does not merge entries and does not move a configuration to another display.
- **The display must be reachable to open the menu.** Opening the integration options or Reconfigure reads the runtime manifest from the display. If the display is offline, the form reports that it cannot connect.
- **Messages in the log before the display is added.** While ESPHome has the display but the integration has no entry for it yet, the display tries to reach the integration and the log can show a timeout or a missing `esp_dialdisplay` action. This is expected and stops once the display is added to the integration.
- **Adding a deleted display again.** After you delete the ESP DialDisplay entry of a display and add it again, the display synchronizes again without a restart of Home Assistant or of the display. If it does not synchronize, restart the display from its **Stare sistem** page.
- **The fan of a Dehumidifier 2.1 page is chosen automatically.** The display controls the only enabled fan entity of the dehumidifier device, even though you did not map it. See [The fan of a Dehumidifier 2.1 page](usage.md#the-fan-of-a-dehumidifier-21-page).
- **Thermostat schedules are not available.** The display controls what Home Assistant exposes for a climate entity: target temperature, mode, power and fan mode. A schedule or program stored in the thermostat itself, for example the weekly program of some Tuya thermostats, has no Home Assistant entity, so the display cannot show or change it.
- **Saved is not synchronized.** A change saved in Home Assistant reaches the display only when the display is online. Check the **Stare sincronizare** entity of the ESPHome device.
- **Active pages and page order need the display online.** These values are stored on the display. If a write cannot be confirmed, the integration does not retry it automatically; open the menu again to read the current value.
- **Errors that Home Assistant does not report.** If an action fails without Home Assistant reporting an error, the display shows a timeout without a specific reason.
- **ESPHome device name changes.** If the ESPHome name of the display changes, the integration finds the display again by its unit identifier when Home Assistant restarts. If two candidates match, setup stops without changing anything. Run **Add integration** again for that display to select its ESPHome action.
- **Updates of a repository added from a link.** According to the Marketplace documentation, a repository added with **Add from link** is checked for updates about every 48 hours, and only when Home Assistant has a GitHub connection. A new release can therefore take up to two days to appear.
- **Interface languages.** The integration interface is available in English and Romanian. The display uses its own built-in texts, in Romanian.

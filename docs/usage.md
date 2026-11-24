# Usage guide

This guide describes how to add an ESP DialDisplay to Home Assistant and how to configure its pages.
Install the integration first, as described in the [README](../README.md#installation).
It applies to the versions in the [compatibility matrix](compatibility.md).

## Concepts

- **Display.** One ESP DialDisplay unit. Each display has its own config entry, identified by a stable unit identifier.
- **Functional page.** A page built into the display firmware, for example a lights page or a climate page. Each page uses one **template**, which defines its controls.
- **Mapping.** The link between one page control and one Home Assistant entity. Mappings are stored in Home Assistant, not in the display.
- **Configured page.** A page with all the mappings its template requires. A built-in page can stay not configured; this does not affect the other pages.
- **Active pages and page order.** Which functional pages the display shows, and in which order. The display stores both values itself.

In Home Assistant, each display appears as an **ESP DialDisplay** device. Each functional page appears as a child device of it. The display also has its own ESPHome device, which shows hardware values such as screen brightness, Wi-Fi signal and the synchronization state.

## Add a display

1. Make sure the display is online in the ESPHome integration and that **Allow the device to perform Home Assistant actions** is turned on in the options of its ESPHome entry.
2. Go to **Settings → Devices & services → Add integration → ESP DialDisplay**.
3. Select the ESPHome action that returns the ESP DialDisplay runtime manifest. Its name has the form `dialdisplay_<unit_identifier>_dialdisplay_get_manifest`.
4. If Home Assistant has a MaTouch Controller entry for the same display, the integration offers to import it. An import copies the device name and skips the next step. See [Import from MaTouch Controller](#import-from-matouch-controller).
5. Enter a device name (up to 20 characters) and confirm.

The display is added without configured pages. The page mappings are not set while adding the display: set them afterwards from the integration options, as described in [Configure pages](#configure-pages).

If the integration reports **No compatible ESPHome ESP DialDisplay runtime manifest action is available**, ESPHome has not added the display yet, or **Allow the device to perform Home Assistant actions** is off. Fix this in the ESPHome integration, then add the integration again.

If the selected display is already configured, no second entry is created. If only its ESPHome action changed, the existing entry keeps its mappings and uses the new action.

## Import from MaTouch Controller

ESP DialDisplay replaces MaTouch Controller (`matouch_controller`). A display that ran with MaTouch Controller and was updated to ESP DialDisplay firmware can keep its configuration.

1. Install ESP DialDisplay. Keep the MaTouch Controller entry of the display.
2. The old integration must not run the display's entities any more. Either disable the MaTouch Controller entry of the display, or restart Home Assistant after the display runs ESP DialDisplay firmware: the MaTouch Controller entry then no longer finds the display and keeps retrying, without loading the entities. Otherwise the import form reports that the previous integration is still running the display's entities.
3. Add the display to ESP DialDisplay as described above. When asked, keep **Import the configuration of the previous integration** selected and confirm.

The import copies the device name, the page mappings and the configuration revision. The entity IDs and their history are kept. The names, areas and labels of the display device and of its page devices are copied. The import does not change the configuration revision and does not resend the configuration as a change: the display synchronizes as after any start.

- The MaTouch Controller entry is not changed, disabled or deleted by the import. Delete it yourself after you have checked the display in ESP DialDisplay.
- A device that you disabled yourself stays disabled after the import. Devices that are disabled only because the MaTouch Controller entry is disabled are imported as enabled.
- If the old entry belongs to another unit or board, is incomplete, or has mappings that this display does not accept, the import is refused and nothing is changed. To add the display as a new device, delete the old entry first.
- If ESP DialDisplay already has an entry for the display, no import takes place.
- Clear the import option to add the display as a new device without the old configuration.

## Configure pages

The page mappings are set here, not when the display is added. Open **Settings → Devices & services → ESP DialDisplay**, then select **Configure** on the display entry. The ESP DialDisplay menu lists:

- every functional page built into the display: ✓ marks a configured page, ○ a page that is not configured;
- **Device name**;
- **Active pages · device**;
- **Page order · device**;
- **Done**.

Each confirmed change is saved immediately. The menu stays open after each save, so you can continue with another page. **Done** closes the menu without writing anything. Closing the dialog discards only the change you have not confirmed yet.

### Templates

| Template | What you configure | Entity domains | Display label |
|---|---|---|---|
| Lights 1.1 | Two slots, each saved on its own | `light`, `switch` | Required |
| Scene Launcher 1.0 | Four slots, each saved on its own | `scene`, `script` | Required |
| Climate 2.0, 2.1 | One entity for the page | `climate` | Not used |
| Dehumidifier 2.0, 2.1 | One entity for the page | `humidifier` | Not used |

- For a slot-based page, choose a slot to add, replace, rename or remove its mapping. Removing the last mapping leaves the page not configured.
- For a Climate or Dehumidifier page, select the entity or use **Remove this control mapping**.
- A display label has at most 8 characters: printable ASCII characters and the Romanian letters Ă, Â, Î, Ș, Ț in upper or lower case.
- An incomplete edit is never saved.

The template version is set by the display firmware; the [compatibility matrix](compatibility.md) lists the versions of each validated firmware. The integration supports both versions of Climate and Dehumidifier.

### The fan of a Dehumidifier 2.1 page

A Dehumidifier 2.1 page also controls the fan of the dehumidifier, without a separate mapping:

- If the mapped `humidifier` entity belongs to a device that has exactly one enabled `fan` entity, the integration uses that fan for the page. If the device has no fan entity, more than one, or the humidifier entity has no device, the page shows no fan control.
- The page shows the fan presets of that fan, or else its speed steps, up to 6 options. Selecting an option changes the fan entity in Home Assistant.
- The fan is found again automatically when you change the mapping or when the entities of the device change. It is not saved in the page configuration.
- To keep the display from controlling that fan, disable the fan entity in Home Assistant. A disabled entity is not used by Home Assistant either.

### Climate 2.1

A Climate 2.1 page adjusts the target temperature in every active mode when the climate entity has a single target temperature, including the heat/cool mode. An entity with a temperature range keeps the 2.0 behavior. A touch on the fan area opens a menu with the fan modes of the entity. With more than 6 fan modes, a touch selects the next mode, as in 2.0.

### Page headers and the device name

The device name belongs to the parent ESP DialDisplay device. Changing it does not change the configuration revision and does not resend the configuration to the display.

The header of a functional page follows the name of its child device. To change a page header, rename that child device in Home Assistant.

### Edit one mapping

Select **Reconfigure** on the integration entry, then a page and a control. Only that mapping changes. The other mappings stay as they are.

## Active pages and page order

**Active pages · device** and **Page order · device** change values stored on the display. They do not change mappings or the configuration revision.

- At least one functional page must stay active. An inactive page keeps its mappings.
- For the page order, enter every page slot exactly once, separated by commas, for example `2, 1, 3, 4`.
- The display must be online. Home Assistant writes the value and reads it back. If the result cannot be confirmed, the integration does not retry the write automatically.

## Saved versus synchronized

Saving in Home Assistant and synchronizing the display are separate steps.

- After each save, the menu shows the new configuration revision.
- The **Runtime configuration** sensor of the ESP DialDisplay device shows the saved revision.
- The **Stare sincronizare** entity of the ESPHome device shows the state reported by the display. It is unavailable while the display is offline.

When the display is online, it synchronizes automatically. A change saved while the display is offline is sent when the display reconnects.

## When a form reports that the configuration changed

If the configuration changes in another window while a form is open, the form stops with **Configuration changed. Reopen the form.** Nothing is written by that form. Changes that were already saved are kept. Open the form again to continue.

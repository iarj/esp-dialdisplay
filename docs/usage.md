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
| Lights 2.1 | Up to four slots, each saved on its own | `light`, `switch` | Required |
| Lights 2.0 | Up to four slots, each saved on its own | `light`, `switch` | Required |
| Lights 1.1 | Two slots, each saved on its own | `light`, `switch` | Required |
| Scene Launcher 1.0 | Four slots, each saved on its own | `scene`, `script` | Required |
| Climate 2.0, 2.1 | One entity for the page | `climate` | Not used |
| Dehumidifier 2.0, 2.1 | One entity for the page | `humidifier` | Not used |

- For a slot-based page, choose a slot to add, replace, rename or remove its mapping. Removing the last mapping leaves the page not configured.
- For a Climate or Dehumidifier page, select the entity or use **Remove this control mapping**.
- A display label has at most 8 characters: printable ASCII characters and the Romanian letters Ă, Â, Î, Ș, Ț in upper or lower case.
- An incomplete edit is never saved.

The template version is set by the display firmware; the [compatibility matrix](compatibility.md) lists the versions of each validated firmware. The integration supports Lights 1.0, 1.1, 2.0 and 2.1 and both versions of Climate and Dehumidifier.

### Lights 2.1

A Lights 2.1 page controls up to four lights or switches, with brightness, white and colors. The slots are configured as on a Lights 2.0 page. When a display moves from Lights 2.0 to Lights 2.1 firmware, the mappings are kept.

**The page** shows only the mapped slots, in slot order: one light on the whole page, two in halves, three or four in equal sectors.

- Touch a sector to turn its light on or off.
- A light with brightness has a band at the edge of the screen. Drag on the band to set the brightness directly, or touch it and then turn the knob. The band of a light that is off does nothing.
- **Touch and hold a sector** for about half a second to open the screen of that light. A switch, or a light without brightness, has no band and no screen of its own.
- **Toate**, in the center when at least two lights are mapped, turns off the lights that are on. If all of them are off, it turns all of them on. It skips unavailable lights and applies only to the current page.
- A light with white or colors gives its sector its current color. The other lights use a fixed color for each position. A light that is off is shown darker, an unavailable one in gray, with **Offline**.

**The screen of a light** has an on/off switch, the brightness dial, **−** and **+**, and **Înapoi** (back). What else it shows depends on the light:

| The light supports | On its screen |
|---|---|
| Brightness only | The dial, without a strip |
| White temperature | A strip from warm to cool white |
| White temperature and colors, or colors only | A strip for white or for colors, and a button that switches between them |

- White and color are sent when you lift your finger; brightness is sent while you drag, and a finger does not set it below 5 %.
- On a light that is off, dragging the dial or touching the strip turns it on with the chosen value. The knob, **−** and **+** do nothing until it is on.
- The knob adjusts the brightness by 5 % per step, down to 0, which turns the light off. After you touch the strip, it adjusts the white by 100 K or the color by 10° per step; touch the dial, **−** or **+** to return to brightness.
- The display shows the value that the light reports. A lamp can report a white or a color slightly different from the one you chose.
- The screen closes with **Înapoi**, with a short press of the knob, or after 10 seconds without a touch or a turn of the knob.

Light effects and a separate white channel are not available.

**A page without lights** shows a slow animation and a text:

- **NECONFIGURAT** (not configured), **Adaugă lumini din Home Assistant** (add lights from Home Assistant): the display is synchronized and the page has no mapping. Map at least one light.
- **Se așteaptă Home Assistant** (waiting for Home Assistant): the display has no connection to Home Assistant, is not synchronized yet, or runs firmware that the installed integration does not support. If the text stays, see [The display waits for Home Assistant](#the-display-waits-for-home-assistant).

The **Strălucire lumini** switch of the ESPHome device turns the glow of the Lights 2.1 pages on or off. It is on by default.

### Lights 2.0

A Lights 2.0 page controls up to four lights or switches. Each slot is optional and is configured on its own, as on a Scene Launcher page; a page with at least one mapped slot is configured.

- The page shows only the mapped slots, in slot order: one light in the center, two side by side, three with two on top and one below, four in a 2 × 2 grid. Each light has its brightness bar above its button.
- The knob changes the brightness of the selected light by 5 % per step. Touch the bar of another dimmable light to select it.
- When a display moves from Lights 1.1 to Lights 2.0 firmware, the mappings of slots 1 and 2 are kept; slots 3 and 4 start empty.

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

## The knob

This section applies to display firmware from 2026-12-24 or later. The firmware version starts with its date; see the [compatibility matrix](compatibility.md).

- **Turn the knob** to change the page, in both directions, in the page order.
- **Press the knob briefly** to go to the next page.
- **Press the knob for 2 seconds** to open the system pages. There, turning the knob moves between them and a short press returns to your pages.
- **To adjust a value**, touch it first: the band of a light, the target temperature or the target humidity. The knob then changes that value instead of the page. Turning on a dimmable light from its sector also starts the adjustment of its brightness.
- **The adjustment ends** when you press the knob briefly, touch the screen outside the value, or do not turn the knob for a few seconds. A control you touch outside the value works as usual.
- **In an open menu**, for example the modes of a Climate page, turning the knob moves a white outline through the options. The marked option is sent once: when you stop turning for a few seconds, press the knob, or touch the screen outside the options. You can also touch an option directly.
- On a Lights 2.1 page, the knob works differently while [the screen of a light](#lights-21) is open.

Two settings of the ESPHome device of the display control the knob. Each value is stored on the display and kept after a restart.

| Setting | Values | Default |
|---|---|---|
| **Trepte pe pagină** | How many steps of the knob change one page: 1 to 3 | 1 |
| **Închidere reglaj** | Seconds without turning before an adjustment ends or the marked option is sent: 3 to 8 | 3 |

## Active pages and page order

**Active pages · device** and **Page order · device** change values stored on the display. They do not change mappings or the configuration revision.

- At least one functional page must stay active. An inactive page keeps its mappings.
- For the page order, enter every page slot exactly once, separated by commas, for example `2, 1, 3, 4`.
- The display must be online. Home Assistant writes the value and reads it back. If the result cannot be confirmed, the integration does not retry the write automatically.

## The screen at rest

When nobody uses the display for some minutes, its screen goes to rest. By default it shows a clock; it can also turn off. Four settings of the ESPHome device of the display control this. The integration does not manage them; change them on the ESPHome device page in Home Assistant. Each value is stored on the display and kept after a restart.

| Setting | Values | Default |
|---|---|---|
| **Repaus ecran** | Minutes without use before the screen goes to rest: 0 to 60; 0 means never | 3 |
| **Ecran în repaus** | **Ceas**: a clock; **Stins**: the screen turns off | **Ceas** |
| **Viteză ceas** | How slowly the clock moves: the time of one 1-pixel step, 16 to 200 ms. A higher value means a slower movement | 16 |
| **Culori ceas** | On: the clock changes its color each time it reaches the edge of the screen. Off: the clock stays gray | On |

- **The clock** shows the hour and minute in 24-hour format, on black, and moves slowly across the screen. A change of **Viteză ceas** or **Culori ceas** shows at once and does not close the clock.
- **The time** comes from Home Assistant, with its time zone. After each start of the display, the clock appears only after the display has received the time from Home Assistant; until then the page stays on.
- **Waking up on the display.** The first touch, knob turn or knob press only wakes the screen; it does not operate a control. The display returns to the last page, with the current state from Home Assistant.
- **System pages** (**Stare sistem**, **Configurare Wi-Fi** and **Conectare HA**, opened by pressing the knob for 2 seconds) do not go to rest.
- **Screen brightness from Home Assistant.** The **Luminozitate ecran** light entity of the ESPHome device is the screen. Turning it off turns the screen off, also while the clock is shown. Turning it on when it is off wakes the screen, shows the last page and starts the wait again. This includes a `light.turn_on` action that only sets the brightness, for example from an automation. While the light is on, a brightness change does not extend the wait, and while the clock is shown it keeps the clock.
- **Readability at low brightness.** How low the brightness can be while the clock is still readable depends on the display hardware: about 20 % on the Elecrow CrowPanel 2.1", 16 % on the Makerfabs MaTouch 2.1" and 7 % on the VIEWE 2.1" knob display.
- Messages and notifications do not wake the screen.

## Saved versus synchronized

Saving in Home Assistant and synchronizing the display are separate steps.

- After each save, the menu shows the new configuration revision.
- The **Runtime configuration** sensor of the ESP DialDisplay device shows the saved revision.
- The **Stare sincronizare** entity of the ESPHome device shows the state reported by the display. It is unavailable while the display is offline.

When the display is online, it synchronizes automatically. A change saved while the display is offline is sent when the display reconnects.

## When a form reports that the configuration changed

If the configuration changes in another window while a form is open, the form stops with **Configuration changed. Reopen the form.** Nothing is written by that form. Changes that were already saved are kept. Open the form again to continue.

## The display waits for Home Assistant

A Lights 2.1 page that keeps showing **Se așteaptă Home Assistant** has not received its configuration. Check, in this order:

1. The display is online in the ESPHome integration, and **Allow the device to perform Home Assistant actions** is turned on in the options of its ESPHome entry.
2. The display is added to ESP DialDisplay.
3. The installed integration supports the display firmware. An integration that is older than the firmware rejects the display, and its entry shows an error. Lights 2.1 needs ESP DialDisplay 0.5.0 or later. Update the integration in the Marketplace, then restart Home Assistant.

To avoid this, update the integration first and the display firmware after it.

## Download diagnostics

The diagnostics file helps to find out why an entity does not behave as expected on the display. To download it, go to **Settings → Devices & services → ESP DialDisplay**, open the menu of the display entry and select **Download diagnostics**.

- **The file contains** the versions of the integration and of the display firmware, the page templates and, for each mapped control, the domain of its entity with its capabilities and limits, for example the color modes and the white range of a light.
- **The integration does not add** entity IDs, names, labels, page titles, unit identifiers, IP addresses or keys.
- **Mode names appear as the entity reports them:** the modes of a climate or humidifier entity and the presets of the fan of a dehumidifier. If you or another integration gave a mode a custom name, that name is in the file.
- **Home Assistant adds its own information** to the file: details about your installation and the list of your custom integrations.

Read the file before you share it.

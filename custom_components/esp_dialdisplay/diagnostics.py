"""Diagnostics export of one DialDisplay config entry (HA #lc-diagnostics).

It helps to see why an entity does not behave on the display: the versions, the
page types and, for every mapped control, the domain, the capabilities and the
limits of its entity. It never holds an entity_id, a name, a label, a title, a
device UID, an address or a key. Every value is copied from the lists below;
nothing is exported by default. Home Assistant adds its own information about
the installation to the file.
"""

from __future__ import annotations

from collections.abc import Mapping
import math
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ENTITY_ID
from homeassistant.core import HomeAssistant, State
from homeassistant.loader import async_get_integration

from .auxiliary import light_white_limits
from .const import CONF_DEVICE_UID, CONF_MAPPINGS, DOMAIN
from .dehumidifier_fan import associated_fan, fan_options
from .mapping import effective_entry_data, mapping_for_slots

# The capabilities and limits of each domain, by attribute name.
_CAPABILITY_ATTRIBUTES: dict[str, tuple[str, ...]] = {
    "light": (
        "supported_features",
        "supported_color_modes",
        "min_color_temp_kelvin",
        "max_color_temp_kelvin",
    ),
    "climate": (
        "supported_features",
        "hvac_modes",
        "fan_modes",
        "min_temp",
        "max_temp",
        "target_temp_step",
    ),
    "humidifier": (
        "supported_features",
        "available_modes",
        "min_humidity",
        "max_humidity",
        "target_humidity_step",
    ),
}


def _plain(value: Any) -> Any:
    """A number, a text, or a list of texts; None for anything else."""
    value = getattr(value, "value", value)
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, (list, tuple, set, frozenset)):
        items = [getattr(item, "value", item) for item in value]
        items = [item for item in items if isinstance(item, str)]
        return sorted(items) if isinstance(value, (set, frozenset)) else items
    return None


def _capabilities(
    hass: HomeAssistant, entity_id: str, state: State | None
) -> dict[str, Any]:
    domain = entity_id.split(".", 1)[0]
    attributes = state.attributes if state is not None else {}
    capabilities = {
        name: _plain(attributes[name])
        for name in _CAPABILITY_ATTRIBUTES.get(domain, ())
        if name in attributes
    }
    if domain == "light" and (limits := light_white_limits(entity_id, state)):
        # Also the limits used for a light with colors only (Lights §8.8 pct. 2).
        capabilities["white_limits_kelvin"] = list(limits)
    if domain == "humidifier":
        fan = associated_fan(hass, entity_id)
        options = fan_options(fan.state) if fan is not None else None
        capabilities["associated_fan"] = (
            None
            if fan is None
            else {
                "option_kind": options.kind if options is not None else None,
                "options": list(options.options) if options is not None else [],
            }
        )
    return capabilities


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return the diagnostics of one config entry, without identification data."""
    integration = await async_get_integration(hass, DOMAIN)
    effective: Mapping[str, Any] = effective_entry_data(entry)
    data = hass.data.get(DOMAIN)
    manifest = (
        data.manifests.get(effective.get(CONF_DEVICE_UID)) if data is not None else None
    )
    versions: dict[str, Any] = {"integration": str(integration.version)}
    if manifest is None:
        return {"versions": versions, "manifest_loaded": False, "pages": []}

    versions |= {
        "firmware": manifest.firmware_version,
        "protocol": manifest.protocol_version,
        "schema": manifest.schema_version,
        "template_library": manifest.template_library_version,
        "product_profile": manifest.product_profile,
    }
    pages = []
    for page in manifest.pages:
        controls = []
        for control in page.controls:
            mapping = mapping_for_slots(
                effective.get(CONF_MAPPINGS), control.page_slot, control.control_slot
            )
            entity_id = mapping.get(CONF_ENTITY_ID) if mapping is not None else None
            if not isinstance(entity_id, str):
                continue
            state = hass.states.get(entity_id)
            controls.append(
                {
                    "control_slot": control.control_slot,
                    "domain": entity_id.split(".", 1)[0],
                    "entity_found": state is not None,
                    "capabilities": _capabilities(hass, entity_id, state),
                }
            )
        pages.append(
            {
                "page_slot": page.page_slot,
                "template": page.template,
                "template_version": page.template_version,
                "mapped_controls": controls,
            }
        )
    return {"versions": versions, "manifest_loaded": True, "pages": pages}

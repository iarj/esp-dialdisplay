"""Import of a matouch_controller entry by UID (HA #n-import, D052, N1).

The Config Flow finds the entry of the previous domain for the chosen unit,
checks it and copies its persistent data into the new entry (display_name,
mappings, config_revision, validated_config_hash). The registry part runs at
the first setup of the new entry, because devices need its entry id:

- the parent and the child devices are created for the new entry with the
  identifiers of this domain, and their user settings (name_by_user, area,
  labels, a user disable) are copied from the old devices. HA 2026.10+ does not
  move a parent with child devices to another entry, and child devices are
  never moved, so the old devices stay with the old entry;
- every entity of the old entry is moved to this platform with
  ``async_update_entity_platform``: entity_id, unique_id, history and the
  entity's own user settings are kept.

The old entry is never updated, disabled or deleted. Its integration does not
have to be loaded; if its entities are loaded, they cannot be moved, so the
flow refuses and the setup waits (ConfigEntryNotReady) until they are not.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.config_entries import SOURCE_IGNORE, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.entity import entity_sources

from .const import (
    CONF_CONFIG_REVISION,
    CONF_DEVICE_UID,
    CONF_DISPLAY_NAME,
    CONF_IMPORTED_FROM,
    CONF_MAPPINGS,
    CONF_VALIDATED_CONFIG_HASH,
    DISPLAY_NAME_MAX_LENGTH,
    DOMAIN,
    LEGACY_DOMAIN,
)
from .manifest_model import RuntimeManifest
from .mapping import MappingError, effective_entry_data
from .runtime_config import validate_or_revalidate_entry_mappings

_LOGGER = logging.getLogger(__name__)


class ImportRejectedError(Exception):
    """The old entry of this UID cannot be imported; the message says why."""


@dataclass(frozen=True)
class ImportSource:
    """A checked old entry and the data the new entry takes from it."""

    entry: ConfigEntry
    display_name: str
    config_revision: int
    validated_config_hash: str
    mappings: list[dict[str, Any]]


@callback
def async_find_import_source(
    hass: HomeAssistant, manifest: RuntimeManifest
) -> ImportSource | None:
    """Return the importable old entry of the manifest UID, or None if absent.

    Raises ImportRejectedError when an old entry exists for the UID but its
    data belong to another UID or another board profile, are incomplete, or
    its mappings are incompatible with the current manifest (HA #n-import
    pt. 3 and 4).
    """
    device_uid = manifest.device_uid
    candidates = [
        entry
        for entry in hass.config_entries.async_entries(LEGACY_DOMAIN)
        if entry.source != SOURCE_IGNORE
        and (
            entry.unique_id == device_uid
            or effective_entry_data(entry).get(CONF_DEVICE_UID) == device_uid
        )
    ]
    if not candidates:
        return None
    if len(candidates) > 1:
        raise ImportRejectedError(f"{len(candidates)} old entries for one UID")

    entry = candidates[0]
    data = effective_entry_data(entry)
    if entry.unique_id != device_uid or data.get(CONF_DEVICE_UID) != device_uid:
        raise ImportRejectedError("old entry belongs to another UID")

    old_parent = dr.async_get(hass).async_get_device_by_identifier(
        (LEGACY_DOMAIN, device_uid), entry.entry_id
    )
    if (
        old_parent is not None
        and old_parent.model is not None
        and old_parent.model != manifest.product_profile
    ):
        raise ImportRejectedError(
            f"old entry profile {old_parent.model} differs from {manifest.product_profile}"
        )

    display_name = data.get(CONF_DISPLAY_NAME)
    config_revision = data.get(CONF_CONFIG_REVISION)
    validated_config_hash = data.get(CONF_VALIDATED_CONFIG_HASH)
    if (
        not isinstance(display_name, str)
        or not display_name.strip()
        or len(display_name.strip()) > DISPLAY_NAME_MAX_LENGTH
        or isinstance(config_revision, bool)
        or not isinstance(config_revision, int)
        or config_revision < 1
        or not isinstance(validated_config_hash, str)
        or not validated_config_hash
    ):
        raise ImportRejectedError("old entry data are incomplete")
    try:
        # Core §7: the same validation the setup applies to a loaded entry.
        validate_or_revalidate_entry_mappings(manifest, data)
    except MappingError as err:
        raise ImportRejectedError("old mappings are incompatible") from err

    return ImportSource(
        entry=entry,
        display_name=display_name.strip(),
        config_revision=config_revision,
        validated_config_hash=validated_config_hash,
        mappings=list(data.get(CONF_MAPPINGS) or []),
    )


@callback
def loaded_import_entities(hass: HomeAssistant, old_entry_id: str) -> list[str]:
    """Entities of the old entry that are loaded and therefore cannot move."""
    loaded = entity_sources(hass)
    return sorted(
        item.entity_id
        for item in er.async_entries_for_config_entry(er.async_get(hass), old_entry_id)
        if item.platform == LEGACY_DOMAIN and item.entity_id in loaded
    )


def _legacy_identifier(device: dr.DeviceEntry | dr.ChildDeviceEntry) -> str | None:
    for domain, identifier in device.identifiers:
        if domain == LEGACY_DOMAIN:
            return identifier
    return None


def _user_disabled(
    device: dr.DeviceEntry | dr.ChildDeviceEntry,
) -> dr.DeviceEntryDisabler | None:
    if device.disabled_by is dr.DeviceEntryDisabler.USER:
        return dr.DeviceEntryDisabler.USER
    return None


@callback
def _async_import_devices(
    hass: HomeAssistant, entry: ConfigEntry, old_entry_id: str, device_uid: str
) -> dict[str, str]:
    """Create this entry's devices from the old ones; return old id -> new id.

    A device that this entry already has is kept as it is, so a repeated
    import never overwrites what the user changed after the first one.
    """
    registry = dr.async_get(hass)
    device_map: dict[str, str] = {}
    old_parent = registry.async_get_device_by_identifier(
        (LEGACY_DOMAIN, device_uid), old_entry_id
    )
    if old_parent is None:
        return device_map

    parent = registry.async_get_device_by_identifier((DOMAIN, device_uid), entry.entry_id)
    if parent is None:
        parent = registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, device_uid)},
            name=old_parent.name,
            model=old_parent.model,
            sw_version=old_parent.sw_version,
        )
        parent = registry.async_update_device(
            parent.id,
            name_by_user=old_parent.name_by_user,
            area_id=old_parent.area_id,
            labels=set(old_parent.labels),
            disabled_by=_user_disabled(old_parent),
        ) or parent
    device_map[old_parent.id] = parent.id

    for old_child in dr.async_entries_for_parent_device(registry, old_parent.id):
        identifier = _legacy_identifier(old_child)
        if identifier is None:
            continue
        child = registry.async_get_child_device_by_identifier(
            (DOMAIN, identifier), entry.entry_id
        )
        if child is None:
            child = registry.async_get_or_create_child(
                config_entry_id=entry.entry_id,
                parent_device_id=parent.id,
                identifiers={(DOMAIN, identifier)},
                name=old_child.name,
            )
            child = registry.async_update_child_device(
                child.id,
                name_by_user=old_child.name_by_user,
                area_id=old_child.area_id,
                labels=set(old_child.labels),
                disabled_by=_user_disabled(old_child),
            )
        device_map[old_child.id] = child.id
    return device_map


@callback
def _async_import_entities(
    hass: HomeAssistant,
    entry: ConfigEntry,
    old_entry_id: str,
    device_map: dict[str, str],
) -> list[str]:
    """Move the old entry's entities to this platform; return the moved ids."""
    registry = er.async_get(hass)
    moved: list[str] = []
    for item in er.async_entries_for_config_entry(registry, old_entry_id):
        if item.platform != LEGACY_DOMAIN:
            continue
        if registry.async_get_entity_id(item.domain, DOMAIN, item.unique_id) is not None:
            # This platform already has the entity; two would share one key.
            _LOGGER.warning(
                "Not importing %s: %s already has unique_id %s",
                item.entity_id, DOMAIN, item.unique_id,
            )
            continue
        registry.async_update_entity_platform(
            item.entity_id,
            DOMAIN,
            new_config_entry_id=entry.entry_id,
            new_device_id=device_map.get(item.device_id) if item.device_id else None,
        )
        moved.append(item.entity_id)
    return moved


@callback
def async_import_registry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Run the registry import of an imported entry before its first setup.

    Returns False when nothing was to be done. Raises ImportRejectedError when
    old entities are loaded; the marker then stays for the next setup.
    """
    old_entry_id = entry.data.get(CONF_IMPORTED_FROM)
    if not isinstance(old_entry_id, str) or not old_entry_id:
        return False
    device_uid = effective_entry_data(entry).get(CONF_DEVICE_UID)
    if not isinstance(device_uid, str) or not device_uid:
        return False

    loaded = loaded_import_entities(hass, old_entry_id)
    if loaded:
        raise ImportRejectedError(f"old entities are loaded: {', '.join(loaded)}")

    device_map = _async_import_devices(hass, entry, old_entry_id, device_uid)
    moved = _async_import_entities(hass, entry, old_entry_id, device_map)
    data = dict(entry.data)
    data.pop(CONF_IMPORTED_FROM)
    hass.config_entries.async_update_entry(entry, data=data)
    _LOGGER.info(
        "Imported %s entry %s into %s: %d devices, %d entities",
        LEGACY_DOMAIN, old_entry_id, entry.entry_id, len(device_map), len(moved),
    )
    return True

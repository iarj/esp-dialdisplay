"""Constants for the ESP DialDisplay integration."""

DOMAIN = "esp_dialdisplay"

PROTOCOL_VERSION = "1.0"
SCHEMA_VERSION = "1.0"

CONF_DEVICE_UID = "device_uid"
CONF_DISPLAY_NAME = "display_name"
CONF_MANIFEST_ACTION = "manifest_action"
CONF_CONFIG_REVISION = "config_revision"
CONF_VALIDATED_CONFIG_HASH = "validated_config_hash"
CONF_MAPPINGS = "mappings"
CONF_PAGE_SLOT = "page_slot"
CONF_CONTROL_SLOT = "control_slot"
CONF_LABEL = "label"
CONF_REMOVE_MAPPING = "remove_mapping"

# HA #n-import (D052, N1): the entry of the previous domain that an entry was
# imported from. It is stored only until the registry import of the first
# setup completes.
LEGACY_DOMAIN = "matouch_controller"
CONF_IMPORTED_FROM = "imported_from_entry_id"
CONF_IMPORT_ENTRY = "import_entry"

DEFAULT_DISPLAY_NAME = "ESP DialDisplay"
DISPLAY_NAME_MAX_LENGTH = 20

RUNTIME_LABEL_REQUIRED = True
RUNTIME_LABEL_MAX_LENGTH = 8


def page_device_identifier(device_uid: str, page_slot: int) -> str:
    """Return the integration-local child-device identifier for one page."""
    return f"{device_uid}:page:{page_slot}"

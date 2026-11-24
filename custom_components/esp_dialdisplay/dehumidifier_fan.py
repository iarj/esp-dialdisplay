"""Dehumidifier 2.1: the fan associated with the mapped humidifier (§8B.6).

The mapping stays the single `humidifier.*` entity. The associated fan is
derived at runtime from the registry: exactly one enabled `fan.*` entity on the
device of the mapped entity. Zero or several fans, or no device, mean no
associated fan. Nothing here is persisted or enters the Config Entry,
`config_revision` or `config_hash` (D056 pct. 5).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from homeassistant.components.fan import (
    ATTR_PERCENTAGE,
    ATTR_PERCENTAGE_STEP,
    ATTR_PRESET_MODE,
    ATTR_PRESET_MODES,
    FanEntityFeature,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er

from .manifest_model import DEHUMIDIFIER_MAX_FAN_OPTIONS

FAN_OPTION_KIND_PRESET = "preset"
FAN_OPTION_KIND_SPEED = "speed"

# Same item limit as the Dehumidifier mode list (§8B.2).
_FAN_OPTION_MAX_BYTES = 48


@dataclass(frozen=True)
class AssociatedFan:
    """The fan derived for one mapped humidifier, with its current state."""

    entity_id: str
    state: State | None


@dataclass(frozen=True)
class FanOptions:
    """The projectable options of an available associated fan."""

    kind: str
    options: tuple[str, ...]
    current: str | None


def associated_fan_entity_id(hass: HomeAssistant, entity_id: str) -> str | None:
    """Return the single enabled fan on the device of `entity_id`, or None."""
    data = getattr(hass, "data", None)
    if not isinstance(data, dict) or er.DATA_REGISTRY not in data:
        # No loaded entity registry: no association can exist.
        return None
    registry = er.async_get(hass)
    entry = registry.async_get(entity_id)
    if entry is None or entry.device_id is None:
        return None
    fans = [
        candidate.entity_id
        for candidate in er.async_entries_for_device(
            registry, entry.device_id, include_disabled_entities=True
        )
        if candidate.domain == "fan" and candidate.disabled_by is None
    ]
    return fans[0] if len(fans) == 1 else None


def associated_fan(hass: HomeAssistant, entity_id: str) -> AssociatedFan | None:
    """Resolve the associated fan and its current HA state."""
    fan_entity_id = associated_fan_entity_id(hass, entity_id)
    if fan_entity_id is None:
        return None
    return AssociatedFan(fan_entity_id, hass.states.get(fan_entity_id))


def fan_available(state: State | None) -> bool:
    """An associated fan without state, `unknown` or `unavailable` is unavailable."""
    return (
        state is not None
        and isinstance(getattr(state, "state", None), str)
        and state.state not in {"unknown", "unavailable"}
    )


def _attributes(state: State | None) -> dict[str, Any]:
    attributes = getattr(state, "attributes", None)
    return attributes if isinstance(attributes, dict) else {}


def _feature_supported(state: State | None, feature: FanEntityFeature) -> bool:
    raw = _attributes(state).get("supported_features", 0)
    if isinstance(raw, bool) or not isinstance(raw, int):
        return False
    return bool(raw & int(feature))


def _finite(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _preset_options(state: State | None) -> FanOptions | None:
    if not _feature_supported(state, FanEntityFeature.PRESET_MODE):
        return None
    raw = _attributes(state).get(ATTR_PRESET_MODES)
    if (
        not isinstance(raw, (list, tuple))
        or not 1 <= len(raw) <= DEHUMIDIFIER_MAX_FAN_OPTIONS
    ):
        return None
    options: list[str] = []
    for item in raw:
        if (
            not isinstance(item, str)
            or not item
            or len(item.encode("utf-8")) > _FAN_OPTION_MAX_BYTES
        ):
            return None
        options.append(item)
    current = _attributes(state).get(ATTR_PRESET_MODE)
    return FanOptions(
        FAN_OPTION_KIND_PRESET,
        tuple(options),
        current if isinstance(current, str) and current in options else None,
    )


def speed_step_count(state: State | None) -> int | None:
    """N = 100 / percentage_step (rounded), when it is between 1 and 6."""
    step = _finite(_attributes(state).get(ATTR_PERCENTAGE_STEP))
    if step is None or step <= 0:
        return None
    count = round(100.0 / step)
    return count if 1 <= count <= DEHUMIDIFIER_MAX_FAN_OPTIONS else None


def speed_option_percentage(index: int, count: int) -> int:
    """Percentage of step `index` (1..count), as Home Assistant ranges it."""
    return index * 100 // count


def _speed_options(state: State | None) -> FanOptions | None:
    if not _feature_supported(state, FanEntityFeature.SET_SPEED):
        return None
    count = speed_step_count(state)
    if count is None:
        return None
    options = tuple(
        str(speed_option_percentage(index, count)) for index in range(1, count + 1)
    )
    percentage = _finite(_attributes(state).get(ATTR_PERCENTAGE))
    current = next(
        (option for option in options if percentage == float(option)),
        None,
    )
    return FanOptions(FAN_OPTION_KIND_SPEED, options, current)


def fan_options(state: State | None) -> FanOptions | None:
    """Preset modes first, otherwise speed steps, otherwise no options."""
    return _preset_options(state) or _speed_options(state)

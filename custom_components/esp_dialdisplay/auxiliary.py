"""Generic auxiliary runtime values for mapped Home Assistant entities."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
import math
from typing import Any

from homeassistant.components.climate.const import ClimateEntityFeature
from homeassistant.components.humidifier.const import (
    ATTR_ACTION,
    ATTR_AVAILABLE_MODES,
    ATTR_CURRENT_HUMIDITY as ATTR_HUMIDIFIER_CURRENT_HUMIDITY,
    ATTR_HUMIDITY,
    ATTR_MAX_HUMIDITY,
    ATTR_MIN_HUMIDITY,
    ATTR_TARGET_HUMIDITY_STEP,
    DEFAULT_MAX_HUMIDITY,
    DEFAULT_MIN_HUMIDITY,
    HumidifierEntityFeature,
)
from homeassistant.core import State
from homeassistant.util import color as color_util

from .dehumidifier_fan import AssociatedFan, fan_available, fan_options
from .manifest_model import (
    CLIMATE_MAX_FAN_MODES,
    AuxiliaryValueManifest,
    ControlManifest,
)

_ATTR_BRIGHTNESS = "brightness"
_ATTR_SUPPORTED_COLOR_MODES = "supported_color_modes"
_ATTR_SUPPORTED_FEATURES = "supported_features"

_ATTR_HVAC_MODES = "hvac_modes"
_ATTR_TARGET_TEMPERATURE = "temperature"
_ATTR_CURRENT_TEMPERATURE = "current_temperature"
_ATTR_MIN_TEMP = "min_temp"
_ATTR_MAX_TEMP = "max_temp"
_ATTR_TARGET_TEMP_STEP = "target_temp_step"
_ATTR_TEMPERATURE_UNIT = "temperature_unit"
_ATTR_UNIT_OF_MEASUREMENT = "unit_of_measurement"
_ATTR_FAN_MODE = "fan_mode"
_ATTR_FAN_MODES = "fan_modes"
_ATTR_HVAC_ACTION = "hvac_action"
_ATTR_CURRENT_HUMIDITY = "current_humidity"
_ATTR_TARGET_TEMP_LOW = "target_temp_low"
_ATTR_TARGET_TEMP_HIGH = "target_temp_high"

_CLIMATE_HVAC_MODE_BITS = {
    "off": 0,
    "heat": 1,
    "cool": 2,
    "heat_cool": 3,
    "auto": 4,
    "dry": 5,
    "fan_only": 6,
}

_BRIGHTNESS_CAPABLE_LIGHT_MODES = frozenset(
    {
        "brightness",
        "color_temp",
        "hs",
        "xy",
        "rgb",
        "rgbw",
        "rgbww",
        "white",
    }
)


@dataclass(frozen=True)
class AuxiliaryRuntimeValue:
    """One typed auxiliary value resolved for a mapped HA entity."""

    key: str
    kind: str
    supported: bool
    available: bool
    number: float = 0.0
    text: str = ""


def _normalized_text(value: Any) -> str | None:
    raw = getattr(value, "value", value)
    if not isinstance(raw, str) or not raw:
        return None
    return raw


def _normalized_mode(value: Any) -> str:
    return _normalized_text(value) or ""


def _state_attributes(state: State | None) -> dict[str, Any]:
    attributes = getattr(state, "attributes", None)
    if isinstance(attributes, dict):
        return attributes
    return {}


def _entity_available(state: State | None) -> bool:
    return (
        state is not None
        and isinstance(getattr(state, "state", None), str)
        and state.state not in {"unknown", "unavailable"}
    )


_CLIMATE_LIST_ITEM_MAX_BYTES = 48


def climate_unknown_with_valid_data(state: State | None) -> bool:
    """Return whether an `unknown` Climate state is an active page (§8A.7).

    Climate 2.1 only (D056 pct. 2): HA reports `unknown` but the entity has a
    valid non-empty hvac_modes list, TARGET_TEMPERATURE and a finite target
    inside finite min/max limits. No hvac_mode is inferred from these data.
    """
    if state is None or getattr(state, "state", None) != "unknown":
        return False
    attributes = _state_attributes(state)
    raw_modes = attributes.get(_ATTR_HVAC_MODES)
    if not isinstance(raw_modes, (list, tuple)) or not raw_modes:
        return False
    if any(_normalized_text(mode) is None for mode in raw_modes):
        return False
    if not _feature_supported(state, ClimateEntityFeature.TARGET_TEMPERATURE):
        return False
    target = _finite_number(attributes.get(_ATTR_TARGET_TEMPERATURE))
    minimum = _finite_number(attributes.get(_ATTR_MIN_TEMP))
    maximum = _finite_number(attributes.get(_ATTR_MAX_TEMP))
    return (
        target is not None
        and minimum is not None
        and maximum is not None
        and minimum <= target <= maximum
    )


def climate_entity_available(
    state: State | None,
    template_version: str | None,
) -> bool:
    """Entity availability of one Climate pair: 2.1 adds `unknown` with data."""
    if _entity_available(state):
        return True
    return template_version == "2.1" and climate_unknown_with_valid_data(state)


def climate_fan_mode_list(state: State | None) -> tuple[str, ...] | None:
    """Return the projectable fan_modes list of Climate 2.1, or None.

    Same rules as the Dehumidifier list (§8B.2): HA order and exact values,
    1..6 items of at most 48 UTF-8 bytes, never a partial list.
    """
    raw_modes = _state_attributes(state).get(_ATTR_FAN_MODES)
    if (
        not isinstance(raw_modes, (list, tuple))
        or not 1 <= len(raw_modes) <= CLIMATE_MAX_FAN_MODES
    ):
        return None
    modes: list[str] = []
    for raw_mode in raw_modes:
        mode = _normalized_text(raw_mode)
        if mode is None or len(mode.encode("utf-8")) > _CLIMATE_LIST_ITEM_MAX_BYTES:
            return None
        modes.append(mode)
    return tuple(modes)


def _finite_number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return number


def _supported_features(state: State | None) -> int:
    raw = _state_attributes(state).get(_ATTR_SUPPORTED_FEATURES, 0)
    if isinstance(raw, bool) or not isinstance(raw, int):
        return 0
    return raw


def _feature_supported(
    state: State | None,
    feature: ClimateEntityFeature,
) -> bool:
    return bool(_supported_features(state) & int(feature))


def _number_value(
    *,
    key: str,
    supported: bool,
    entity_available: bool,
    raw: Any,
    positive: bool = False,
) -> AuxiliaryRuntimeValue:
    number = _finite_number(raw)
    value_available = (
        supported
        and entity_available
        and number is not None
        and (not positive or number > 0)
    )
    return AuxiliaryRuntimeValue(
        key=key,
        kind="number",
        supported=supported,
        available=value_available,
        number=number if value_available and number is not None else 0.0,
    )


def _text_value(
    *,
    key: str,
    supported: bool,
    entity_available: bool,
    raw: Any,
) -> AuxiliaryRuntimeValue:
    text = _normalized_text(raw)
    value_available = supported and entity_available and text is not None
    return AuxiliaryRuntimeValue(
        key=key,
        kind="text",
        supported=supported,
        available=value_available,
        text=text if value_available and text is not None else "",
    )


def light_supports_brightness(entity_id: str, state: State | None) -> bool:
    """Return whether one concrete light exposes a brightness-capable color mode."""
    if not entity_id.startswith("light.") or state is None:
        return False

    modes = _state_attributes(state).get(_ATTR_SUPPORTED_COLOR_MODES)
    if not isinstance(modes, (list, tuple, set, frozenset)):
        return False

    return any(
        _normalized_mode(mode) in _BRIGHTNESS_CAPABLE_LIGHT_MODES
        for mode in modes
    )


def _brightness_value(entity_id: str, state: State | None) -> AuxiliaryRuntimeValue:
    supported = light_supports_brightness(entity_id, state)
    if not supported or not _entity_available(state):
        return AuxiliaryRuntimeValue(
            key="brightness",
            kind="number",
            supported=supported,
            available=False,
        )

    raw = _state_attributes(state).get(_ATTR_BRIGHTNESS)
    brightness = _finite_number(raw)
    if brightness is None:
        return AuxiliaryRuntimeValue(
            key="brightness",
            kind="number",
            supported=True,
            available=False,
        )

    brightness = min(255.0, max(0.0, brightness))
    return AuxiliaryRuntimeValue(
        key="brightness",
        kind="number",
        supported=True,
        available=True,
        number=brightness * 100.0 / 255.0,
    )


# Lights 2.1 (§8.8, D063): white and colors.
_ATTR_COLOR_MODE = "color_mode"
_ATTR_COLOR_TEMP_KELVIN = "color_temp_kelvin"
_ATTR_MIN_COLOR_TEMP_KELVIN = "min_color_temp_kelvin"
_ATTR_MAX_COLOR_TEMP_KELVIN = "max_color_temp_kelvin"
_ATTR_HS_COLOR = "hs_color"
_ATTR_RGBWW_COLOR = "rgbww_color"
_COLOR_LIGHT_MODES = frozenset({"hs", "xy", "rgb", "rgbw", "rgbww"})
# §8.8 pct. 2: the white limits of a light with colors only.
_CONVERTED_WHITE_LIMITS = (2000, 6500)
# How far a reported color may be from a converted white, in points of
# saturation. The nearest color the page can send, hue 31 at full saturation,
# is 5.5 points from the 2000 K white.
_CONVERTED_WHITE_TOLERANCE = 4.0


def _light_modes(entity_id: str, state: State | None) -> frozenset[str]:
    """The supported color modes of one concrete light."""
    if not entity_id.startswith("light.") or state is None:
        return frozenset()
    modes = _state_attributes(state).get(_ATTR_SUPPORTED_COLOR_MODES)
    if not isinstance(modes, (list, tuple, set, frozenset)):
        return frozenset()
    return frozenset(_normalized_mode(mode) for mode in modes)


def light_supports_hues(entity_id: str, state: State | None) -> bool:
    """Return whether one concrete light has colors."""
    return bool(_light_modes(entity_id, state) & _COLOR_LIGHT_MODES)


def light_supports_white(entity_id: str, state: State | None) -> bool:
    """Tunable white: its own, or converted by HA for a light with colors."""
    modes = _light_modes(entity_id, state)
    return "color_temp" in modes or bool(modes & _COLOR_LIGHT_MODES)


def light_white_limits(entity_id: str, state: State | None) -> tuple[int, int] | None:
    """Return the white limits in kelvin, or None without a usable white."""
    if not light_supports_white(entity_id, state):
        return None
    if "color_temp" not in _light_modes(entity_id, state):
        return _CONVERTED_WHITE_LIMITS
    attributes = _state_attributes(state)
    minimum = _finite_number(attributes.get(_ATTR_MIN_COLOR_TEMP_KELVIN))
    maximum = _finite_number(attributes.get(_ATTR_MAX_COLOR_TEMP_KELVIN))
    if minimum is None or maximum is None or not 0 < minimum <= maximum:
        return None
    return round(minimum), round(maximum)


def _hs_point(hue: float, saturation: float) -> tuple[float, float]:
    angle = math.radians(hue)
    return saturation * math.cos(angle), saturation * math.sin(angle)


@cache
def _converted_whites() -> tuple[tuple[int, tuple[float, float]], ...]:
    """The colors HA sends for the whites of a light with colors only."""
    minimum, maximum = _CONVERTED_WHITE_LIMITS
    return tuple(
        (kelvin, _hs_point(*color_util.color_temperature_to_hs(kelvin)))
        for kelvin in range(minimum, maximum + 1, 50)
    )


def _converted_white_kelvin(hs_color: tuple[float, float]) -> int | None:
    """The white a color stands for, or None for a real color."""
    point = _hs_point(*hs_color)
    distance, kelvin = min(
        (math.dist(point, white), kelvin) for kelvin, white in _converted_whites()
    )
    return kelvin if distance <= _CONVERTED_WHITE_TOLERANCE else None


def _hs_color(state: State | None) -> tuple[float, float] | None:
    raw = _state_attributes(state).get(_ATTR_HS_COLOR)
    if not isinstance(raw, (list, tuple)) or len(raw) != 2:
        return None
    hue, saturation = _finite_number(raw[0]), _finite_number(raw[1])
    if (
        hue is None
        or saturation is None
        or not 0 <= hue <= 360
        or not 0 <= saturation <= 100
    ):
        return None
    return hue, saturation


def _light_white_now(
    entity_id: str,
    state: State | None,
) -> tuple[bool | None, int | None]:
    """(white rather than color, its kelvin) of a light that is on.

    None instead of the first value when the entity does not say. The white of
    a light with colors only is a color for HA; it is recognized here, and its
    kelvin is None when it cannot be estimated.
    """
    attributes = _state_attributes(state)
    mode = _normalized_mode(attributes.get(_ATTR_COLOR_MODE))
    if mode == "color_temp":
        kelvin = _finite_number(attributes.get(_ATTR_COLOR_TEMP_KELVIN))
        return True, round(kelvin) if kelvin is not None and kelvin > 0 else None
    if mode == "white":
        return True, None
    if mode not in _COLOR_LIGHT_MODES:
        return None, None
    if "color_temp" in _light_modes(entity_id, state):
        return False, None
    hs_color = _hs_color(state)
    kelvin = _converted_white_kelvin(hs_color) if hs_color is not None else None
    if kelvin is None and mode == "rgbww":
        # HA sends a white to such a light on its two white channels alone.
        channels = attributes.get(_ATTR_RGBWW_COLOR)
        if isinstance(channels, (list, tuple)) and len(channels) == 5:
            return not any(channels[:3]) and any(channels[3:]), None
    return kelvin is not None, kelvin


def _light_color_value(
    auxiliary: AuxiliaryValueManifest,
    entity_id: str,
    state: State | None,
) -> AuxiliaryRuntimeValue:
    """One white or color value of a Lights 2.1 control (Lights §8.8 pct. 2).

    color_mode is supported only by a light that has both, white and colors;
    a light with white only is always in white.
    """
    key = auxiliary.key
    hues = light_supports_hues(entity_id, state)
    white = light_supports_white(entity_id, state)
    available = _entity_available(state)
    lit = available and state is not None and state.state == "on"

    if key in ("min_color_temp_kelvin", "max_color_temp_kelvin"):
        # Also for a light that is off: the strip turns it on.
        limits = light_white_limits(entity_id, state)
        return _number_value(
            key=key,
            supported=white,
            entity_available=available,
            raw=None if limits is None else limits[key.startswith("max")],
        )
    if key == "hs_color":
        color = _hs_color(state) if lit else None
        return _text_value(
            key=key,
            supported=white,
            entity_available=lit,
            raw=None
            if color is None
            else f"{round(color[0]) % 360},{round(color[1])}",
        )
    is_white, kelvin = _light_white_now(entity_id, state) if lit else (None, None)
    if key == "color_mode":
        return _text_value(
            key=key,
            supported=hues,
            entity_available=lit,
            raw=None if is_white is None else ("white" if is_white else "color"),
        )
    if key == "color_temp_kelvin":
        return _number_value(
            key=key, supported=white, entity_available=lit, raw=kelvin
        )
    return AuxiliaryRuntimeValue(
        key=key, kind=auxiliary.kind, supported=False, available=False
    )


def _climate_hvac_modes_mask(
    state: State | None,
    *,
    entity_available: bool,
) -> AuxiliaryRuntimeValue:
    attributes = _state_attributes(state)
    supported = state is not None and _ATTR_HVAC_MODES in attributes
    raw_modes = attributes.get(_ATTR_HVAC_MODES)
    if (
        not supported
        or not entity_available
        or not isinstance(raw_modes, (list, tuple))
        or not raw_modes
    ):
        return AuxiliaryRuntimeValue(
            key="hvac_modes_mask",
            kind="number",
            supported=supported,
            available=False,
        )

    modes: list[str] = []
    for raw_mode in raw_modes:
        mode = _normalized_text(raw_mode)
        if mode is None:
            return AuxiliaryRuntimeValue(
                key="hvac_modes_mask",
                kind="number",
                supported=True,
                available=False,
            )
        modes.append(mode)

    mask = 0
    for mode in modes:
        bit = _CLIMATE_HVAC_MODE_BITS.get(mode)
        if bit is not None:
            mask |= 1 << bit

    return AuxiliaryRuntimeValue(
        key="hvac_modes_mask",
        kind="number",
        supported=True,
        available=True,
        number=float(mask),
    )


def _climate_fan_modes(state: State | None) -> tuple[str, ...] | None:
    raw_modes = _state_attributes(state).get(_ATTR_FAN_MODES)
    if not isinstance(raw_modes, (list, tuple)) or not raw_modes:
        return None

    modes: list[str] = []
    for raw_mode in raw_modes:
        mode = _normalized_text(raw_mode)
        if mode is None:
            return None
        modes.append(mode)
    return tuple(modes)


def _climate_fan_index(
    state: State | None,
    *,
    supported: bool,
    entity_available: bool,
) -> AuxiliaryRuntimeValue:
    modes = _climate_fan_modes(state)
    current = _normalized_text(_state_attributes(state).get(_ATTR_FAN_MODE))
    if (
        not supported
        or not entity_available
        or modes is None
        or current is None
        or modes.count(current) != 1
    ):
        return AuxiliaryRuntimeValue(
            key="fan_mode_index",
            kind="number",
            supported=supported,
            available=False,
        )

    return AuxiliaryRuntimeValue(
        key="fan_mode_index",
        kind="number",
        supported=True,
        available=True,
        number=float(modes.index(current) + 1),
    )


def _climate_fan_count(
    state: State | None,
    *,
    supported: bool,
    entity_available: bool,
) -> AuxiliaryRuntimeValue:
    modes = _climate_fan_modes(state)
    value_available = supported and entity_available and modes is not None
    return AuxiliaryRuntimeValue(
        key="fan_mode_count",
        kind="number",
        supported=supported,
        available=value_available,
        number=float(len(modes)) if value_available and modes is not None else 0.0,
    )


def _climate_temperature_unit(
    state: State | None,
    *,
    entity_available: bool,
    temperature_unit: str | None,
) -> AuxiliaryRuntimeValue:
    attributes = _state_attributes(state)
    raw_unit: Any = temperature_unit
    if raw_unit is None:
        raw_unit = attributes.get(_ATTR_TEMPERATURE_UNIT)
    if raw_unit is None:
        raw_unit = attributes.get(_ATTR_UNIT_OF_MEASUREMENT)
    unit = _normalized_text(raw_unit)
    supported = state is not None and unit is not None
    return AuxiliaryRuntimeValue(
        key="temperature_unit",
        kind="text",
        supported=supported,
        available=supported and entity_available,
        text=unit if supported and entity_available and unit is not None else "",
    )


def _climate_value(
    auxiliary: AuxiliaryValueManifest,
    state: State | None,
    *,
    temperature_unit: str | None,
    template_version: str | None = None,
) -> AuxiliaryRuntimeValue:
    attributes = _state_attributes(state)
    entity_available = climate_entity_available(state, template_version)
    key = auxiliary.key

    if key == "power_on" and auxiliary.kind == "number":
        raw_features = attributes.get(_ATTR_SUPPORTED_FEATURES)
        supported = (
            isinstance(raw_features, int)
            and not isinstance(raw_features, bool)
            and raw_features >= 0
            and bool(raw_features & int(ClimateEntityFeature.TURN_ON))
        )
        available = (
            supported and entity_available
            and bool(_normalized_text(getattr(state, "state", None)))
        )
        return AuxiliaryRuntimeValue(
            key=key,
            kind="number",
            supported=supported,
            available=available,
            number=1.0 if available else 0.0,
        )

    if key == "hvac_modes_mask" and auxiliary.kind == "number":
        return _climate_hvac_modes_mask(
            state,
            entity_available=entity_available,
        )

    if key == "target_temperature" and auxiliary.kind == "number":
        supported = _feature_supported(
            state,
            ClimateEntityFeature.TARGET_TEMPERATURE,
        )
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_TARGET_TEMPERATURE),
        )

    if key == "current_temperature" and auxiliary.kind == "number":
        supported = state is not None and _ATTR_CURRENT_TEMPERATURE in attributes
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_CURRENT_TEMPERATURE),
        )

    if key == "min_temp" and auxiliary.kind == "number":
        supported = state is not None and _ATTR_MIN_TEMP in attributes
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_MIN_TEMP),
        )

    if key == "max_temp" and auxiliary.kind == "number":
        supported = state is not None and _ATTR_MAX_TEMP in attributes
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_MAX_TEMP),
        )

    if key == "target_temp_step" and auxiliary.kind == "number":
        supported = state is not None and _ATTR_TARGET_TEMP_STEP in attributes
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_TARGET_TEMP_STEP),
            positive=True,
        )

    if key == "temperature_unit" and auxiliary.kind == "text":
        return _climate_temperature_unit(
            state,
            entity_available=entity_available,
            temperature_unit=temperature_unit,
        )

    fan_supported = _feature_supported(state, ClimateEntityFeature.FAN_MODE)
    if key == "fan_mode" and auxiliary.kind == "text":
        return _text_value(
            key=key,
            supported=fan_supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_FAN_MODE),
        )

    if key == "fan_mode_index" and auxiliary.kind == "number":
        return _climate_fan_index(
            state,
            supported=fan_supported,
            entity_available=entity_available,
        )

    if template_version == "2.1" and key == "fan_mode_count" and auxiliary.kind == "number":
        # §8A.7: available only for a fully valid list of 1..6 modes.
        fan_list = (
            climate_fan_mode_list(state)
            if fan_supported and entity_available
            else None
        )
        return AuxiliaryRuntimeValue(
            key=key,
            kind="number",
            supported=fan_supported,
            available=fan_list is not None,
            number=float(len(fan_list)) if fan_list is not None else 0.0,
        )

    if (
        template_version == "2.1"
        and key.startswith("fan_mode_")
        and auxiliary.kind == "text"
        and key[len("fan_mode_"):].isdigit()
    ):
        slot = int(key[len("fan_mode_"):])
        fan_list = (
            climate_fan_mode_list(state)
            if fan_supported and entity_available
            else None
        )
        available = fan_list is not None and 1 <= slot <= len(fan_list)
        return AuxiliaryRuntimeValue(
            key=key,
            kind="text",
            supported=fan_supported,
            available=available,
            text=fan_list[slot - 1] if available and fan_list is not None else "",
        )

    if key == "fan_mode_count" and auxiliary.kind == "number":
        return _climate_fan_count(
            state,
            supported=fan_supported,
            entity_available=entity_available,
        )

    if key == "hvac_action" and auxiliary.kind == "text":
        supported = state is not None and _ATTR_HVAC_ACTION in attributes
        return _text_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_HVAC_ACTION),
        )

    if key == "current_humidity" and auxiliary.kind == "number":
        supported = state is not None and _ATTR_CURRENT_HUMIDITY in attributes
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_CURRENT_HUMIDITY),
        )

    range_supported = _feature_supported(
        state,
        ClimateEntityFeature.TARGET_TEMPERATURE_RANGE,
    )
    if key == "target_temp_low" and auxiliary.kind == "number":
        return _number_value(
            key=key,
            supported=range_supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_TARGET_TEMP_LOW),
        )

    if key == "target_temp_high" and auxiliary.kind == "number":
        return _number_value(
            key=key,
            supported=range_supported,
            entity_available=entity_available,
            raw=attributes.get(_ATTR_TARGET_TEMP_HIGH),
        )

    return AuxiliaryRuntimeValue(
        key=auxiliary.key,
        kind=auxiliary.kind,
        supported=False,
        available=False,
    )


def _humidifier_feature_supported(
    state: State | None,
    feature: HumidifierEntityFeature,
) -> bool:
    return bool(_supported_features(state) & int(feature))


def _dehumidifier_modes(
    state: State | None,
    *,
    supported: bool,
    entity_available: bool,
) -> tuple[str, ...] | None:
    if not supported or not entity_available:
        return None

    raw_modes = _state_attributes(state).get(ATTR_AVAILABLE_MODES)
    if not isinstance(raw_modes, (list, tuple)) or not 1 <= len(raw_modes) <= 6:
        return None

    modes: list[str] = []
    for raw_mode in raw_modes:
        mode = _normalized_text(raw_mode)
        if mode is None or len(mode.encode("utf-8")) > 48:
            return None
        modes.append(mode)
    return tuple(modes)


def _dehumidifier_value(
    auxiliary: AuxiliaryValueManifest,
    state: State | None,
) -> AuxiliaryRuntimeValue:
    attributes = _state_attributes(state)
    entity_available = _entity_available(state)
    key = auxiliary.key

    if key == "target_humidity" and auxiliary.kind == "number":
        supported = state is not None and ATTR_HUMIDITY in attributes
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(ATTR_HUMIDITY),
        )

    if key == "current_humidity" and auxiliary.kind == "number":
        supported = (
            state is not None
            and ATTR_HUMIDIFIER_CURRENT_HUMIDITY in attributes
        )
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(ATTR_HUMIDIFIER_CURRENT_HUMIDITY),
        )

    if key == "min_humidity" and auxiliary.kind == "number":
        supported = state is not None
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(ATTR_MIN_HUMIDITY, DEFAULT_MIN_HUMIDITY),
        )

    if key == "max_humidity" and auxiliary.kind == "number":
        supported = state is not None
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(ATTR_MAX_HUMIDITY, DEFAULT_MAX_HUMIDITY),
        )

    if key == "target_humidity_step" and auxiliary.kind == "number":
        supported = state is not None and ATTR_TARGET_HUMIDITY_STEP in attributes
        return _number_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(ATTR_TARGET_HUMIDITY_STEP),
            positive=True,
        )

    modes_supported = _humidifier_feature_supported(
        state,
        HumidifierEntityFeature.MODES,
    )
    if key == "mode" and auxiliary.kind == "text":
        return _text_value(
            key=key,
            supported=modes_supported,
            entity_available=entity_available,
            raw=attributes.get("mode"),
        )

    modes = _dehumidifier_modes(
        state,
        supported=modes_supported,
        entity_available=entity_available,
    )
    if key == "mode_count" and auxiliary.kind == "number":
        return AuxiliaryRuntimeValue(
            key=key,
            kind="number",
            supported=modes_supported,
            available=modes is not None,
            number=float(len(modes)) if modes is not None else 0.0,
        )

    if (
        key.startswith("mode_")
        and auxiliary.kind == "text"
        and key[5:].isdigit()
    ):
        slot = int(key[5:])
        available = modes is not None and 1 <= slot <= len(modes)
        return AuxiliaryRuntimeValue(
            key=key,
            kind="text",
            supported=modes_supported,
            available=available,
            text=modes[slot - 1] if available and modes is not None else "",
        )

    if key == "action" and auxiliary.kind == "text":
        supported = state is not None and ATTR_ACTION in attributes
        return _text_value(
            key=key,
            supported=supported,
            entity_available=entity_available,
            raw=attributes.get(ATTR_ACTION),
        )

    return AuxiliaryRuntimeValue(
        key=auxiliary.key,
        kind=auxiliary.kind,
        supported=False,
        available=False,
    )


_DEHUMIDIFIER_FAN_KEYS = frozenset(
    {"fan_option_kind", "fan_option", "fan_option_count"}
    | {f"fan_option_{slot}" for slot in range(1, 7)}
)


def _dehumidifier_fan_value(
    auxiliary: AuxiliaryValueManifest,
    fan: AssociatedFan | None,
) -> AuxiliaryRuntimeValue:
    """Dehumidifier 2.1 associated fan values (§8B.6).

    Without an associated fan, or with an available fan without valid
    options, the values are unsupported. An unavailable associated fan keeps
    them supported and unavailable.
    """
    key = auxiliary.key
    unsupported = AuxiliaryRuntimeValue(
        key=key, kind=auxiliary.kind, supported=False, available=False
    )
    if fan is None:
        return unsupported
    if not fan_available(fan.state):
        return AuxiliaryRuntimeValue(
            key=key, kind=auxiliary.kind, supported=True, available=False
        )
    options = fan_options(fan.state)
    if options is None:
        return unsupported

    if key == "fan_option_kind" and auxiliary.kind == "text":
        return AuxiliaryRuntimeValue(
            key=key, kind="text", supported=True, available=True, text=options.kind
        )
    if key == "fan_option" and auxiliary.kind == "text":
        current = options.current
        return AuxiliaryRuntimeValue(
            key=key,
            kind="text",
            supported=True,
            available=current is not None,
            text=current or "",
        )
    if key == "fan_option_count" and auxiliary.kind == "number":
        return AuxiliaryRuntimeValue(
            key=key,
            kind="number",
            supported=True,
            available=True,
            number=float(len(options.options)),
        )
    if auxiliary.kind == "text" and key[len("fan_option_"):].isdigit():
        slot = int(key[len("fan_option_"):])
        available = 1 <= slot <= len(options.options)
        return AuxiliaryRuntimeValue(
            key=key,
            kind="text",
            supported=True,
            available=available,
            text=options.options[slot - 1] if available else "",
        )
    return unsupported


def resolve_auxiliary_runtime_values(
    control: ControlManifest,
    entity_id: str,
    state: State | None,
    *,
    template: str | None = None,
    template_version: str | None = None,
    temperature_unit: str | None = None,
    fan: AssociatedFan | None = None,
) -> tuple[AuxiliaryRuntimeValue, ...]:
    """Resolve declared auxiliary values without changing primary state semantics."""
    values: list[AuxiliaryRuntimeValue] = []
    for auxiliary in control.auxiliary_values:
        if (
            template == "climate"
            and template_version in ("1.0", "2.0", "2.1")
            and entity_id.startswith("climate.")
        ):
            values.append(
                _climate_value(
                    auxiliary,
                    state,
                    temperature_unit=temperature_unit,
                    template_version=template_version,
                )
            )
            continue
        if (
            template == "dehumidifier"
            and template_version in ("2.0", "2.1")
            and entity_id.startswith("humidifier.")
        ):
            if template_version == "2.1" and auxiliary.key in _DEHUMIDIFIER_FAN_KEYS:
                values.append(_dehumidifier_fan_value(auxiliary, fan))
            else:
                values.append(_dehumidifier_value(auxiliary, state))
            continue
        if (
            template == "lights"
            and template_version == "2.1"
            and auxiliary.key != "brightness"
        ):
            values.append(_light_color_value(auxiliary, entity_id, state))
            continue
        values.append(_resolve_auxiliary_value(auxiliary, entity_id, state))
    return tuple(values)


def _resolve_auxiliary_value(
    auxiliary: AuxiliaryValueManifest,
    entity_id: str,
    state: State | None,
) -> AuxiliaryRuntimeValue:
    if auxiliary.key == "brightness" and auxiliary.kind == "number":
        return _brightness_value(entity_id, state)

    return AuxiliaryRuntimeValue(
        key=auxiliary.key,
        kind=auxiliary.kind,
        supported=False,
        available=False,
    )


def auxiliary_value_supported(
    control: ControlManifest,
    entity_id: str,
    state: State | None,
    value_key: str,
) -> bool:
    """Return runtime support for one declared auxiliary value."""
    return any(
        value.key == value_key and value.supported
        for value in resolve_auxiliary_runtime_values(control, entity_id, state)
    )

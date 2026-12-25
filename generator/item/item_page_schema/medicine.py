from __future__ import annotations

from typing import Any

from ..cache import game_path
from ..schema_common import (
    FieldExtractor,
    field,
)
from .default import FIELDS as DEFAULT_FIELDS


def _healing_status_effects(
    properties: dict[str, Any],
    context: dict[str, Any],
):
    references = properties.get("StatusEffects")

    if not isinstance(references, list):
        return

    asset_cache = context.get("asset_cache")

    if asset_cache is None:
        return

    for reference in references:
        object_path = game_path(reference)

        if not object_path:
            continue

        effect_path = asset_cache.game_object(object_path)

        if effect_path is None:
            continue

        effect_properties = asset_cache.properties(effect_path)

        if "HealingValue" in effect_properties:
            yield effect_properties


def _status_effect_field(key: str) -> FieldExtractor:
    def extract(properties, context):
        for effect in _healing_status_effects(properties, context):
            value = effect.get(key)

            if value is not None and value != "":
                return value

        return ""

    return extract


FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Healing Value": _status_effect_field("HealingValue"),
    "Healing Duration": _status_effect_field("Duration"),
    "Healing Interval": _status_effect_field("Interval"),
    "Healing Cancelled by Damage": _status_effect_field("bIsCancelledByDamage"),
    "Damage Cancellation Threshold": _status_effect_field("CancelDamageThreshold"),
    "Animated Usage": field("AnimatedUsage"),
}

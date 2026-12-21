import re

from ..cache import game_path
from .common import (
    FieldExtractor,
    context_field,
    field,
    tier,
)


def _format_number(value, *, signed=False):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)

    return f"{number:+g}" if signed else f"{number:g}"


def effects(
    properties,
    context,
):
    results = []

    for label, key in (
        ("Health", "HealthBonus"),
        ("Health Regen", "HealthRegen"),
        ("Stamina", "StaminaBonus"),
        ("Stamina Regen", "StaminaRegen"),
    ):
        value = properties.get(key)

        if value is not None:
            results.append(f"{label}: {_format_number(value, signed=True)}")

    references = properties.get("ActiveFoodStatusEffects")
    assets = context.get("asset_cache")

    if isinstance(references, list) and assets is not None:
        for reference in references:
            path = assets.game_object(game_path(reference))

            if path is None:
                continue

            effect = assets.properties(path)

            action = effect.get("ActionType", "")
            modifier = effect.get("ModifierType", "")
            value = effect.get("Value")

            if not action or value is None:
                continue

            action = action.rsplit("::", 1)[-1]
            action = re.sub(r"Modifier$", "", action)
            action = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", action)

            if modifier.rsplit("::", 1)[-1] == "AccumulativeMultiplier":
                try:
                    display_value = f"{float(value) * 100:+g}%"
                except (TypeError, ValueError):
                    display_value = str(value)
            else:
                display_value = str(value)

            results.append(f"{action}: {display_value}")

    return "\n".join(results)


FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Description": field("Description"),
    "Tier": tier,
    "Acquisition Hint": field("AcquisitionHint"),
    "Nutrition Duration": lambda properties, _context: (
        f"{_format_number(properties['NutritionDurationHours'])} hours"
        if properties.get("NutritionDurationHours") is not None
        else ""
    ),
    "Effects": effects,
}

import re

from ..cache import game_path
from .common import (
    FieldExtractor,
    context_field,
    field,
    tier,
)


def status_effects(
    properties,
    context,
):
    references = properties.get("ActiveFoodStatusEffects")

    if not isinstance(references, list):
        return ""

    assets = context.get("asset_cache")

    if assets is None:
        return ""

    results = []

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

    return "<br>".join(results)


FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Description": field("Description"),
    "Tier": tier,
    "Acquisition Hint": field("AcquisitionHint"),
    "Status Effects": status_effects,
}

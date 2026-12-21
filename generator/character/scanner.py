from __future__ import annotations

import re
from typing import Any

from .cache import CharacterCache

CAMEL_CASE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def text_value(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, dict):
        for key in (
            "LocalizedString",
            "SourceString",
            "Value",
            "ObjectName",
            "AssetPathName",
            "ObjectPath",
        ):
            nested = value.get(key)

            if isinstance(nested, str) and nested.strip():
                return nested.strip()

    return ""


def reference_path(value: Any) -> str:
    if isinstance(value, str):
        raw = value
    elif isinstance(value, dict):
        raw = next(
            (
                value[key]
                for key in ("ObjectPath", "AssetPathName", "ObjectName")
                if isinstance(value.get(key), str)
            ),
            "",
        )
    else:
        return ""

    if not raw:
        return ""

    if raw.count("'") >= 2:
        raw = raw.split("'", 2)[1]

    if raw.startswith("/Game/"):
        return raw.split(".", 1)[0]

    return ""


def reference_name(value: Any) -> str:
    path = reference_path(value)

    if path:
        return path.rsplit("/", 1)[-1]

    if isinstance(value, dict):
        raw = value.get("ObjectName", "")
        if isinstance(raw, str):
            return raw.rsplit("'", 1)[-1].removesuffix("_C")

    return ""


def enum_value(value: Any) -> str:
    if not isinstance(value, str):
        return ""

    return value.rsplit("::", 1)[-1]


def readable_name(value: str) -> str:
    value = value.removesuffix("StatusEffect")
    value = value.removesuffix("MoraleFactor")
    value = value.removesuffix("Trait")
    value = value.removesuffix("Injury")
    return CAMEL_CASE.sub(" ", value).strip()


def _category_name(
    cache: CharacterCache,
    reference: Any,
    categories: dict[str, str],
) -> str:
    path = reference_path(reference)

    if not path:
        return ""

    key = path.rsplit("/", 1)[-1]

    if key in categories:
        return categories[key]

    return readable_name(key)


def discover_morale_categories(cache: CharacterCache) -> dict[str, str]:
    result = {}

    for path in cache.morale_categories():
        props = cache.properties(path)
        name = text_value(props.get("Name")) or readable_name(path.stem)
        result[path.stem] = name

    return result


def discover_morale_factors(cache: CharacterCache) -> list[dict[str, Any]]:
    categories = discover_morale_categories(cache)
    result = []

    for path in cache.morale_factors():
        props = cache.properties(path)

        if not props:
            continue

        category_ref = props.get("Category")

        result.append(
            {
                "name": text_value(props.get("Name")) or readable_name(path.stem),
                "description": text_value(props.get("Description")),
                "flavor": text_value(props.get("FlavorText")),
                "value": props.get("Value", ""),
                "category": _category_name(cache, category_ref, categories),
                "duration": props.get("DaysDuration", ""),
                "source": path.stem,
            }
        )

    return sorted(
        result, key=lambda item: (item["category"].casefold(), item["name"].casefold())
    )


def discover_status_effects(cache: CharacterCache) -> dict[str, dict[str, Any]]:
    result = {}

    for path in cache.status_effects():
        props = cache.properties(path)

        if not props:
            continue

        relative = path.relative_to(cache.status_effects_root)
        category = relative.parts[0] if len(relative.parts) > 1 else "Other"

        effect_type = ""

        if category == "HappinessStatusEffects":
            effect_type = next(
                (
                    part
                    for part in relative.parts[1:-1]
                    if part.casefold() in ("positive", "negative")
                ),
                "",
            ).title()

        category_names = {
            "Alcohol": "Alcohol",
            "AnimalStress": "Animal Stress",
            "DeathChanceStatusEffects": "Death Chance",
            "Food": "Food",
            "HappinessStatusEffects": "Happiness",
            "Hunger": "Hunger",
            "InjuryStatusEffects": "Injury",
            "MoraleStatusEffects": "Morale",
            "Sleep": "Sleep",
            "Traits": "Traits",
            "WinterStatusEffects": "Winter",
        }

        result[path.stem] = {
            "name": readable_name(path.stem),
            "category": category_names.get(category, readable_name(category)),
            "type": effect_type,
            "action": enum_value(props.get("ActionType")),
            "modifier": enum_value(props.get("ModifierType")),
            "value": props.get("Value", ""),
            "death_chance": props.get("DeathChance", ""),
            "damage_type": reference_name(props.get("DamageTypeModified")),
            "stat_type": enum_value(props.get("StatType")),
            "stress_factor": text_value(props.get("StressFactorName")),
            "stress_value": props.get("StressValue", ""),
            "permanent": props.get("bPermanent", ""),
            "morale_factor": reference_name(props.get("MoraleFactor")),
            "stacking": enum_value(props.get("StackingMode")),
            "duration": props.get("Duration", ""),
            "source": path.stem,
        }

    return result


def discover_injuries(
    cache: CharacterCache,
    status_effects: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    result = []

    for path in cache.injuries():
        props = cache.properties(path)

        if not props:
            continue

        raw_effects = props.get("StatusEffects")
        effects = []

        if isinstance(raw_effects, list):
            for reference in raw_effects:
                name = reference_name(reference)

                if not name:
                    continue

                effect = status_effects.get(name)
                effects.append(
                    {
                        "name": effect["name"] if effect else readable_name(name),
                        "source": name,
                    }
                )

        result.append(
            {
                "name": text_value(props.get("DisplayName"))
                or readable_name(path.stem),
                "description": text_value(props.get("Description")),
                "effects": effects,
                "source": path.stem,
            }
        )

    return sorted(result, key=lambda item: item["name"].casefold())


def discover_food_effect_usage(
    cache: CharacterCache,
    status_effects: dict[str, dict[str, Any]],
) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}

    for path in cache.food_items():
        props = cache.properties(path)
        item_name = text_value(props.get("Name")) or readable_name(path.stem)
        references = props.get("ActiveFoodStatusEffects")

        if not isinstance(references, list):
            continue

        for reference in references:
            name = reference_name(reference)

            if not name:
                continue

            result.setdefault(name, []).append(item_name)

    for items in result.values():
        items.sort(key=str.casefold)

    return result


def discover_character_data(cache: CharacterCache) -> dict[str, Any]:
    effects = discover_status_effects(cache)

    return {
        "morale": discover_morale_factors(cache),
        "injuries": discover_injuries(cache, effects),
        "status_effects": effects,
        "food_usage": discover_food_effect_usage(cache, effects),
    }

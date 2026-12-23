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
            raw = raw.rsplit("'", 1)[-1]
            return raw.split(".", 1)[0].removesuffix("_C")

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

        category_path = reference_path(props.get("Category"))
        category_key = category_path.rsplit("/", 1)[-1] if category_path else ""

        result.append(
            {
                "name": text_value(props.get("Name")) or readable_name(path.stem),
                "description": text_value(props.get("Description")),
                "flavor": text_value(props.get("FlavorText")),
                "value": props.get("Value", ""),
                "category": categories.get(category_key, readable_name(category_key)),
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
        category = CAMEL_CASE.sub(
            " ",
            category.removesuffix("StatusEffects"),
        ).strip()

        result[path.stem] = {
            "name": readable_name(path.stem),
            "category": category,
            "action": enum_value(props.get("ActionType")),
            "modifier": enum_value(props.get("ModifierType")),
            "value": props.get("Value", ""),
            "death_chance": props.get("DeathChance", ""),
            "damage_type": reference_name(props.get("DamageTypeModified")),
            "stat_type": enum_value(props.get("StatType")),
            "healing_value": props.get("HealingValue", ""),
            "storage_rows": props.get("BonusStorageRows", ""),
            "stress_factor": text_value(props.get("StressFactorName")),
            "stress_value": props.get("StressValue", ""),
            "morale_factor": reference_name(props.get("MoraleFactor")),
            "stacking": enum_value(props.get("StackingMode")),
            "duration": props.get("Duration", ""),
            "permanent": props.get("bPermanent"),
            "source": path.stem,
        }

    return result


def _format_numeric_value(value: Any, modifier: str) -> str:
    if isinstance(value, (int, float)):
        if modifier == "AccumulativeMultiplier":
            return f"{value * 100:+g}%"
        return f"{value:+g}"

    return str(value)


def _format_status_effect(
    effect: dict[str, Any],
    morale_values: dict[str, Any],
) -> str:
    modifier = effect.get("modifier", "")
    value = effect.get("value", "")
    action = effect.get("action", "")
    stat = effect.get("stat_type", "")
    damage_type = effect.get("damage_type", "")

    if damage_type and action:
        key = f"{damage_type} {action}"
    else:
        key = action or stat

    if key and value not in ("", None):
        return f"{key}: {_format_numeric_value(value, modifier)}"

    morale_factor = effect.get("morale_factor", "")
    if morale_factor:
        morale_value = morale_values.get(morale_factor)
        if isinstance(morale_value, (int, float)):
            formatted_value = _format_numeric_value(morale_value, "Bonus")
            return f"Morale: {formatted_value}"
        return "Morale: value unavailable"

    healing_value = effect.get("healing_value", "")
    if healing_value not in ("", None):
        formatted_value = _format_numeric_value(healing_value, "Bonus")
        return f"HealingValue: {formatted_value}"

    storage_rows = effect.get("storage_rows", "")
    if storage_rows not in ("", None):
        formatted_value = _format_numeric_value(storage_rows, "Bonus")
        return f"BonusStorageRows: {formatted_value}"

    death_chance = effect.get("death_chance", "")
    if death_chance not in ("", None):
        return f"DeathChance: {death_chance}"

    return "Modifier value unavailable"


def discover_character_traits(
    cache: CharacterCache,
    status_effects: dict[str, dict[str, Any]],
    morale_values: dict[str, Any],
) -> list[dict[str, Any]]:
    raw_traits = []

    for path in cache.traits():
        props = cache.properties(path)

        if not props:
            continue

        raw_traits.append(
            {
                "source": path.stem,
                "name": text_value(props.get("Name")) or readable_name(path.stem),
                "properties": props,
            }
        )

    names = {trait["source"]: trait["name"] for trait in raw_traits}

    result = []

    for trait in raw_traits:
        props = trait["properties"]
        skill_modifiers = []

        raw_modifiers = props.get("SkillModifiers")

        if isinstance(raw_modifiers, list):
            for modifier in raw_modifiers:
                if not isinstance(modifier, dict):
                    continue

                skill = enum_value(modifier.get("Key"))
                value = modifier.get("Value")

                if not skill or not isinstance(value, (int, float)):
                    continue

                skill = readable_name(skill)
                skill_modifiers.append(
                    {
                        "skill": skill,
                        "value": value,
                        "display": f"{skill}: {value:+g}",
                    }
                )

        linked_effects = []
        seen_effects = set()
        raw_effects = props.get("StatusEffects")

        if isinstance(raw_effects, list):
            for reference in raw_effects:
                name = reference_name(reference)

                if not name or name in seen_effects:
                    continue

                seen_effects.add(name)
                effect = status_effects.get(name)

                linked_effects.append(
                    {
                        "name": effect["name"] if effect else readable_name(name),
                        "description": (
                            _format_status_effect(effect, morale_values)
                            if effect
                            else "Effect definition not found in extracted assets."
                        ),
                        "source": name,
                    }
                )

        incompatible = []
        raw_incompatible = props.get("IncompatibleTraits")

        if isinstance(raw_incompatible, list):
            for reference in raw_incompatible:
                name = reference_name(reference)

                if not name:
                    continue

                display = names.get(name, readable_name(name))

                if display not in incompatible:
                    incompatible.append(display)

        result.append(
            {
                "name": trait["name"],
                "source": trait["source"],
                "properties": props,
                "skill_modifiers": skill_modifiers,
                "status_effects": linked_effects,
                "incompatible_traits": incompatible,
            }
        )

    return sorted(result, key=lambda item: item["name"].casefold())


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


def discover_food_effect_usage(cache: CharacterCache) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}

    for path in cache.food_items():
        props = cache.properties(path)
        item_name = text_value(props.get("Name")) or readable_name(path.stem)

        for reference in props["ActiveFoodStatusEffects"]:
            name = reference_name(reference)

            if name:
                result.setdefault(name, []).append(item_name)

    for items in result.values():
        items.sort(key=str.casefold)

    return result


def discover_character_data(cache: CharacterCache) -> dict[str, Any]:
    effects = discover_status_effects(cache)
    morale = discover_morale_factors(cache)
    morale_values = {factor["source"]: factor["value"] for factor in morale}

    return {
        "morale": morale,
        "injuries": discover_injuries(cache, effects),
        "status_effects": effects,
        "traits": discover_character_traits(cache, effects, morale_values),
        "food_usage": discover_food_effect_usage(cache),
    }

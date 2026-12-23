from __future__ import annotations

import re
from typing import Any

from .cache import CharacterCache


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


def asset_name(value: str) -> str:
    """Remove asset-type suffixes without changing identifier spelling."""
    for suffix in ("StatusEffect", "MoraleFactor", "Trait", "Injury"):
        value = value.removesuffix(suffix)
    return value


def discover_morale_categories(cache: CharacterCache) -> dict[str, str]:
    result = {}

    for path in cache.morale_categories():
        result[path.stem] = asset_name(path.stem)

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
                "name": asset_name(path.stem),
                "description": text_value(props.get("Description")),
                "flavor": text_value(props.get("FlavorText")),
                "value": props.get("Value", ""),
                "category": categories.get(category_key, asset_name(category_key)),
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
        category = category.removesuffix("StatusEffects")

        result[path.stem] = {
            "name": asset_name(path.stem),
            "category": category,
            "action": enum_value(props.get("ActionType")),
            "modifier": enum_value(props.get("ModifierType")),
            "value": props.get("Value", ""),
            "death_chance": props.get("DeathChance", ""),
            "damage_type": reference_name(props.get("DamageTypeModified")),
            "stat_type": enum_value(props.get("StatType")),
            "healing_value": props.get("HealingValue", ""),
            "stamina_bonus": props.get("StaminaBonusValue", ""),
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
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if modifier == "AccumulativeMultiplier":
            return f"{value * 100:+g}%"
        return f"{value:+g}"

    return str(value)


def _humanize_identifier(value: str) -> str:
    """Turn enum and asset identifiers into readable labels."""
    value = value.rsplit("::", 1)[-1]
    value = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", value)
    return value.strip()


def _format_status_effect(
    effect: dict[str, Any],
    morale_values: dict[str, Any],
) -> str:
    modifier = effect.get("modifier", "")
    value = effect.get("value", "")
    action = effect.get("action", "")
    stat = effect.get("stat_type", "")
    damage_type = effect.get("damage_type", "")

    key = (
        f"{_humanize_identifier(damage_type)} {_humanize_identifier(action)}"
        if damage_type and action
        else _humanize_identifier(action or stat)
    )

    if key and value not in ("", None):
        return f"{key}: {_format_numeric_value(value, modifier)}"

    morale_factor = effect.get("morale_factor", "")
    if morale_factor:
        morale_value = morale_values.get(morale_factor)
        if isinstance(morale_value, (int, float)):
            return f"Morale: {_format_numeric_value(morale_value, 'Bonus')}"
        return "Morale: value unavailable"

    for property_name, label in (
        ("healing_value", "Healing"),
        ("stamina_bonus", "Stamina bonus"),
        ("storage_rows", "Bonus storage rows"),
        ("death_chance", "Death chance"),
    ):
        special_value = effect.get(property_name, "")
        if special_value not in ("", None):
            return f"{label}: {_format_numeric_value(special_value, 'Bonus')}"

    stress_value = effect.get("stress_value", "")
    if stress_value not in ("", None):
        stress_factor = effect.get("stress_factor", "")
        label = _humanize_identifier(stress_factor) if stress_factor else "Stress"
        return f"{label}: {_format_numeric_value(stress_value, 'Bonus')}"

    return "Modifier value unavailable"


def discover_character_traits(
    cache: CharacterCache,
    status_effects: dict[str, dict[str, Any]],
    morale_values: dict[str, Any],
) -> list[dict[str, Any]]:
    trait_paths = []
    trait_names = {}

    for path in cache.traits():
        props = cache.properties(path)

        if not props:
            continue

        name = text_value(props.get("Name")) or asset_name(path.stem)
        trait_paths.append((path, name))
        trait_names[path.stem] = name

    result = []

    for path, trait_name in trait_paths:
        props = cache.properties(path)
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
                        "name": effect["name"] if effect else asset_name(name),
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

                display = trait_names.get(name, asset_name(name))

                if display not in incompatible:
                    incompatible.append(display)

        result.append(
            {
                "name": trait_name,
                "source": path.stem,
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
                        "name": effect["name"] if effect else asset_name(name),
                        "description": (
                            _format_status_effect(effect, {})
                            if effect
                            else "Effect definition not found in extracted assets."
                        ),
                        "source": name,
                    }
                )

        result.append(
            {
                "name": asset_name(path.stem),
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
        item_name = text_value(props.get("Name")) or asset_name(path.stem)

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

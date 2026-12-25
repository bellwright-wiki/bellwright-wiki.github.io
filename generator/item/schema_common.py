from __future__ import annotations

import os
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

FieldExtractor = Callable[[dict[str, Any], dict[str, Any]], Any]
VALUE_KEYS = (
    "LocalizedString",
    "CultureInvariantString",
    "SourceString",
    "AssetPathName",
    "ObjectPath",
    "ObjectName",
    "Value",
)


def extract_value(properties, key):
    value = properties.get(key)

    if not isinstance(value, dict):
        return value

    for k in VALUE_KEYS:
        v = value.get(k)

        if v not in (None, ""):
            return v

    return None


def nested_value(
    properties: dict[str, Any],
    keys: tuple[str, ...],
    fallback: Any = "",
) -> Any:
    value: Any = properties

    for key in keys:
        if not isinstance(value, dict):
            return fallback

        value = value.get(key)

    return fallback if value is None else value


def asset_reference_name(value):
    if isinstance(value, dict):
        value = next(
            (
                value.get(k)
                for k in (
                    "ObjectPath",
                    "AssetPathName",
                    "ObjectName",
                )
                if value.get(k)
            ),
            None,
        )

    if not isinstance(value, str) or not value:
        return ""

    if value.startswith("/Game/"):
        value = value.rsplit("/", 1)[-1].split(".", 1)[0]
    else:
        value = value.rsplit("'", 1)[-1]

    return value.removesuffix("_C")


def enum_value(value):
    return value.rsplit("::", 1)[-1] if isinstance(value, str) else ""


def required_skill_value(value):
    if not isinstance(value, list):
        return ""

    out = []

    for r in value:
        if (
            isinstance(r, dict)
            and r.get("Key") is not None
            and r.get("Value") is not None
        ):
            out.append(f"{str(r['Key']).rsplit('::', 1)[-1]}: {r['Value']}")

    return "\n".join(out)


def nonzero_value(value):
    if value in (None, "", 0, 0.0, "0"):
        return ""

    return value


def inventory_size(properties, _context):
    volume = properties.get("Volume")

    if not isinstance(volume, dict):
        return ""

    width = volume.get("X")
    height = volume.get("Y")

    if width is None or height is None:
        return ""

    return f"{width} × {height}"


def healing_status_effects(
    properties: dict[str, Any],
    context: dict[str, Any],
):
    from .cache import game_path

    references = properties.get("StatusEffects")
    asset_cache = context.get("asset_cache")

    if not isinstance(references, list) or asset_cache is None:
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


def healing_status_effect_field(key: str) -> FieldExtractor:
    def extract(properties, context):
        for effect in healing_status_effects(properties, context):
            value = effect.get(key)

            if value is not None and value != "":
                return value

        return ""

    return extract


def food_effects(properties, context):
    """Format effects referenced by an item's ActiveFoodStatusEffects."""
    from .cache import game_path

    references = properties.get("ActiveFoodStatusEffects")
    asset_cache = context.get("asset_cache")

    if not isinstance(references, list) or asset_cache is None:
        return ""

    results = []

    for reference in references:
        object_path = game_path(reference)
        if not object_path:
            continue

        effect_path = asset_cache.game_object(object_path)
        if effect_path is None:
            continue

        effect = asset_cache.properties(effect_path)
        action = effect.get("ActionType", "")
        modifier = effect.get("ModifierType", "")
        value = effect.get("Value")

        if not action or value is None:
            continue

        action = action.rsplit("::", 1)[-1]
        action = re.sub(r"Modifier$", "", action)
        action = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", action)

        if (
            isinstance(modifier, str)
            and modifier.rsplit("::", 1)[-1] == "AccumulativeMultiplier"
        ):
            try:
                display_value = f"{float(value) * 100:+g}%"
            except (TypeError, ValueError):
                display_value = str(value)
        else:
            display_value = str(value)

        results.append(f"{action}: {display_value}")

    return "\n".join(results)


def _food_effects(properties, context):
    return food_effects(properties, context)


def _recipe_item_name(reference, context):
    from .cache import game_path, reference_name, string_value

    asset_cache = context.get("asset_cache")
    object_path = game_path(reference)
    item_path = (
        asset_cache.game_object(object_path)
        if object_path and asset_cache is not None
        else None
    )

    name = ""
    if item_path is not None:
        name = string_value(asset_cache.properties(item_path).get("Name"))

    if not name:
        name = reference_name(reference) or string_value(reference) or "Unknown item"

    item_outputs = context.get("item_outputs")
    source = context.get("output")

    if item_path is None or not isinstance(item_outputs, dict) or source is None:
        return name

    target = item_outputs.get(item_path)
    if target is None:
        return name

    link = Path(os.path.relpath(target, Path(source).parent)).as_posix()
    label = name.replace("\\", r"\\").replace("[", r"\[").replace("]", r"\]")
    return f"[{label}]({link})"


def crafting_recipes(value, context):
    if not isinstance(value, list):
        return None

    recipes = []

    for recipe in value:
        if not isinstance(recipe, dict):
            continue

        if recipe.get("bIsSystemRecipe") is True:
            continue

        inputs = recipe.get("Inputs")
        ingredients = []

        if isinstance(inputs, list):
            for ingredient in inputs:
                if not isinstance(ingredient, dict):
                    continue

                reference = ingredient.get("Key")
                quantity = ingredient.get("Value")

                if reference is None or quantity is None:
                    continue

                ingredients.append(
                    {
                        "name": _recipe_item_name(reference, context),
                        "quantity": quantity,
                    }
                )

        output = recipe.get("Quantity")
        crafting_time = recipe.get("CraftingTime")

        skill_type = enum_value(recipe.get("SkillRequiredTypeOverride"))
        skill_value = recipe.get("SkillRequiredValue")

        if skill_type and skill_value is not None:
            skill = f"{skill_type} {skill_value}"
        elif skill_value is not None:
            skill = str(skill_value)
        else:
            skill = ""

        category = recipe.get("Category")
        if category:
            from .cache import reference_name

            category = reference_name(category) or (
                category if isinstance(category, str) else ""
            )
        else:
            category = ""

        required_unlockable = recipe.get("RequiredUnlockable")
        unlock = (
            _recipe_item_name(required_unlockable, context)
            if required_unlockable
            else ""
        )

        if not any(
            (
                ingredients,
                output is not None,
                crafting_time is not None,
                skill,
                category,
                unlock,
            )
        ):
            continue

        recipes.append(
            {
                "ingredients": ingredients,
                "output": output,
                "crafting_time": crafting_time,
                "skill": skill,
                "category": category,
                "unlock": unlock,
            }
        )

    return recipes or None


def crafting_recipe_field(properties, context):
    return crafting_recipes(properties.get("InstancedRecipes"), context)


def field(key, fallback="", transform=None):
    def get(properties, context):
        value = (
            transform(properties.get(key))
            if transform
            else extract_value(properties, key)
        )

        return fallback if value is None else value

    return get


def nested_field(
    *keys: str,
    fallback: str = "",
) -> FieldExtractor:
    return lambda properties, _context: nested_value(
        properties,
        keys,
        fallback,
    )


def context_field(key):
    return lambda properties, context: context.get(key, "")


def tier(properties, context):
    value = properties.get("Tier")

    if value is not None:
        return value

    for part in (
        str(context.get("path", ""))
        .replace(
            "\\",
            "/",
        )
        .split("/")
    ):
        if part.startswith("Tier") and part[4:].isdigit():
            return int(part[4:])

    return ""


def knowledge_status_effect_field(
    key: str,
    transform=None,
) -> FieldExtractor:
    """Extract a property from the status effect granted by a knowledge book."""

    def extract(properties, context):
        from .cache import game_path

        reference = properties.get("KnowledgeItemStatusEffect")
        asset_cache = context.get("asset_cache")
        object_path = game_path(reference)

        if not object_path or asset_cache is None:
            return ""

        effect_path = asset_cache.game_object(object_path)

        if effect_path is None:
            return ""

        value = asset_cache.properties(effect_path).get(key)

        if value in (None, ""):
            return ""

        return transform(value) if transform else value

    return extract

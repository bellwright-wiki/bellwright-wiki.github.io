from typing import Any

from ..cache import game_path, string_value
from .common import (
    FieldExtractor,
    context_field,
    enum_value,
    field,
    required_skill_value,
    tier,
)


def _asset_name(value: Any, cache) -> str:
    reference = game_path(value)

    if not reference:
        return ""

    path = cache.game_object(reference)

    if path is None:
        return reference.rsplit("/", 1)[-1].split(".", 1)[0]

    properties = cache.properties(path)
    name = string_value(properties.get("Name"))

    return name or path.stem


def _ingredient_list(values: Any, cache) -> str:
    if not isinstance(values, list):
        return ""

    ingredients = []

    for entry in values:
        if not isinstance(entry, dict):
            continue

        name = _asset_name(entry.get("Key"), cache)
        quantity = entry.get("Value")

        if not name or quantity is None:
            continue

        ingredients.append(f"{name} × {quantity}")

    return ", ".join(ingredients)


def _unlock_summary(value: Any, cache) -> str:
    reference = game_path(value)

    if not reference:
        return ""

    path = cache.game_object(reference)

    if path is None:
        return reference.rsplit("/", 1)[-1].split(".", 1)[0]

    properties = cache.properties(path)
    details = [path.stem]

    profession = _asset_name(
        properties.get("RequiredProfession"),
        cache,
    )
    if profession:
        profession_tier = enum_value(properties.get("RequiredProfessionTier"))
        label = f"Profession: {profession}"
        if profession_tier:
            label += f" ({profession_tier})"
        details.append(label)

    age = properties.get("TechnologicalAge")
    if age is not None:
        details.append(f"Technological age: {age}")

    coins = properties.get("CoinsCost")
    if coins is not None:
        details.append(f"Coins: {coins}")

    reputation = properties.get("ReputationRequirement")
    if reputation is not None:
        details.append(f"Reputation: {reputation}")

    research_cost = _ingredient_list(
        properties.get("ResearchCost"),
        cache,
    )
    if research_cost:
        details.append(f"Research cost: {research_cost}")

    requirements = properties.get("Requirements")
    if isinstance(requirements, list):
        names = [_asset_name(entry, cache) for entry in requirements]
        names = [name for name in names if name]
        if names:
            details.append(f"Prerequisites: {', '.join(names)}")

    return "; ".join(details)


def crafting_acquisition(
    properties: dict[str, Any],
    context: dict[str, Any],
) -> str:
    cache = context.get("asset_cache")
    if cache is None:
        return ""

    details = []

    recipes = properties.get("InstancedRecipes")
    if isinstance(recipes, list):
        for recipe in recipes:
            if not isinstance(recipe, dict):
                continue

            recipe_details = []

            station = _asset_name(recipe.get("Category"), cache)
            if station:
                recipe_details.append(f"Station: {station}")

            ingredients = _ingredient_list(
                recipe.get("Inputs"),
                cache,
            )
            if ingredients:
                recipe_details.append(f"Ingredients: {ingredients}")

            quantity = recipe.get("Quantity")
            if quantity is not None:
                recipe_details.append(f"Output: {quantity}")

            crafting_time = recipe.get("CraftingTime")
            if crafting_time is not None:
                recipe_details.append(f"Crafting time: {crafting_time} s")

            skill_type = enum_value(recipe.get("SkillRequiredTypeOverride"))
            skill_value = recipe.get("SkillRequiredValue")
            if skill_type or skill_value is not None:
                skill = skill_type
                if skill_value is not None:
                    skill = f"{skill}: {skill_value}" if skill else str(skill_value)
                recipe_details.append(f"Skill: {skill}")

            unlock = _unlock_summary(
                recipe.get("RequiredUnlockable"),
                cache,
            )
            if unlock:
                recipe_details.append(f"Unlock: {unlock}")

            if recipe_details:
                details.append("; ".join(recipe_details))

    acquisition_hint = string_value(properties.get("AcquisitionHint"))
    if acquisition_hint:
        details.append(acquisition_hint)

    return "\n".join(details)


FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Tier": tier,
    "Armor Slot": field(
        "ArmorSlot",
        transform=enum_value,
    ),
    "Armor Type": field(
        "ArmorType",
        transform=enum_value,
    ),
    "Armor": field("Armor"),
    "Movement Speed Reduction": field("MovementSpeedReduction"),
    "Max Durability": field("MaxDurability"),
    "Expected Price": field("ExpectedPrice"),
    "Description": field("Description"),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
    "Crafting / Acquisition": crafting_acquisition,
}

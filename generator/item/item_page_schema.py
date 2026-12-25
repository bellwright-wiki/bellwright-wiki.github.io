from __future__ import annotations

from .cache import game_path, reference_name, string_value
from .schema_common import (
    FieldExtractor,
    _food_effects,
    asset_reference_name,
    crafting_recipe_field,
    enum_value,
    field,
    healing_status_effect_field,
    inventory_size,
    nested_field,
    nonzero_value,
    required_skill_value,
    tier,
)


def tool_types(properties, _context):
    tool_properties = properties.get("ToolProperties")

    if not isinstance(tool_properties, dict):
        return ""

    types = tool_properties.get("Types")

    if not isinstance(types, list):
        return ""

    values = []

    for entry in types:
        if not isinstance(entry, dict):
            continue

        tool_type = enum_value(entry.get("ToolType"))

        if not tool_type or tool_type == "LAST":
            continue

        label = tool_type.replace("_", " ")
        tool_tier = entry.get("Tier")

        if tool_tier is not None:
            label = f"{label} (Tier {tool_tier})"

        values.append(label)

    return ", ".join(values)


def knowledge_status_effect_field(key: str, transform=None) -> FieldExtractor:
    """Extract a property from the status effect granted by a knowledge book."""

    def extract(properties, context):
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


def _kept_on_death(properties, context):
    category_path = game_path(properties.get("Category"))
    asset_cache = context.get("asset_cache")

    if not category_path or asset_cache is None:
        return ""

    category_asset_path = asset_cache.game_object(category_path)

    if category_asset_path is None:
        return ""

    return asset_cache.properties(category_asset_path).get(
        "bPlayerKeepsOnDeath",
        "",
    )


def _butchering_loot(properties, context):
    """Format the possible item yields from a carcass."""
    loot = properties.get("Loot")
    outputs = loot.get("Outputs") if isinstance(loot, dict) else None

    if not isinstance(outputs, list):
        return ""

    asset_cache = context.get("asset_cache")
    results = []

    for output in outputs:
        if not isinstance(output, dict):
            continue

        reference = output.get("ItemClass")
        object_path = game_path(reference)

        if not object_path:
            continue

        item_name = ""

        if asset_cache is not None:
            item_path = asset_cache.game_object(object_path)

            if item_path is not None:
                item_name = string_value(asset_cache.properties(item_path).get("Name"))

        if not item_name:
            item_name = reference_name(reference)

        if not item_name:
            continue

        minimum = output.get("LowerBoundMinQuantity")
        maximum = output.get("UpperBoundMaxQuantity")

        if minimum is None or maximum is None:
            continue

        try:
            quantity = f"{float(minimum):g}–{float(maximum):g}"
        except (TypeError, ValueError):
            continue

        results.append(f"{item_name}: {quantity}")

    return "\n".join(results)


def _spoilage_enabled(properties, _context):
    return "Yes" if properties.get("bEnableSpoilage") is True else ""


FIELDS: dict[str, FieldExtractor] = {
    "Name": field("Name"),
    "Description": field("Description"),
    "Rarity": field("Rarity", transform=asset_reference_name),
    "Tier": tier,
    "Minimum Skill Level": field("MinSkillLevel"),
    "Skill": knowledge_status_effect_field("Skill", transform=enum_value),
    "Skill Experience": knowledge_status_effect_field("SkillExpToGain"),
    "Maximum Stack": field("MaxStackSize"),
    "Inventory Size": inventory_size,
    "Durability": field("MaxDurability"),
    "Expected Price": field("ExpectedPrice"),
    "Acquisition Hint": field("AcquisitionHint"),
    "Tree Growth Time": field("TreeGrowthTime", transform=nonzero_value),
    "Wood Drop Item": field("WoodDropItem", transform=asset_reference_name),
    "Crafting Experience": field(
        "ExperienceRewardCrafting",
        transform=nonzero_value,
    ),
    "Crafting Recipe": crafting_recipe_field,
    "Food Ingredient": field("bCanBeFoodIgredient"),
    "Food Type": field("FoodType", transform=enum_value),
    "Nutrition Duration (hours)": field(
        "NutritionDurationHours",
        transform=nonzero_value,
    ),
    "Health": field("HealthBonus"),
    "Health Regen": field("HealthRegen"),
    "Stamina": field("StaminaBonus"),
    "Stamina Regen": field("StaminaRegen"),
    "Food Effects": _food_effects,
    "Slot": field("ArmorSlot", transform=enum_value),
    "Armor Type": field("ArmorType", transform=enum_value),
    "Armor": field("Armor"),
    "Capacity": field("Capacity"),
    "Human-Drivable": field("bIsDriveableByHuman"),
    "Healing Value": healing_status_effect_field("HealingValue"),
    "Healing Duration": healing_status_effect_field("Duration"),
    "Healing Interval": healing_status_effect_field("Interval"),
    "Healing Cancelled by Damage": healing_status_effect_field("bIsCancelledByDamage"),
    "Damage Cancellation Threshold": healing_status_effect_field(
        "CancelDamageThreshold"
    ),
    "Animated Usage": field("AnimatedUsage"),
    "Damage Type": field("DamageType", transform=asset_reference_name),
    "Damage": field("Damage"),
    "Projectile Damage": nested_field("ProjectileDamage", "Damage"),
    "Draw Weight (lbs)": field("DrawWeightLbs", transform=nonzero_value),
    "Projectile Speed": field("ProjectileSpeed", transform=nonzero_value),
    "Speed Reduction": field("SpeedReduction", transform=nonzero_value),
    "Ammunition": field("AmmunitionCategory", transform=asset_reference_name),
    "Weapon Type": field("WeaponType", transform=asset_reference_name),
    "Carry Type": field("CarryType", transform=asset_reference_name),
    "Repair Value": field("RepairValue"),
    "Durability Damage": field("DurabilityDamage"),
    "Thrust Damage": field("ThrustDamage"),
    "Thrust Damage Type": field("ThrustDamageType", transform=asset_reference_name),
    "Weapon Speed": field("WeaponSpeed"),
    "Impact": field("Impact"),
    "Stability": field("Stability"),
    "Weapon Length": field("WeaponLength"),
    "Hand Requirement": field("HandRequirement", transform=enum_value),
    "Hand Requirement While Mounting": field(
        "HandRequirementWhileMounting",
        transform=enum_value,
    ),
    "Movement Speed Reduction": field("MovementSpeedReduction"),
    "Movement Acceleration Reduction": field("MovementAccelerationReduction"),
    "Skill Requirements": field("SkillRequirements", transform=required_skill_value),
    "Tool Types": tool_types,
    "Tradeable": field("bTradeable"),
    "Spawn Item": field("bIsSpawns"),
    "Kept on Death": _kept_on_death,
    "Butchering Time": field("ButcheringTime", transform=nonzero_value),
    "Butchering Skill": field("OverrideRequiredSkill", transform=enum_value),
    "Butchering Skill Level": field("RequiredSkillLevel", transform=nonzero_value),
    "Butchering Loot": _butchering_loot,
    "Minimum Weight": field("MinWeight", transform=nonzero_value),
    "Maximum Weight": field("MaxWeight", transform=nonzero_value),
    "Spoilage Enabled": _spoilage_enabled,
    "Spoils Into": field("DamagedItem", transform=asset_reference_name),
}

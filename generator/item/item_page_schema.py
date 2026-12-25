from __future__ import annotations

from .schema_common import (
    FieldExtractor,
    asset_reference_name,
    crafting_recipe_field,
    enum_value,
    field,
    food_effects,
    healing_status_effect_field,
    inventory_size,
    knowledge_status_effect_field,
    loot_contents,
    nested_field,
    nonzero_value,
    required_skill_value,
    tier,
    tool_types,
)

FIELDS: dict[str, FieldExtractor] = {
    "Name": field("Name"),
    "Description": field("Description"),
    "Rarity": field("Rarity", transform=asset_reference_name),
    "Tier": tier("Tier"),
    "Minimum Skill Level": field("MinSkillLevel"),
    "Skill": knowledge_status_effect_field(
        "KnowledgeItemStatusEffect", "Skill", transform=enum_value
    ),
    "Skill Experience": knowledge_status_effect_field(
        "KnowledgeItemStatusEffect", "SkillExpToGain"
    ),
    "Maximum Stack Size": field("MaxStackSize"),
    "Inventory Size": inventory_size("Volume"),
    "Durability": field("MaxDurability"),
    "Expected Price": field("ExpectedPrice"),
    "Acquisition Hint": field("AcquisitionHint"),
    "Tree Growth Time (seconds)": field("TreeGrowthTime", transform=nonzero_value),
    "Wood Drop Item": field("WoodDropItem", transform=asset_reference_name),
    "Crafting Experience": field("ExperienceRewardCrafting", transform=nonzero_value),
    "Crafting Recipe": crafting_recipe_field("InstancedRecipes"),
    "Food Ingredient": field("bCanBeFoodIgredient"),
    "Food Type": field("FoodType", transform=enum_value),
    "Nutrition Duration (hours)": field(
        "NutritionDurationHours", transform=nonzero_value
    ),
    "Health Bonus": field("HealthBonus"),
    "Health Regen": field("HealthRegen"),
    "Stamina Bonus": field("StaminaBonus"),
    "Stamina Regen": field("StaminaRegen"),
    "Food Status Effects": food_effects("ActiveFoodStatusEffects"),
    "Healing Value": healing_status_effect_field("StatusEffects", "HealingValue"),
    "Healing Duration": healing_status_effect_field("StatusEffects", "Duration"),
    "Healing Interval": healing_status_effect_field("StatusEffects", "Interval"),
    "Healing Cancelled by Damage": healing_status_effect_field(
        "StatusEffects", "bIsCancelledByDamage"
    ),
    "Damage Cancellation Threshold": healing_status_effect_field(
        "StatusEffects", "CancelDamageThreshold"
    ),
    "Armor Slot": field("ArmorSlot", transform=enum_value),
    "Armor Type": field("ArmorType", transform=enum_value),
    "Armor": field("Armor"),
    "Damage Type": field("DamageType", transform=asset_reference_name),
    "Damage": field("Damage"),
    "Projectile Damage": nested_field("ProjectileDamage", "Damage"),
    "Draw Weight (lbs)": field("DrawWeightLbs", transform=nonzero_value),
    "Projectile Speed": field("ProjectileSpeed", transform=nonzero_value),
    "Speed Reduction": field("SpeedReduction", transform=nonzero_value),
    "Ammunition Category": field("AmmunitionCategory", transform=asset_reference_name),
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
        "HandRequirementWhileMounting", transform=enum_value
    ),
    "Movement Speed Reduction": field("MovementSpeedReduction"),
    "Movement Acceleration Reduction": field("MovementAccelerationReduction"),
    "Skill Requirements": field("SkillRequirements", transform=required_skill_value),
    "Tool Types": tool_types("ToolProperties"),
    "Capacity": field("Capacity"),
    "Human-Drivable": field("bIsDriveableByHuman"),
    "Tradeable": field("bTradeable"),
    "Loot": loot_contents("Loot"),
    "Butchering Time (seconds)": field("ButcheringTime", transform=nonzero_value),
    "Required Skill Override": field("OverrideRequiredSkill", transform=enum_value),
    "Required Skill Level": field("RequiredSkillLevel", transform=nonzero_value),
    "Minimum Weight": field("MinWeight", transform=nonzero_value),
    "Maximum Weight": field("MaxWeight", transform=nonzero_value),
    "Spoilage Enabled": field("bEnableSpoilage"),
}

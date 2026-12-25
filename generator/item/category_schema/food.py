from ..schema_common import (
    FieldExtractor,
    context_field,
    field,
    food_effects,
    nonzero_value,
    tier,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Tier": tier("Tier"),
    "Nutrition Duration (hours)": field(
        "NutritionDurationHours",
        transform=nonzero_value,
    ),
    "Health": field("HealthBonus"),
    "Health Regen": field("HealthRegen"),
    "Stamina": field("StaminaBonus"),
    "Stamina Regen": field("StaminaRegen"),
    "Food Effects": food_effects("ActiveFoodStatusEffects"),
}

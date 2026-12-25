from ..schema_common import (
    FieldExtractor,
    _food_effects,
    context_field,
    field,
    nonzero_value,
    tier,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Tier": tier,
    "Nutrition Duration (hours)": field(
        "NutritionDurationHours",
        transform=nonzero_value,
    ),
    "Health": field("HealthBonus"),
    "Health Regen": field("HealthRegen"),
    "Stamina": field("StaminaBonus"),
    "Stamina Regen": field("StaminaRegen"),
    "Food Effects": _food_effects,
}

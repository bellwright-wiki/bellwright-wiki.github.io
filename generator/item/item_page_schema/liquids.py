from ..schema_common import (
    FieldExtractor,
    asset_reference_name,
    crafting_recipe_field,
    field,
    nonzero_value,
    tier,
)


def inventory_size(properties, _context):
    volume = properties.get("Volume")

    if not isinstance(volume, dict):
        return ""

    width = volume.get("X")
    height = volume.get("Y")

    if width is None or height is None:
        return ""

    return f"{width} × {height}"


FIELDS: dict[str, FieldExtractor] = {
    "Name": field("Name"),
    "Description": field("Description"),
    "Rarity": field("Rarity", transform=asset_reference_name),
    "Tier": tier,
    "Maximum Stack": field("MaxStackSize"),
    "Inventory Size": inventory_size,
    "Durability": field("MaxDurability"),
    "Expected Price": field("ExpectedPrice"),
    "Acquisition Hint": field("AcquisitionHint"),
    "Crafting Experience": field(
        "ExperienceRewardCrafting",
        transform=nonzero_value,
    ),
    "Crafting Recipe": crafting_recipe_field,
    "Food Ingredient": field("bCanBeFoodIgredient"),
}

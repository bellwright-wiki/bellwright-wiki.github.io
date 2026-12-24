from ..schema_common import (
    FieldExtractor,
    asset_reference_name,
    crafting_recipe_field,
    field,
    nonzero_value,
)

FIELDS: dict[str, FieldExtractor] = {
    "Name": field("Name"),
    "Description": field("Description"),
    "Rarity": field("Rarity", transform=asset_reference_name),
    "Tier": field("Tier"),
    "Acquisition Hint": field("AcquisitionHint"),
    "Crafting Experience": field(
        "ExperienceRewardCrafting",
        transform=nonzero_value,
    ),
    "Crafting Recipe": crafting_recipe_field,
}

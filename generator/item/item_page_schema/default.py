from ..category_schema.common import (
    FieldExtractor,
    asset_reference_name,
    field,
)

FIELDS: dict[str, FieldExtractor] = {
    "Name": field("Name"),
    "Description": field("Description"),
    "Rarity": field("Rarity", transform=asset_reference_name),
    "Tier": field("Tier"),
}

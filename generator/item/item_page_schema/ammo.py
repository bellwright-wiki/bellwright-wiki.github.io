from ..schema_common import (
    FieldExtractor,
    asset_reference_name,
    field,
    nested_field,
    tier,
)
from .default import FIELDS as DEFAULT_FIELDS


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
    **DEFAULT_FIELDS,
    "Tier": tier,
    "Damage Type": field("DamageType", transform=asset_reference_name),
    "Damage": field("Damage"),
    "Projectile Damage": nested_field("ProjectileDamage", "Damage"),
    "Maximum Stack": field("MaxStackSize"),
    "Durability": field("MaxDurability"),
    "Inventory Size": inventory_size,
    "Expected Price": field("ExpectedPrice"),
}

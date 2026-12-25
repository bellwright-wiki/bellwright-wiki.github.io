from ..schema_common import (
    FieldExtractor,
    asset_reference_name,
    enum_value,
    field,
    nonzero_value,
    required_skill_value,
)
from . import default


def tool_proficiency(properties, _context):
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
        tool_tier = entry.get("Tier")

        if not tool_type:
            continue

        if tool_tier is not None:
            values.append(f"{tool_type} (Tier {tool_tier})")
        else:
            values.append(tool_type)

    return "\n".join(values)


def weapon_length(properties, _context):
    value = properties.get("WeaponLength")

    if not isinstance(value, (int, float)) or value <= 0:
        return ""

    return value


FIELDS: dict[str, FieldExtractor] = {
    **default.FIELDS,
    "Draw Weight (lbs)": field(
        "DrawWeightLbs",
        transform=nonzero_value,
    ),
    "Projectile Speed": field(
        "ProjectileSpeed",
        transform=nonzero_value,
    ),
    "Speed Reduction": field(
        "SpeedReduction",
        transform=nonzero_value,
    ),
    "Ammunition": field(
        "AmmunitionCategory",
        transform=asset_reference_name,
    ),
    "Weapon Type": field(
        "WeaponType",
        transform=asset_reference_name,
    ),
    "Damage Type": field(
        "DamageType",
        transform=asset_reference_name,
    ),
    "Hand Requirement While Mounted": field(
        "HandRequirementWhileMounting",
        transform=enum_value,
    ),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
    "Weapon Length": weapon_length,
    "Tool Proficiency": tool_proficiency,
}

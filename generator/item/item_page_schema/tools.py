from ..schema_common import (
    FieldExtractor,
    asset_reference_name,
    enum_value,
    field,
    required_skill_value,
)
from .default import FIELDS as DEFAULT_FIELDS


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

        tier = entry.get("Tier")
        label = tool_type.replace("_", " ")

        if tier is not None:
            label = f"{label} (Tier {tier})"

        values.append(label)

    return ", ".join(values)


FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Tool Types": tool_types,
    "Repair Value": field("RepairValue"),
    "Damage Type": field(
        "DamageType",
        transform=asset_reference_name,
    ),
    "Damage": field("Damage"),
    "Durability Damage": field("DurabilityDamage"),
    "Thrust Damage": field("ThrustDamage"),
    "Weapon Speed": field("WeaponSpeed"),
    "Impact": field("Impact"),
    "Stability": field("Stability"),
    "Weapon Length": field("WeaponLength"),
    "Weapon Type": field(
        "WeaponType",
        transform=asset_reference_name,
    ),
    "Carry Type": field(
        "CarryType",
        transform=asset_reference_name,
    ),
    "Hand Requirement": field(
        "HandRequirement",
        transform=enum_value,
    ),
    "Hand Requirement While Mounting": field(
        "HandRequirementWhileMounting",
        transform=enum_value,
    ),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
}

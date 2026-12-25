from ..schema_common import (
    FieldExtractor,
    asset_reference_name,
    enum_value,
    field,
    required_skill_value,
)
from .default import FIELDS as DEFAULT_FIELDS

FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Weapon Type": field(
        "WeaponType",
        transform=asset_reference_name,
    ),
    "Carry Type": field(
        "CarryType",
        transform=asset_reference_name,
    ),
    "Damage": field("Damage"),
    "Damage Type": field(
        "DamageType",
        transform=asset_reference_name,
    ),
    "Thrust Damage": field("ThrustDamage"),
    "Thrust Damage Type": field(
        "ThrustDamageType",
        transform=asset_reference_name,
    ),
    "Durability Damage": field("DurabilityDamage"),
    "Attack Speed": field("WeaponSpeed"),
    "Impact": field("Impact"),
    "Stability": field("Stability"),
    "Weapon Length": field("WeaponLength"),
    "Hand Requirement": field(
        "HandRequirement",
        transform=enum_value,
    ),
    "Mounting Hand Requirement": field(
        "HandRequirementWhileMounting",
        transform=enum_value,
    ),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
}

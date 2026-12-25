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
    "Weapon Type": field("WeaponType", transform=asset_reference_name),
    "Carry Type": field("CarryType", transform=asset_reference_name),
    "Impact": field("Impact"),
    "Stability": field("Stability"),
    "Weapon Length": field("WeaponLength"),
    "Hand Requirement While Mounting": field(
        "HandRequirementWhileMounting",
        transform=enum_value,
    ),
    "Movement Speed Reduction": field("MovementSpeedReduction"),
    "Movement Acceleration Reduction": field("MovementAccelerationReduction"),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
}

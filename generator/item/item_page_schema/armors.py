from ..schema_common import (
    FieldExtractor,
    enum_value,
    field,
    required_skill_value,
)
from .default import FIELDS as DEFAULT_FIELDS

FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Armor Slot": field(
        "ArmorSlot",
        transform=enum_value,
    ),
    "Armor": field("Armor"),
    "Movement Speed Reduction": field("MovementSpeedReduction"),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
    "Durability": field("MaxDurability"),
    "Expected Price": field("ExpectedPrice"),
}

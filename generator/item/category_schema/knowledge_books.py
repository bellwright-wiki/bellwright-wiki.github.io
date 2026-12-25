from ..item_page_schema import knowledge_status_effect_field
from ..schema_common import (
    FieldExtractor,
    context_field,
    enum_value,
    field,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Minimum Skill Level": field("MinSkillLevel"),
    "Skill": knowledge_status_effect_field("Skill", transform=enum_value),
    "Skill Experience": knowledge_status_effect_field("SkillExpToGain"),
}

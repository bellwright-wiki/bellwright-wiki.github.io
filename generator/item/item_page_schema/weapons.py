from ..category_schema.common import (
    FieldExtractor,
    enum_value,
    field,
)
from .default import FIELDS as DEFAULT_FIELDS

FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Damage Type": field("DamageType", transform=enum_value),
    "Damage": field("Damage"),
    "Speed": field("AttackSpeed"),
    "Length": field("Length"),
}
